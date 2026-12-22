const slug = document.querySelector('article').dataset.slug;
document.querySelectorAll('.steps input').forEach(box => {
  const key = slug + '-guide-' + box.id;
  try { box.checked = localStorage.getItem(key) === '1'; } catch (e) {}
  box.addEventListener('change', () => {
    try { localStorage.setItem(key, box.checked ? '1' : '0'); } catch (e) {}
  });
});

const copy = document.getElementById('copy');
copy.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(location.href);
    copy.textContent = 'Link copied';
  } catch (e) {
    copy.textContent = 'Copy it from the address bar';
  }
  setTimeout(() => { copy.textContent = 'Copy link'; }, 2500);
});
