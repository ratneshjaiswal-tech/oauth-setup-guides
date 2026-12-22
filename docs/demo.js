// Search for the GitHub Pages copy, which has no server behind it.
const form = document.getElementById('search');
form.addEventListener('submit', event => {
  event.preventDefault();
  const app = form.app.value.trim();
  const slug = text => text.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  const host = app.toLowerCase().replace(/^(https?:\/\/)?(www\.)?/, '').split('/')[0];
  const wanted = [slug(app), slug(host), slug(host.replace(/\.[^.]*$/, ''))];
  const match = [...document.querySelectorAll('.guides a')]
    .find(link => wanted.includes(link.getAttribute('href').replace('.html', '')));
  if (match) { location.href = match.href; return; }
  document.getElementById('progress').hidden = false;
  document.getElementById('status').textContent =
    "We don't have a guide for this app, and this copy can't research new ones. Use the live site linked above.";
});
