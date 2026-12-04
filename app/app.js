// Task Trail front end: renders the backlog and writes every change through the local API.
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const PRIOS = [1, 2, 3, 4, 0];
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const parse = s => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
  const days = s => Math.round((parse(s) - today) / 864e5);
  const fmt = s => { const [y, m, d] = s.split('-'); return `${d}/${m}/${y}`; };

  let T = I18N.en;
  let data = {tasks: [], areas: [], someday: {groups: []}, settings: {}};
  const state = {prio: new Set(PRIOS), area: null, wait: false, q: ''};

  // ---------- API ----------
  async function api(method, path, body) {
    const res = await fetch(path, {
      method,
      headers: body ? {'Content-Type': 'application/json'} : {},
      body: body ? JSON.stringify(body) : undefined,
    });
    const json = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(json.error || res.statusText);
    return json;
  }
  const banner = msg => { const b = $('banner'); b.textContent = msg || ''; b.hidden = !msg; };

  async function load() {
    try {
      data = await api('GET', '/api/data');
      banner('');
    } catch (e) {
      banner(T.offline);
      return;
    }
    T = I18N[data.settings.lang] || I18N.en;
    document.documentElement.lang = data.settings.lang || 'en';
    const title = data.settings.title || 'Task Trail';
    document.title = title; $('title').textContent = title;
    staticText();
    renderAll();
  }

  async function patch(id, fields) {
    const row = document.getElementById('r-' + id);
    if (row) row.classList.add('busy');
    try {
      const saved = await api('PATCH', '/api/tasks/' + encodeURIComponent(id), fields);
      data.tasks = data.tasks.map(t => (t.id === saved.id ? saved : t));
      banner('');
    } catch (e) {
      banner(e instanceof TypeError ? T.offline : T.saveFail(e.message));
    }
    renderAll();
  }

  // ---------- static text & controls ----------
  function staticText() {
    document.querySelectorAll('[data-t]').forEach(el => { el.textContent = T[el.dataset.t]; });
    $('q').placeholder = T.search; $('q').setAttribute('aria-label', T.search);
    const keep = $('fArea').value;
    $('fArea').innerHTML = data.areas.map(a => `<option value="${esc(a.key)}">${esc(a.name)}</option>`).join('');
    if (keep) $('fArea').value = keep;
    $('labels').innerHTML = [...new Set(data.tasks.map(t => t.label))].sort().map(l => `<option value="${esc(l)}">`).join('');
    $('areas').innerHTML = data.areas.map(a => `<button class="chip" data-a="${esc(a.key)}" aria-pressed="${state.area === a.key}">${esc(a.name)}</button>`).join('');
    $('foot').textContent = T.foot('data/');
  }

  $('tabs').addEventListener('click', e => {
    const b = e.target.closest('.tab'); if (!b) return;
    const p = +b.dataset.p;
    state.prio.has(p) ? state.prio.delete(p) : state.prio.add(p);
    renderAll();
  });
  $('areas').addEventListener('click', e => {
    const b = e.target.closest('.chip'); if (!b) return;
    state.area = state.area === b.dataset.a ? null : b.dataset.a;
    $('areas').querySelectorAll('.chip').forEach(c => c.setAttribute('aria-pressed', c.dataset.a === state.area));
    renderAll();
  });
  $('onlyWait').addEventListener('click', e => {
    state.wait = !state.wait; e.currentTarget.setAttribute('aria-pressed', state.wait); renderAll();
  });
  $('q').addEventListener('input', e => { state.q = e.target.value.trim().toLowerCase(); renderAll(); });

  // Label typed in the form → pick the area that label usually has.
  $('addForm').label.addEventListener('change', e => {
    const hit = data.tasks.find(t => t.label.toLowerCase() === e.target.value.trim().toLowerCase());
    if (hit) $('fArea').value = hit.area;
  });
  $('addForm').addEventListener('submit', async e => {
    e.preventDefault();
    const f = new FormData(e.target);
    const body = Object.fromEntries([...f.entries()].filter(([, v]) => String(v).trim() !== ''));
    body.prio = +body.prio;
    body.label = body.label.trim().toUpperCase();
    try {
      const t = await api('POST', '/api/tasks', body);
      data.tasks.push(t);
      e.target.reset();
      $('addMsg').textContent = T.added(t.id);
      staticText(); renderAll(); jumpTo(t.id);
    } catch (err) {
      $('addMsg').textContent = err instanceof TypeError ? T.offline : T.saveFail(err.message);
    }
  });

  // ---------- rendering ----------
  const isActive = t => t.status === 'open' || t.status === 'waiting';
  const match = t => (!state.area || t.area === state.area) && (!state.wait || t.status === 'waiting') &&
    (!state.q || `${t.text} ${t.label} ${t.id} ${t.note || ''}`.toLowerCase().includes(state.q));

  function row(t) {
    const done = t.status === 'done';
    const due = t.due && isActive(t) ? `<span class="tag due ${days(t.due) < 0 ? 'late' : ''}">${esc(t.dueNote || fmt(t.due))}</span>` : '';
    const wait = t.status === 'waiting' ? `<button class="tag wait" data-wait="${esc(t.id)}" title="${esc(T.toggleWait)}">${esc(T.waiting)}</button>` : '';
    const link = t.link && /^https?:\/\//.test(t.link) ? `<a class="lnk" href="${esc(t.link)}" target="_blank" rel="noopener">${esc(t.linkText || T.open)} ↗</a>` : '';
    const review = t.status === 'review'
      ? `<div class="actions"><button class="mini" data-set="done" data-id="${esc(t.id)}">${esc(T.confirm)}</button><button class="mini" data-set="open" data-id="${esc(t.id)}">${esc(T.reopen)}</button></div>` : '';
    const why = [t.note, done && t.closed ? T.closed(fmt(t.closed)) : ''].filter(Boolean).join(' · ');
    return `<div class="row ${done ? 'ck' : ''}" id="r-${esc(t.id)}">
      <input type="checkbox" id="c-${esc(t.id)}" data-id="${esc(t.id)}" ${done ? 'checked' : ''} aria-label="${esc(T.markDone(t.id))}">
      <div><div class="meta"><span class="id">${esc(t.id)}</span><span class="tag">${esc(t.label)}</span>${wait}${due}${t.ref ? `<span>${T.ref} ${esc(t.ref)}</span>` : ''}</div>
      <label class="txt" for="c-${esc(t.id)}">${esc(t.text)}</label>${link}
      ${why ? `<div class="why">${esc(why)}</div>` : ''}${review}</div></div>`;
  }

  function renderAll() {
    const active = data.tasks.filter(isActive);
    $('tabs').innerHTML = PRIOS.map(p => `<button class="tab t${p}" data-p="${p}" aria-pressed="${state.prio.has(p)}"><span>${p ? 'P' + p : esc(T.tabNone)}</span><b>${active.filter(t => t.prio === p).length}</b></button>`).join('');

    const dated = active.filter(t => t.due).sort((a, b) => a.due.localeCompare(b.due));
    $('dl').innerHTML = dated.map(t => {
      const n = days(t.due);
      const cls = n < 0 ? 'late' : n <= 7 ? 'soon' : '';
      const [, m, d] = t.due.split('-');
      const lab = n < 0 ? T.overdue : n === 0 ? T.today : n === 1 ? T.tomorrow : T.inDays(n);
      const short = t.text.replace(/^\[[^\]]+\]\s*/, '');
      return `<button class="d ${cls}" data-go="${esc(t.id)}"><div class="when">${d}/${m}<small>${esc(lab)}</small></div><p>${t.dueNote ? `<b>${esc(t.dueNote)}</b> · ` : ''}${esc(short.slice(0, 110))}${short.length > 110 ? '…' : ''}</p></button>`;
    }).join('');

    $('secs').innerHTML = PRIOS.filter(p => state.prio.has(p)).map(p => {
      const items = active.filter(t => t.prio === p && match(t))
        .sort((a, b) => (a.due || '9').localeCompare(b.due || '9') || a.label.localeCompare(b.label));
      return `<section class="sec"><h2 class="t${p}">${esc(T.prio[p])} <small>${esc(T.tasks(items.length))}</small></h2><div class="list">${items.map(row).join('') || `<div class="empty">${esc(T.empty)}</div>`}</div></section>`;
    }).join('');

    const review = data.tasks.filter(t => t.status === 'review' && match(t));
    $('reviewSec').hidden = !data.tasks.some(t => t.status === 'review');
    $('reviewList').innerHTML = review.map(row).join('') || `<div class="empty">${esc(T.empty)}</div>`;

    const done = data.tasks.filter(t => t.status === 'done' && match(t)).sort((a, b) => (b.closed || '').localeCompare(a.closed || ''));
    $('doneSum').textContent = T.doneSum(data.tasks.filter(t => t.status === 'done').length);
    $('doneList').innerHTML = done.map(row).join('') || `<div class="empty">${esc(T.empty)}</div>`;

    const groups = (data.someday && data.someday.groups) || [];
    $('somedaySec').hidden = !groups.length;
    $('somedayTitle').textContent = (data.someday && data.someday.title) || 'Someday';
    $('someday').innerHTML = groups.map(g => `<details><summary>${esc(g.group)} · ${g.items.length}</summary><ul>${g.items.map(i => `<li>${esc(i)}</li>`).join('')}</ul></details>`).join('');

    const late = dated.filter(t => days(t.due) < 0).length;
    $('sub').textContent = T.sub(active.length, active.filter(t => t.status === 'waiting').length, late);
  }

  // ---------- interactions on rows ----------
  document.addEventListener('change', e => {
    const c = e.target;
    if (!c.matches('.row input[type=checkbox]')) return;
    const t = data.tasks.find(x => x.id === c.dataset.id);
    patch(c.dataset.id, {status: c.checked ? 'done' : (t && t.status === 'done' ? 'open' : t.status)});
  });
  document.addEventListener('click', e => {
    const w = e.target.closest('[data-wait]');
    if (w) return patch(w.dataset.wait, {status: 'open'});
    const s = e.target.closest('[data-set]');
    if (s) return patch(s.dataset.id, {status: s.dataset.set});
  });
  // Shift+click on a task text toggles "waiting" without opening an editor.
  document.addEventListener('click', e => {
    const lab = e.target.closest('.txt');
    if (!lab || !e.shiftKey) return;
    e.preventDefault();
    const t = data.tasks.find(x => 'c-' + x.id === lab.htmlFor);
    if (t && isActive(t)) patch(t.id, {status: t.status === 'waiting' ? 'open' : 'waiting'});
  }, true);

  function jumpTo(id) {
    let el = document.getElementById('r-' + id);
    if (!el) {
      state.prio = new Set(PRIOS); state.area = null; state.wait = false; state.q = '';
      $('q').value = '';
      $('onlyWait').setAttribute('aria-pressed', 'false');
      $('areas').querySelectorAll('.chip').forEach(x => x.setAttribute('aria-pressed', 'false'));
      renderAll(); el = document.getElementById('r-' + id);
    }
    if (!el) return;
    const smooth = !matchMedia('(prefers-reduced-motion: reduce)').matches;
    el.scrollIntoView({behavior: smooth ? 'smooth' : 'auto', block: 'center'});
    el.classList.remove('flash'); void el.offsetWidth; el.classList.add('flash');
    const cb = el.querySelector('input'); if (cb) cb.focus({preventScroll: true});
  }
  $('dl').addEventListener('click', e => { const b = e.target.closest('[data-go]'); if (b) jumpTo(b.dataset.go); });

  // Re-read when the window gets focus again: picks up edits made in the file or by a git pull.
  addEventListener('focus', () => { if (!document.querySelector('.row.busy')) load(); });
  load();
})();
