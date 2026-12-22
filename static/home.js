const form = document.getElementById('search');
const button = form.querySelector('button');
const progress = document.getElementById('progress');
const statusLine = document.getElementById('status');
const log = document.getElementById('log');
const wait = ms => new Promise(r => setTimeout(r, ms));

function fail(message) {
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
    for (const line of data.log.slice(shown)) {
      const li = document.createElement('li');
      li.textContent = line;
      log.append(li);
    }
    shown = data.log.length;
    if (data.state === 'done') { location.href = data.url; return; }
    if (data.state === 'failed') return fail(data.message);
    await wait(1500);
  }
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  const app = form.app.value.trim();
  if (!app) return;
  button.disabled = true;
  log.replaceChildren();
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
    await follow(data.job);
  } catch (e) {
    fail('We could not reach the server. Please try again.');
  }
});

// Coming back with the browser's Back button should leave the form usable.
addEventListener('pageshow', () => { button.disabled = false; });
