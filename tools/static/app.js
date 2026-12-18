/* Brasil no Topo do Mundo · busca e filtros da página inicial (fonte: tools/static/app.js) */
(function () {
  var D = window.BNT;
  if (!D) return;
  var $ = function (s) { return document.querySelector(s); };
  var $$ = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); };
  var norm = function (s) { return String(s).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); };
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };

  var SEC = { copas: 'Copas do Mundo', olimpiadas: 'Jogos Olímpicos e Paralímpicos', modalidades: 'Outras modalidades', esports: 'Esports', premios: 'Prêmios e concursos' };
  var mods = D.m.map(function (m) {
    return {
      id: m.id, s: m.s, e: m.e, c: m.c, t: m.t, p: m.p, f: m.f, k: m.k, i: m.i,
      base: norm(m.e + ' ' + m.c + ' ' + SEC[m.s]),
      rows: m.x.map(function (r, i) {
        return { ano: r[0], g: r[1], prova: r[2], camp: r[3], local: r[4], i: i + 1, txt: norm(r[0] + ' ' + r[2] + ' ' + r[3] + ' ' + r[4]) };
      })
    };
  });
  var cards = {};
  $$('[data-id]').forEach(function (el) { (cards[el.dataset.id] = cards[el.dataset.id] || []).push(el); });

  var st = { cat: '', gen: '', q: '' };
  var q = $('#q'), q2 = $('#q2'), count = $('#count'), busca = $('#busca'), reset = $('#reset');
  var sug = $('#sug'), heroBusca = $('.hero-busca'), sugAberta = false;
  var CAT = { individual: 'Esportes individuais', coletivo: 'Esportes coletivos', eletronico: 'Esportes eletrônicos', jogos: 'Jogos e outras disputas', premios: 'Prêmios e concursos' };
  var GEN = { M: 'Masculino', F: 'Feminino', X: 'Misto' };

  function tipoOk(m) { return !st.cat || m.k === st.cat; }
  // botões dos filtros e dos cartões "Campeão mundial em" mostram o mesmo estado
  function sync() {
    $$('#f-cat button').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.v === st.cat ? 'true' : 'false'); });
    $$('#f-gen button').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.v === st.gen ? 'true' : 'false'); });
    $$('.cats [data-cat]').forEach(function (b) {
      b.setAttribute('aria-pressed', b.dataset.cat === st.cat && b.dataset.gen === st.gen ? 'true' : 'false');
    });
  }
  function plural(n, um, v) { return n + ' ' + (n === 1 ? um : v); }
  function chips(rows) {
    var c = {}, anos = [];
    rows.forEach(function (r) { if (!c[r.ano]) { c[r.ano] = 0; anos.push(r.ano); } c[r.ano]++; });
    anos.sort(function (a, b) { return a - b; });
    var chip = function (a) { return '<span>' + a + (c[a] > 1 ? '<small>×' + c[a] + '</small>' : '') + '</span>'; };
    if (anos.length <= 9) return anos.map(chip).join('');
    return anos.slice(0, 3).map(chip).join('') + '<span class="gap">…</span>' + anos.slice(-5).map(chip).join('');
  }

  function render() {
    var termos = norm(st.q).split(/\s+/).filter(Boolean);
    var total = 0, comps = 0, hits = [], porSec = {}, porFam = {}, compsHit = [];
    mods.forEach(function (m) {
      var rows = !tipoOk(m) ? [] : m.rows.filter(function (r) { return !st.gen || r.g === st.gen; });
      if (termos.length) rows = rows.filter(function (r) { var t = m.base + ' ' + r.txt; return termos.every(function (x) { return t.indexOf(x) > -1; }); });
      (cards[m.id] || []).forEach(function (el) {
        el.hidden = rows.length === 0;
        el.querySelector('.mod-n').innerHTML = '<b>' + rows.length + '</b> ' + (rows.length === 1 ? 'título' : 'títulos');
        el.querySelector('.mod-anos').innerHTML = chips(rows);
      });
      total += rows.length;
      porSec[m.s] = (porSec[m.s] || 0) + rows.length;
      if (m.s === 'modalidades' || m.s === 'olimpiadas' || m.s === 'premios') porFam[m.f] = (porFam[m.f] || 0) + rows.length;
      if (rows.length) comps++;
      if (termos.length) rows.forEach(function (r) { hits.push([m, r]); });
      if (termos.length && rows.length && termos.every(function (x) { return m.base.indexOf(x) > -1; })) compsHit.push([m, rows.length]);
    });
    painel(termos, hits, compsHit, total);
    $$('.secao').forEach(function (sec) {
      var n = porSec[sec.id] || 0;
      sec.hidden = n === 0;
      var el = sec.querySelector('.sec-n');
      if (el) el.textContent = plural(n, 'título', 'títulos');
    });
    $$('.fam').forEach(function (f) { f.hidden = $$('.mod', f).every(function (c) { return c.hidden; }); });
    $$('.fam-nav a').forEach(function (a) {
      var n = porFam[a.dataset.fam] || 0;
      a.hidden = n === 0;
      a.querySelector('small').textContent = n;
    });

    var ativo = st.cat || st.gen || termos.length;
    reset.hidden = !ativo;
    var rotulo = [st.cat && CAT[st.cat], st.gen && GEN[st.gen]].filter(Boolean).join(' · ');
    count.innerHTML = ativo ? '<strong>' + plural(total, 'título', 'títulos') + '</strong> em ' + plural(comps, 'competição', 'competições')
      + (rotulo ? ' <span class="rotulo">' + esc(rotulo) + '</span>' : '') : '';

    if (!termos.length) { busca.hidden = true; busca.innerHTML = ''; return; }
    busca.hidden = false;
    if (!hits.length) { busca.innerHTML = '<p class="vazio">Nenhum título encontrado para “' + esc(st.q) + '”.</p>'; return; }
    hits.sort(function (a, b) { return a[1].ano - b[1].ano; });
    var lim = 90, html = '<ol class="hits">';
    hits.slice(0, lim).forEach(function (h) {
      var m = h[0], r = h[1];
      html += linhaHit(m, r);
    });
    html += '</ol>';
    if (hits.length > lim) html += '<p class="mais">E mais ' + (hits.length - lim) + ' títulos: refine a busca ou use os filtros.</p>';
    busca.innerHTML = html;
  }

  function linhaHit(m, r) {
    var meta = m.e + (r.prova ? ' · ' + r.prova : '') + (m.s === 'modalidades' ? '' : ' · ' + (m.s === 'olimpiadas' || m.s === 'premios' ? m.c : SEC[m.s]));
    return '<li><a href="m/' + m.id + '.html#t-' + r.i + '"><span class="ano">' + r.ano + '</span><span class="camp">' + esc(r.camp) + '</span><span class="meta">' + esc(meta) + '</span></a></li>';
  }

  // caixa de resultados logo abaixo da busca do banner, para a pessoa ver o resultado sem rolar a página
  function painel(termos, hits, compsHit, total) {
    if (!sugAberta || !termos.length) { fecharSug(); return; }
    var filtros = [st.cat && CAT[st.cat], st.gen && GEN[st.gen]].filter(Boolean).join(' · ');
    var html;
    if (!hits.length) {
      html = '<p class="vazio">Nenhum título encontrado para “' + esc(st.q) + '”.'
        + (filtros ? ' Os filtros estão ligados (' + esc(filtros) + '): <button type="button" class="link-btn" data-acao="limpar">limpar filtros</button>' : '') + '</p>';
    } else {
      html = '<p class="sug-top"><strong>' + plural(total, 'título', 'títulos') + '</strong> para “' + esc(st.q) + '”'
        + (filtros ? ' · ' + esc(filtros) : '') + '</p>';
      if (compsHit.length) {
        compsHit.sort(function (a, b) { return b[1] - a[1]; });
        html += '<p class="sug-h">Competições</p><ul>' + compsHit.slice(0, 4).map(function (c) {
          var m = c[0];
          return '<li><a class="sug-comp" href="m/' + m.id + '.html"><span class="ico" aria-hidden="true">' + m.i + '</span>'
            + '<span><b>' + esc(m.e) + '</b><small>' + esc(m.c) + '</small></span><em>' + plural(c[1], 'título', 'títulos') + '</em></a></li>';
        }).join('') + '</ul>';
      }
      // primeiro os títulos em que a busca acha o nome do campeão, do mais recente ao mais antigo
      var noNome = function (r) { var c = norm(r.camp); return termos.every(function (x) { return c.indexOf(x) > -1; }) ? 0 : 1; };
      var lista = hits.slice().sort(function (a, b) { return noNome(a[1]) - noNome(b[1]) || b[1].ano - a[1].ano; });
      html += '<p class="sug-h">Títulos</p><ol class="hits">' + lista.slice(0, 6).map(function (h) { return linhaHit(h[0], h[1]); }).join('') + '</ol>';
      html += '<button type="button" class="sug-all" data-acao="todos">' + (total > 6 ? 'Ver os ' + total + ' títulos na página' : 'Ver na página') + ' ↓</button>';
    }
    sug.innerHTML = html;
    sug.hidden = false;
    q.setAttribute('aria-expanded', 'true');
  }
  function fecharSug() {
    sug.hidden = true;
    q.setAttribute('aria-expanded', 'false');
  }

  function seg(id, key) {
    var box = document.getElementById(id);
    box.addEventListener('click', function (e) {
      var b = e.target.closest('button');
      if (!b) return;
      st[key] = b.dataset.v;
      sync();
      render();
    });
  }
  seg('f-cat', 'cat');
  seg('f-gen', 'gen');

  var toolbar = $('.toolbar'), filtros = $('.filtros');
  function irParaResultado() {
    var fixa = getComputedStyle(toolbar).position === 'sticky';
    var alvo = fixa ? filtros : toolbar;
    var y = alvo.getBoundingClientRect().top + window.pageYOffset - (fixa ? toolbar.offsetHeight + 6 : 8);
    window.scrollTo({ top: y, behavior: 'smooth' });
  }
  $$('.cats [data-cat]').forEach(function (b) {
    b.addEventListener('click', function () {
      st.cat = b.dataset.cat;
      st.gen = b.dataset.gen;
      sync();
      render();
      irParaResultado();
    });
  });

  var timer;
  function setQ(v, push) {
    st.q = v;
    if (q.value !== v) q.value = v;
    if (q2.value !== v) q2.value = v;
    var u = new URL(location.href);
    if (v) u.searchParams.set('q', v); else u.searchParams.delete('q');
    history.replaceState(null, '', u.pathname + u.search + u.hash);
    render();
  }
  [q, q2].forEach(function (el) {
    el.addEventListener('input', function () {
      if (el === q) sugAberta = true;
      clearTimeout(timer);
      timer = setTimeout(function () { setQ(el.value.trim()); }, 120);
    });
  });
  // abrir, fechar e navegar na caixa de resultados
  q.addEventListener('focus', function () { if (q.value.trim()) { sugAberta = true; render(); } });
  q.addEventListener('keydown', function (e) {
    if (e.key === 'Enter') { e.preventDefault(); sugAberta = false; fecharSug(); irParaResultado(); }
    else if (e.key === 'Escape') { sugAberta = false; fecharSug(); }
    else if (e.key === 'ArrowDown' && !sug.hidden) { var a = sug.querySelector('a, button'); if (a) { e.preventDefault(); a.focus(); } }
  });
  sug.addEventListener('keydown', function (e) {
    var itens = $$('a, button', sug), i = itens.indexOf(document.activeElement);
    if (e.key === 'ArrowDown' && i < itens.length - 1) { e.preventDefault(); itens[i + 1].focus(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); (i > 0 ? itens[i - 1] : q).focus(); }
    else if (e.key === 'Escape') { sugAberta = false; fecharSug(); q.focus(); }
  });
  sug.addEventListener('click', function (e) {
    var b = e.target.closest('[data-acao]');
    if (!b) return;
    if (b.dataset.acao === 'todos') { sugAberta = false; fecharSug(); irParaResultado(); }
    if (b.dataset.acao === 'limpar') { st.cat = ''; st.gen = ''; sync(); render(); q.focus(); }
  });
  document.addEventListener('click', function (e) {
    if (sugAberta && !heroBusca.contains(e.target)) { sugAberta = false; fecharSug(); }
  });
  $$('#quick button').forEach(function (b) {
    b.addEventListener('click', function () {
      sugAberta = false;
      setQ(b.dataset.q);
      irParaResultado();
    });
  });
  reset.addEventListener('click', function () {
    st.cat = ''; st.gen = '';
    sync();
    setQ('');
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && !/input|textarea|select/i.test(document.activeElement.tagName)) { e.preventDefault(); q.focus(); }
  });

  var inicial = new URLSearchParams(location.search).get('q');
  if (inicial) setQ(inicial); else render();
})();
