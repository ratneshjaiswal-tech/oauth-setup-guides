// The 3D picture on the home page, drawn on a canvas without a library.
// Each app is a tower. One slab is one work week of published review time.
// While the agent works, every page it opens lands on the tower in the middle.
(() => {
  const canvas = document.getElementById('scene');
  const ctx = canvas && canvas.getContext('2d');
  if (!ctx) return;

  const SLAB = 0.27, STEP = 0.33, RING = 3.5, HALF = 0.55, PITCH = 0.5, FAR = 15;
  const BLUE = [30, 40, 245], WHITE = [236, 236, 240], GREY = [92, 90, 104];
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const pause = document.getElementById('pause');

  // Tall towers go to the back and flat ones to the front, so none hides another.
  const size = app => app.weeks === null ? 1.5 : app.weeks;
  const apps = [...document.querySelectorAll('[data-weeks]')].map(li => ({
    name: li.querySelector('a').textContent,
    href: li.querySelector('a').href,
    weeks: li.dataset.weeks === '' ? null : Number(li.dataset.weeks),
    note: li.dataset.short,
  })).sort((a, b) => size(b) - size(a));
  apps.forEach((app, i) => {
    const turn = Math.ceil(i / 2) * (i % 2 ? 1 : -1) / apps.length * Math.PI * 2;
    app.glow = 0;
    app.x = Math.sin(turn) * RING;
    app.z = Math.cos(turn) * RING;
  });

  let width = 0, height = 0, unit = 1;
  let yaw = 0, sway = 0, pace = 1, spin = 0, homing = false, rise = 0;
  let tilt = 0, aimYaw = 0, aimTilt = 0, lean = 0;
  let clock = 0, last = 0, frame = 0, visible = true, paused = still.matches;
  let step = 0;
  let hover = null, drag = null, areas = [];
  let job = null;

  const rgb = (c, light, alpha = 1) => `rgba(${c.map(v => Math.min(255, Math.round(v * light))).join()},${alpha})`;
  const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
  // Move part of the way to a target. The result is the same at any frame rate.
  const glide = (now, target, speed, passed) => target + (now - target) * Math.exp(-speed * passed);
  const shown = new Map();
  const ease = t => 1 - Math.pow(1 - Math.min(1, Math.max(0, t)), 3);

  function project(x, y, z) {
    const a = yaw + lean + Math.sin(sway) * 0.5, p = PITCH + tilt;
    const rx = x * Math.cos(a) - z * Math.sin(a);
    const rz = x * Math.sin(a) + z * Math.cos(a);
    const depth = rz * Math.cos(p) - y * Math.sin(p);
    const scale = unit * FAR / (FAR + depth);
    return {x: width / 2 + rx * scale, y: height * 0.7 - (y * Math.cos(p) + rz * Math.sin(p)) * scale, depth: rz};
  }

  function shape(points) {
    ctx.beginPath();
    points.forEach((p, i) => i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y));
    ctx.closePath();
  }

  // Draw the faces of a box that point at the viewer.
  function box(x, y, z, half, tall, color, alpha = 1, outline = false) {
    const low = [], high = [];
    for (const [i, k] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
      low.push(project(x + i * half, y, z + k * half));
      high.push(project(x + i * half, y + tall, z + k * half));
    }
    const faces = [0, 1, 2, 3].map(i => [low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]]);
    const lights = [0.42, 0.62, 0.42, 0.62];
    faces.forEach((f, i) => {
      const turn = (f[1].x - f[0].x) * (f[2].y - f[0].y) - (f[1].y - f[0].y) * (f[2].x - f[0].x);
      if (turn > 0) return;
      shape(f);
      paint(color, lights[i], alpha, outline);
    });
    shape(high);
    paint(color, 1, alpha, outline);
  }

  function paint(color, light, alpha, outline) {
    if (outline) {
      ctx.setLineDash([4, 4]);
      ctx.strokeStyle = rgb(color, 1.5, alpha);
      ctx.fillStyle = `rgba(15,15,15,${alpha * 0.6})`;
    } else {
      ctx.setLineDash([]);
      ctx.fillStyle = rgb(color, light, alpha);
      ctx.strokeStyle = `rgba(15,15,15,${alpha})`;
    }
    ctx.lineWidth = 1;
    ctx.fill();
    ctx.stroke();
  }

  function line(a, b, style, thick = 1) {
    ctx.setLineDash([]);
    ctx.strokeStyle = style;
    ctx.lineWidth = thick;
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    ctx.stroke();
  }

  function floor() {
    for (let i = -5; i <= 5; i++) {
      line(project(i, 0, -5), project(i, 0, 5), 'rgba(255,255,255,.06)');
      line(project(-5, 0, i), project(5, 0, i), 'rgba(255,255,255,.06)');
    }
    apps.forEach((app, i) => {
      const from = project(0, 0, 0), to = project(app.x, 0, app.z);
      line(from, to, rgb(BLUE, 1.2, 0.2 + 0.45 * rise), 1.5 + 1.5 * app.glow);
      if (rise < 0.02) return;
      const t = (clock * 0.22 + i * 0.37) % 1;
      const dot = project(app.x * t, 0.02, app.z * t);
      ctx.fillStyle = `rgba(255,255,255,${Math.sin(t * Math.PI) * rise})`;
      ctx.fillRect(dot.x - 2, dot.y - 2, 4, 4);
    });
  }

  function tower(app) {
    const alpha = 0.28 + 0.72 * rise;
    const color = mix(WHITE, BLUE, app.glow);
    if (app.weeks === null) {
      box(app.x, 0, app.z, HALF, SLAB * 2 * Math.max(rise, 0.02), GREY, alpha, true);
      return SLAB * 2;
    }
    if (app.weeks === 0) {
      box(app.x, 0, app.z, HALF, 0.08, color, alpha);
      return 0.08;
    }
    for (let i = 0; i < app.weeks; i++) {
      box(app.x, i * STEP * rise, app.z, HALF, SLAB * Math.max(rise, 0.1), color, alpha);
      if (rise < 0.1) break;
    }
    return app.weeks * STEP * rise;
  }

  function middle() {
    box(0, 0, 0, 0.8, 0.3, BLUE);
    if (rise > 0.02) box(0, 0.34, 0, 0.56, 0.5 * rise, BLUE);
    let top = 0.34 + 0.5 * rise;
    if (!job) return top;
    job.pages.forEach((page, i) => {
      const t = paused ? 1 : ease((clock - page.at) / 1.1);
      const y = 0.34 + i * STEP;
      const away = (1 - t) * 6, angle = i * 2.4;
      let light = WHITE;
      if (job.phase === 2) light = Math.sin(clock * 5 - i * 0.8) > 0.3 ? BLUE : WHITE;
      if (job.phase === 3) light = Math.abs(((clock * 5) % (job.pages.length + 2)) - i) < 1 ? BLUE : WHITE;
      box(Math.cos(angle) * away, y + (1 - t) * 2.5, Math.sin(angle) * away, HALF, SLAB, light, 0.15 + 0.85 * t);
      top = Math.max(top, y + STEP * t);
    });
    return top;
  }

  // Labels never cover each other. The nearest app wins.
  function label(taken, spot, name, note, strong) {
    ctx.font = '600 14px "Segoe UI", system-ui, sans-serif';
    let wide = ctx.measureText(name).width;
    ctx.font = '11px ui-monospace, Consolas, monospace';
    wide = Math.max(wide, note ? ctx.measureText(note).width : 0) + 14;
    const tall = note ? 38 : 24;
    const x = Math.min(width - wide / 2 - 2, Math.max(wide / 2 + 2, spot.x));
    const area = [x - wide / 2, spot.y - tall - unit * 0.42, wide, tall];
    const free = !taken.some(t => area[0] < t[0] + t[2] && t[0] < area[0] + wide && area[1] < t[1] + t[3] && t[1] < area[1] + tall);
    if (free) taken.push(area);
    const alpha = paused ? Number(free) : glide(shown.get(name) || 0, Number(free), 8, step);
    shown.set(name, alpha);
    if (alpha < 0.02) return;
    ctx.globalAlpha = alpha;
    ctx.fillStyle = strong ? '#0007cd' : 'rgba(15,15,15,.88)';
    ctx.fillRect(...area);
    ctx.textAlign = 'center';
    ctx.fillStyle = '#fff';
    ctx.font = '600 14px "Segoe UI", system-ui, sans-serif';
    ctx.fillText(name, x, area[1] + 16);
    if (note) {
      ctx.fillStyle = strong ? '#fff' : '#b4b2bd';
      ctx.font = '11px ui-monospace, Consolas, monospace';
      ctx.fillText(note, x, area[1] + 31);
    }
    ctx.globalAlpha = 1;
  }

  function draw() {
    ctx.clearRect(0, 0, width, height);
    // The other towers sink while the agent works, so its pages stay in view.
    if (paused) rise = job ? 0 : 1;
    apps.forEach(app => { if (paused) app.glow = Number(hover === app); });
    floor();
    const things = apps.map(app => ({app, spot: project(app.x, 0, app.z)}));
    things.push({app: null, spot: project(0, 0, 0)});
    things.sort((a, b) => b.spot.depth - a.spot.depth);
    areas = [];
    for (const thing of things) {
      const top = thing.app ? tower(thing.app) : middle();
      thing.top = project(thing.app ? thing.app.x : 0, top, thing.app ? thing.app.z : 0);
      if (thing.app) areas.unshift({app: thing.app, x: thing.top.x, top: thing.top.y - 48, bottom: thing.spot.y + 24});
    }
    const taken = [];
    const center = things.find(t => !t.app);
    if (job) {
      const page = job.pages[job.pages.length - 1];
      const note = ['Choosing pages', page ? page.host : 'Reading', 'Writing the guide', 'Checking quotes'][job.phase];
      label(taken, center.top, job.name, note, true);
      return;
    }
    const near = things.filter(t => t.app).reverse();
    near.sort((a, b) => (b.app === hover) - (a.app === hover));
    near.slice(0, hover ? 1 : 0).forEach(t => label(taken, t.top, t.app.name, t.app.note, true));
    label(taken, center.top, 'Your app', '', true);
    near.slice(hover ? 1 : 0).forEach(t => label(taken, t.top, t.app.name, t.app.note, false));
  }

  function tick(now) {
    frame = 0;
    const passed = Math.min(0.05, (now - last) / 1000 || 0);
    last = now;
    step = passed;
    clock += passed;
    rise = glide(rise, job ? 0 : 1, 3, passed);
    pace = glide(pace, job || drag || hover ? 0 : 1, 4, passed);
    sway += passed * 0.25 * pace;
    // After a drag the scene coasts to a stop instead of halting.
    if (!drag) {
      spin = glide(spin, job ? 0.3 : 0, 2.5, passed);
      yaw += spin * passed;
    }
    if (homing) yaw = glide(yaw, 0, 2.5, passed);
    lean = glide(lean, aimYaw, 4, passed);
    tilt = glide(tilt, aimTilt, 4, passed);
    apps.forEach(app => { app.glow = glide(app.glow, Number(hover === app), 10, passed); });
    draw();
    wake();
  }

  function wake() {
    if (!frame && visible && !paused && !document.hidden) frame = requestAnimationFrame(tick);
  }

  function refresh() {
    if (!paused) return wake();
    cancelAnimationFrame(frame);
    frame = 0;
    draw();
  }

  function resize() {
    const rect = canvas.getBoundingClientRect();
    const ratio = Math.min(2, devicePixelRatio || 1);
    width = rect.width;
    height = rect.height;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    unit = Math.min(width / 10.5, height / 9.4);
    draw();
  }

  function under(event) {
    const rect = canvas.getBoundingClientRect();
    const x = event.clientX - rect.left, y = event.clientY - rect.top;
    const hit = !job && areas.find(a => Math.abs(a.x - x) < unit * 0.8 && y > a.top && y < a.bottom);
    return hit ? hit.app : null;
  }

  canvas.addEventListener('pointerdown', event => {
    drag = {x: event.clientX, yaw, moved: false, at: event.timeStamp};
    homing = false;
    spin = 0;
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener('pointermove', event => {
    if (drag) {
      const far = event.clientX - drag.x;
      if (Math.abs(far) > 5) drag.moved = true;
      if (drag.moved) {
        const next = drag.yaw - far * 0.008, time = (event.timeStamp - drag.at) / 1000;
        if (time > 0) spin = spin * 0.6 + Math.max(-4, Math.min(4, (next - yaw) / time)) * 0.4;
        drag.at = event.timeStamp;
        yaw = next;
      }
    } else if (event.pointerType === 'mouse') {
      const rect = canvas.getBoundingClientRect();
      hover = under(event);
      canvas.style.cursor = hover ? 'pointer' : 'grab';
      aimYaw = ((event.clientX - rect.left) / rect.width - 0.5) * -0.25;
      aimTilt = ((event.clientY - rect.top) / rect.height - 0.5) * 0.2;
    }
    refresh();
  });
  canvas.addEventListener('pointerup', event => {
    const app = drag && !drag.moved && under(event);
    if (drag && event.timeStamp - drag.at > 80) spin = 0;  // Held still before letting go.
    drag = null;
    if (app) location.href = app.href;
  });
  canvas.addEventListener('pointercancel', () => { drag = null; });
  canvas.addEventListener('pointerleave', () => { hover = null; aimYaw = aimTilt = 0; refresh(); });

  function showPause() {
    pause.textContent = paused ? 'Play motion' : 'Pause motion';
  }
  pause.addEventListener('click', () => {
    paused = !paused;
    showPause();
    refresh();
  });
  still.addEventListener('change', () => { paused = still.matches; showPause(); refresh(); });
  showPause();

  new ResizeObserver(resize).observe(canvas);
  new IntersectionObserver(entries => { visible = entries[0].isIntersecting; wake(); }).observe(canvas);
  document.addEventListener('visibilitychange', wake);
  resize();
  wake();

  window.scene = {
    start(name) { hover = null; job = {name: name.length > 24 ? name.slice(0, 23) + '…' : name, phase: 0, pages: []}; homing = false; refresh(); },
    phase(n) { if (job) job.phase = n; refresh(); },
    page(url) {
      if (!job) return;
      let host = url;
      try { host = new URL(url).hostname.replace(/^www\./, ''); } catch (e) {}
      job.pages.push({host, at: clock});
      refresh();
    },
    stop() { job = null; yaw -= Math.round(yaw / (Math.PI * 2)) * Math.PI * 2; homing = true; refresh(); },
  };
})();
