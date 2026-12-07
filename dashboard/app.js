// After Hours radar — the page. Reads window.RADAR (written beside dashboard/ by
// main.ts) and renders the ranked board, its filters, the per-protocol detail and
// the Live view. No network: every byte it shows is in data.js.
(function () {
  'use strict';
  var D = window.RADAR;
  if (!D || !Array.isArray(D.rows)) {
    document.body.innerHTML = '<p style="padding:40px">After Hours Radar: no data found — data.js did not load.</p>';
    return;
  }

  var $ = function (id) { return document.getElementById(id); };
  var fmtInt = function (n) { return Math.round(n).toLocaleString('en-US'); };
  var fmtUsd = function (n) {
    if (n >= 1e9) return '$' + (n / 1e9).toFixed(2) + 'B';
    if (n >= 1e6) return '$' + (n / 1e6).toFixed(1) + 'M';
    if (n >= 1e3) return '$' + (n / 1e3).toFixed(1) + 'K';
    return '$' + fmtInt(n);
  };
  var fmtPct = function (v) {
    if (v === null || v === undefined) return '<span class="flat">n/a</span>';
    var cls = v > 0 ? 'up' : v < 0 ? 'down' : 'flat';
    var sign = v > 0 ? '+' : '';
    return '<span class="' + cls + '">' + sign + v.toFixed(1) + '%</span>';
  };
  var fmtAge = function (d) {
    if (d === null || d === undefined) return 'n/a';
    if (d < 30) return d + 'd';
    if (d < 365) return Math.round(d / 30) + 'mo';
    return (d / 365).toFixed(1) + 'y';
  };
  var esc = function (s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  };
  // Each row carries its own is_watchlist flag, set by the model from the snapshot.
  var isWatch = function (r) { return !!r.is_watchlist; };

  /* ---- header stats ---- */
  $('stats').innerHTML =
    '<div class="stat"><b>' + D.board_size + '</b><span>ranked</span></div>' +
    '<div class="stat"><b>' + D.watchlist_size + '</b><span>watchlist</span></div>' +
    '<div class="stat"><b>' + D.early_size + '</b><span>early finds</span></div>' +
    '<div class="stat"><b>' + fmtUsd(D.rows[0].implied_value_usd) + '</b><span>top implied</span></div>';

  /* ---- model explainer ---- */
  var peerNames = Object.keys(D.peers).sort(function (a, b) { return D.peers[b].peers - D.peers[a].peers; });
  var chips = peerNames.slice(0, 10).map(function (c) {
    return '<span class="peerchip">' + esc(c) + ' <b>&times;' + D.peers[c].multiple.toFixed(2) + '</b> · ' + D.peers[c].peers + ' peers</span>';
  }).join('');
  $('model-card').innerHTML =
    '<h2>How a row earns its value <span>· model ' + esc(D.model_version) + '</span></h2>' +
    '<p>Each protocol is priced the way the market already prices its kind: its TVL times the ' +
    '<b>peer multiple</b> — the median market-cap / TVL of the live-token protocols in its category, ' +
    'shrunk toward the global median of &times;' + D.global_peer_multiple.toFixed(2) + ' when a category has few live peers. ' +
    'Each ratio is capped at &times;' + D.model.ratio_cap + ' first, so a thin-TVL outlier cannot set its whole category — ' +
    'then adjusted for its 7-day growth (clamped to &minus;50%…+100%, weight ' + D.model.growth_weight + ') and for how long it has run with no token.</p>' +
    '<p><code>implied = TVL &times; peer &times; (1 + growth &times; ' + D.model.growth_weight + ') &times; maturity</code></p>' +
    '<div class="peerchips">' + chips + '</div>';

  /* ---- filter controls ---- */
  var cats = [], chains = [];
  D.rows.forEach(function (r) {
    if (r.category && cats.indexOf(r.category) < 0) cats.push(r.category);
    (r.chains || []).forEach(function (c) { if (chains.indexOf(c) < 0) chains.push(c); });
  });
  cats.sort(); chains.sort();
  cats.forEach(function (c) { $('cat').insertAdjacentHTML('beforeend', '<option>' + esc(c) + '</option>'); });
  chains.forEach(function (c) { $('chain').insertAdjacentHTML('beforeend', '<option>' + esc(c) + '</option>'); });

  var selected = null;

  function filtered() {
    var q = $('q').value.trim().toLowerCase();
    var cat = $('cat').value, chain = $('chain').value, watch = $('watch').checked;
    var list = D.rows.filter(function (r) {
      if (watch && !isWatch(r)) return false;
      if (cat && r.category !== cat) return false;
      if (chain && (r.chains || []).indexOf(chain) < 0) return false;
      if (q && r.name.toLowerCase().indexOf(q) < 0 && r.slug.toLowerCase().indexOf(q) < 0) return false;
      return true;
    });
    var sort = $('sort').value;
    var by = {
      rank: function (a, b) { return a.rank - b.rank; },
      tvl: function (a, b) { return b.tvl_usd - a.tvl_usd; },
      growth: function (a, b) { return (b.change_7d || 0) - (a.change_7d || 0); },
      age: function (a, b) { return (b.age_days || 0) - (a.age_days || 0); },
      name: function (a, b) { return a.name < b.name ? -1 : 1; },
    }[sort];
    return list.sort(by);
  }

  function renderBoard() {
    var list = filtered();
    $('count').innerHTML = '<b>' + list.length + '</b> of ' + D.board_size + ' pre-token protocols shown';
    $('rows').innerHTML = list.map(function (r) {
      var chain = (r.chains || [])[0] || '—';
      var extra = (r.chains || []).length > 1 ? ' <span class="sub">+' + ((r.chains || []).length - 1) + ' more</span>' : '';
      return '<tr data-slug="' + esc(r.slug) + '"' + (selected === r.slug ? ' class="selected"' : '') + '>' +
        '<td class="num">' + r.rank + '</td>' +
        '<td><span class="name">' + esc(r.name) + '</span>' + (isWatch(r) ? '<span class="badge">WATCHLIST</span>' : '') +
        '<span class="sub">' + esc(r.slug) + '</span></td>' +
        '<td>' + esc(r.category || '—') + '</td>' +
        '<td>' + esc(chain) + extra + '</td>' +
        '<td class="num">' + fmtUsd(r.tvl_usd) + '</td>' +
        '<td class="num">' + fmtPct(r.change_7d) + '</td>' +
        '<td class="num">' + fmtAge(r.age_days) + '</td>' +
        '<td class="num">&times;' + r.peer_multiple.toFixed(2) + '</td>' +
        '<td class="num"><b>' + fmtUsd(r.implied_value_usd) + '</b></td></tr>';
    }).join('');
  }

  function showDetail(slug) {
    var r = null;
    D.rows.forEach(function (x) { if (x.slug === slug) r = x; });
    if (!r) return;
    selected = slug;
    renderBoard();
    var steps = (r.farm_steps || []).map(function (s) { return '<li><p>' + esc(s) + '</p></li>'; }).join('');
    $('detail').innerHTML =
      '<h2><span class="rankno">#' + r.rank + '</span>' + esc(r.name) + (isWatch(r) ? '<span class="badge">WATCHLIST</span>' : '') + '</h2>' +
      '<div class="meta"><span>Category <b>' + esc(r.category || '—') + '</b></span>' +
      '<span>Chains <b>' + esc((r.chains || []).join(', ') || '—') + '</b></span>' +
      '<span>TVL <b>' + fmtUsd(r.tvl_usd) + '</b></span>' +
      '<span>7-day <b>' + (r.change_7d === null ? 'n/a' : (r.change_7d > 0 ? '+' : '') + r.change_7d.toFixed(1) + '%') + '</b></span>' +
      '<span>Age <b>' + fmtAge(r.age_days) + '</b></span></div>' +
      '<div class="working">' +
      '<div><span>Implied value</span><b>' + fmtUsd(r.implied_value_usd) + '</b></div>' +
      '<div><span>Peer multiple</span><b>&times;' + r.peer_multiple.toFixed(2) + '</b></div>' +
      '<div><span>Growth &times;</span><b>' + r.growth_multiplier.toFixed(2) + '</b></div>' +
      '<div><span>Maturity &times;</span><b>' + r.maturity_multiplier.toFixed(2) + '</b></div>' +
      '</div>' +
      '<h3>Farm plan — six steps, with cost and time</h3>' +
      '<ol class="steps">' + steps + '</ol>';
    $('detail').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  $('rows').addEventListener('click', function (e) {
    var tr = e.target.closest('tr[data-slug]');
    if (tr) showDetail(tr.getAttribute('data-slug'));
  });
  ['q', 'cat', 'chain', 'sort', 'watch'].forEach(function (id) {
    $(id).addEventListener('input', renderBoard);
    $(id).addEventListener('change', renderBoard);
  });

  /* ---- tabs ---- */
  function tab(which) {
    var board = which === 'board';
    $('tab-board').classList.toggle('active', board);
    $('tab-live').classList.toggle('active', !board);
    $('tab-board').setAttribute('aria-selected', String(board));
    $('tab-live').setAttribute('aria-selected', String(!board));
    $('view-board').classList.toggle('hidden', !board);
    $('view-live').classList.toggle('hidden', board);
  }
  $('tab-board').addEventListener('click', function () { tab('board'); });
  $('tab-live').addEventListener('click', function () { tab('live'); });

  /* ---- live view ---- */
  $('live-rows').innerHTML = D.live.map(function (p) {
    return '<tr><td><span class="name">' + esc(p.name) + '</span><span class="sub">' + esc(p.slug) + '</span></td>' +
      '<td>' + esc(p.category || '—') + '</td>' +
      '<td>' + esc((p.chains || [])[0] || '—') + '</td>' +
      '<td class="num">' + fmtUsd(p.tvl_usd) + '</td>' +
      '<td class="num">' + fmtUsd(p.mcap_usd || 0) + '</td>' +
      '<td class="num">&times;' + (p.mcap_tvl === null ? '—' : p.mcap_tvl.toFixed(2)) + '</td>' +
      '<td class="num">' + fmtPct(p.change_7d) + '</td></tr>';
  }).join('');

  /* ---- footer ---- */
  $('formula').textContent = 'implied = TVL × peer multiple × growth × maturity.';
  $('asof').textContent = D.as_of;

  /* ---- first paint ---- */
  $('detail').classList.add('empty');
  $('detail').innerHTML = '<p>Select a protocol above to see its detail and farm plan.</p>';
  renderBoard();
})();
