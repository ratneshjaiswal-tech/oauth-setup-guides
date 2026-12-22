const form = document.getElementById('search');
const button = form.querySelector('button');
const progress = document.getElementById('progress');
const statusLine = document.getElementById('status');
const log = document.getElementById('log');
const stages = [...document.getElementById('stages').children];
const clock = document.getElementById('clock');
let timer;
const wait = ms => new Promise(r => setTimeout(r, ms));

// The stage comes from what the agent reports, so it never runs ahead of the work.
function stage(n) {
  stages.forEach((li, i) => {
    li.className = i < n ? 'past' : i === n ? 'now' : '';
    if (i === n) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current');
  });
  window.scene?.phase(n);
}

function report(line) {
  const li = document.createElement('li');
  li.textContent = line;
  log.append(li);
  log.scrollTop = log.scrollHeight;
  if (line.startsWith('Choosing')) stage(0);
  if (line.startsWith('Writing')) stage(2);
  if (line.startsWith('Checking')) stage(3);
  if (line.startsWith('Reading: ')) {
    stage(1);
    window.scene?.page(line.slice(9));
  }
}

function begin(app) {
  const from = Date.now();
  const show = () => {
    const s = Math.floor((Date.now() - from) / 1000);
    clock.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')} so far. ${s < 150 ? 'Most guides take about 2 minutes.' : 'The free AI service is slow right now. The agent is still working.'}`;
  };
  document.getElementById('stages').hidden = clock.hidden = false;
  document.body.classList.add('busy');
  scrollTo(0, 0);
  window.scene?.start(app);
  stage(0);
  show();
  clearInterval(timer);
  timer = setInterval(show, 1000);
}

function fail(message) {
  clearInterval(timer);
  document.getElementById('stages').hidden = clock.hidden = true;
  document.body.classList.remove('busy');
  window.scene?.stop();
  statusLine.textContent = message;
  button.disabled = false;
}

async function follow(job) {
  let shown = 0, misses = 0;
  for (;;) {
    let data;
    try {
      const res = await fetch('/api/jobs/' + job);
      if (res.status === 404) return fail('The server restarted and lost this request. Please try again.');
      data = await res.json();
      misses = 0;
    } catch (e) {
      if (++misses > 5) return fail('We lost the connection. Check your internet and try again.');
      await wait(3000);
      continue;
    }
    data.log.slice(shown).forEach(report);
    shown = data.log.length;
    if (data.state === 'done') { location.href = data.url; return; }
    if (data.state === 'failed') return fail(data.message);
    await wait(1500);
  }
}

// A link to a guide that has been cleared brings the app's name here.
const asked = new URLSearchParams(location.search).get('app');
if (asked) {
  form.app.value = asked.slice(0, 80);
  form.app.focus();
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  const app = form.app.value.trim();
  if (!app) return;
  button.disabled = true;
  log.replaceChildren();
  document.getElementById('stages').hidden = clock.hidden = true;
  progress.hidden = false;
  statusLine.textContent = 'Looking for a guide to ' + app;
  try {
    const res = await fetch('/api/guides', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({app}),
    });
    const data = await res.json();
    if (data.url) { location.href = data.url; return; }
    if (!data.job) return fail(data.message);
    statusLine.textContent = 'The agent is researching ' + app + '. Keep this page open.';
    begin(app);
    await follow(data.job);
  } catch (e) {
    fail('We could not reach the server. Please try again.');
  }
});

// Coming back with the browser's Back button should leave the form usable.
addEventListener('pageshow', () => { button.disabled = false; });
