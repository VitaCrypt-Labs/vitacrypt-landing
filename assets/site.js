// VitaCrypt landing, shared behaviour: mobile menu and the pieces of Alex's ring. No data leaves the page.
(() => {
  const btn = document.querySelector('.menu');
  const drawer = document.getElementById('drawer');
  if (btn && drawer) {
    const set = (open) => { drawer.hidden = !open; btn.setAttribute('aria-expanded', String(open)); document.body.style.overflow = open ? 'hidden' : ''; };
    btn.addEventListener('click', () => set(drawer.hidden));
    drawer.addEventListener('click', (e) => { if (e.target.closest('a')) set(false); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !drawer.hidden) { set(false); btn.focus(); } });
  }
  const pieces = document.querySelectorAll('.ringbox [data-k]');
  const pick = (piece) => {
    pieces.forEach((p) => p.setAttribute('aria-pressed', String(p === piece)));
    document.querySelectorAll('.how[data-k]').forEach((p) => { p.hidden = p.dataset.k !== piece.dataset.k; });
  };
  pieces.forEach((p) => {
    p.addEventListener('click', () => pick(p));
    p.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(p); } });
  });
})();
