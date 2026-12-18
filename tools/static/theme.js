/* Brasil no Topo do Mundo · modo escuro opcional (fonte: tools/static/theme.js) */
(function () {
  var btn = document.getElementById('theme');
  if (!btn) return;
  var root = document.documentElement;
  function sync() {
    var dark = root.dataset.theme === 'dark';
    btn.setAttribute('aria-pressed', dark ? 'true' : 'false');
    btn.setAttribute('aria-label', dark ? 'Ativar modo claro' : 'Ativar modo escuro');
  }
  btn.addEventListener('click', function () {
    var dark = root.dataset.theme !== 'dark';
    if (dark) root.dataset.theme = 'dark'; else delete root.dataset.theme;
    try { localStorage.setItem('bnt-theme', dark ? 'dark' : 'light'); } catch (e) {}
    sync();
  });
  sync();
  // fecha o menu móvel ao escolher um link
  var mnav = document.querySelector('.mnav');
  if (mnav) mnav.addEventListener('click', function (e) { if (e.target.closest('a')) mnav.removeAttribute('open'); });
})();
