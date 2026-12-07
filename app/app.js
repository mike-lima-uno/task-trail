// Task Trail front end: renders the backlog and writes every change through the local API.
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const STATUSES = ['open', 'in_progress', 'done'];
  const GROUPS = [1, 2, 3, 4, 0];  // P1, P2, P3, P4+ (4 and up), no priority
  const group = p => (p >= 4 ? 4 : p);
  const URL_RE = /\bhttps?:\/\/[^\s<>"']+[^\s<>"'.,;:!?)\]]/g;
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const parse = s => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
  const days = s => Math.round((parse(s) - today) / 864e5);
  const fmt = s => { const [y, m, d] = s.split('-'); const sep = T.dateSep || '/'; return `${d}${sep}${m}${sep}${y}`; };

  let T = I18N.en;
  let data = {tasks: [], areas: [], settings: {}, mode: {}, undo: {}};
  const undoUntil = {};  // task id -> time (ms) until "undo" is possible
  const state = {
    hiddenPrios: new Set(),  // priority groups switched off
    reorderAt: null,         // group whose "reorder priorities" question is open
    reorderMsg: '',
    ask: null,               // {id, fields, msg}: change waiting for a yes
    area: null,              // area filter: key, '' for "no area", null for all
    q: '',
    openId: null,            // task whose edit box is open
    showLog: new Set(),      // tasks whose comments are shown
    drafts: {},              // unsent text per task
    subPrio: {},             // priority chosen for the next subtask, per task
    confirmId: null,         // task asking "close with this solution?"
    selecting: false,
    selected: new Set(),
  };
  const byId = id => data.tasks.find(t => t.id === id);
  const isActive = t => t.status !== 'done';
  const childrenOf = id => data.tasks.filter(t => t.parent === id);
  const areaName = key => (data.areas.find(a => a.key === key) || {}).name || key;
  // Ancestors with a due date earlier than ``due`` (the main task chain).
  const earlierAncestor = (parentId, due) => {
    let p = parentId && byId(parentId);
    const seen = new Set();
    while (p && !seen.has(p.id)) {
      seen.add(p.id);
      if (p.due && due && p.due < due) return p;
      p = p.parent && byId(p.parent);
    }
    return null;
  };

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
  const failMsg = e => (e instanceof TypeError ? T.offline : T.saveFail(e.message));
  const keep = saved => {
    for (const t of [].concat(saved)) {
      const before = byId(t.id);
      if (t.status === 'done' && (!before || before.status !== 'done')) undoUntil[t.id] = Date.now() + 60000;
      if (t.status !== 'done') delete undoUntil[t.id];
      const i = data.tasks.findIndex(x => x.id === t.id);
      if (i >= 0) data.tasks[i] = t; else data.tasks.push(t);
    }
  };
  async function call(method, path, body) {
    try {
      const out = await api(method, path, body);
      banner('');
      return out;
    } catch (e) {
      banner(failMsg(e));
      return null;
    }
  }

  async function load() {
    try {
      data = await api('GET', '/api/data');
      banner('');
    } catch (e) {
      banner(T.offline);
      return;
    }
    T = {...I18N.en, ...(I18N[data.settings.lang] || {})};  // missing strings fall back to English
    for (const [id, sec] of Object.entries(data.undo || {})) undoUntil[id] = Date.now() + sec * 1000;
    document.documentElement.lang = data.settings.lang || 'en';
    const title = data.settings.title || 'Task Trail';
    document.title = (data.mode && data.mode.test ? '[TEST] ' : '') + title;
    $('title').textContent = title;
    $('mode').hidden = !(data.mode && data.mode.test);
    $('mode').textContent = T.testMode(data.mode && data.mode.storage);
    staticText();
    renderAll();
  }

  async function patch(id, fields, follow = false) {
    const saved = await call('PATCH', '/api/tasks/' + encodeURIComponent(id), fields);
    if (saved) keep(saved);
    renderAll();
    if (follow && saved && saved.status !== 'done') jumpTo(id, true);
  }

  // ---------- options shared by the form, the edit box and the bulk bar ----------
  const areaOptions = (current, emptyLabel) =>
    `<option value="">${esc(emptyLabel)}</option>` +
    data.areas.map(a => `<option value="${esc(a.key)}"${a.key === current ? ' selected' : ''}>${esc(a.name)}</option>`).join('') +
    `<option value="__new__">${esc(T.newArea)}</option>`;
  const prioOptions = current => GROUPS.map(g => `<option value="${g}"${g === group(current || 0) ? ' selected' : ''}>${esc(g ? T.prioBtn(g) : T.tabNone)}</option>`).join('');

  function staticText() {
    document.querySelectorAll('[data-t]').forEach(el => { el.textContent = T[el.dataset.t]; });
    $('q').placeholder = T.search; $('q').setAttribute('aria-label', T.search);
    $('menuBtn').setAttribute('aria-label', T.menuLabel); $('menuBtn').title = T.menuLabel;
    const keepArea = $('fArea').value;
    $('fArea').innerHTML = areaOptions(keepArea && keepArea !== '__new__' ? keepArea : '', T.noArea);
    const keepPrio = $('fPrio').value === '' ? 3 : +$('fPrio').value;
    $('fPrio').innerHTML = prioOptions(keepPrio);
    $('fParent').placeholder = T.none;
    $('parents').innerHTML = data.tasks.filter(isActive)
      .map(t => `<option value="${esc(t.id)}" label="${esc(t.text.slice(0, 70))}">`).join('');
    const chips = [[null, T.allAreas], ...data.areas.map(a => [a.key, a.name])];
    if (data.tasks.some(t => isActive(t) && !t.area)) chips.push(['', T.noAreaChip]);
    $('areas').innerHTML = chips.map(([k, n]) => `<button class="chip" data-a="${k === null ? '*' : esc(k)}" aria-pressed="${state.area === k}">${esc(n)}</button>`).join('');
    $('bulkStatus').innerHTML = `<option value="">${esc(T.bulkStatus)}</option>` + STATUSES.map(s => `<option value="${s}">${esc(T.st[s])}</option>`).join('');
    $('bulkArea').innerHTML = areaOptions(null, T.bulkArea).replace('<option value="">', '<option value="" disabled selected>') ;
    $('bulkArea').insertAdjacentHTML('beforeend', `<option value="__none__">${esc(T.noArea)}</option>`);
    $('bulkParent').placeholder = T.bulkParent;
    $('foot').textContent = T.foot();
  }

  // ---------- new area, inline (no browser dialog) ----------
  function askNewArea(select, onDone) {
    select.hidden = true;
    const box = document.createElement('span');
    box.className = 'newarea';
    box.innerHTML = `<input maxlength="60" placeholder="${esc(T.newAreaAsk)}"><button class="mini" type="button">OK</button><button class="mini" type="button" aria-label="${esc(T.cancel)}">✕</button>`;
    select.after(box);
    const [input, ok, cancel] = box.children;
    input.focus();
    const finish = key => { box.remove(); select.hidden = false; onDone(key); };
    ok.addEventListener('click', async () => {
      const name = input.value.trim();
      if (!name) return input.focus();
      const area = await call('POST', '/api/areas', {name});
      if (!area) return;
      if (!data.areas.some(a => a.key === area.key)) data.areas.push(area);
      staticText();
      finish(area.key);
    });
    cancel.addEventListener('click', () => finish(null));
    input.addEventListener('keydown', e => {
      if (e.key === 'Enter') { e.preventDefault(); ok.click(); }
      if (e.key === 'Escape') { e.stopPropagation(); cancel.click(); }
    });
  }

  // ---------- controls ----------
  $('tabs').addEventListener('click', e => {
    const b = e.target.closest('.tab'); if (!b) return;
    const p = +b.dataset.p;
    state.hiddenPrios.has(p) ? state.hiddenPrios.delete(p) : state.hiddenPrios.add(p);
    renderAll();
  });
  $('areas').addEventListener('click', e => {
    const b = e.target.closest('.chip'); if (!b) return;
    const k = b.dataset.a === '*' ? null : b.dataset.a;
    state.area = state.area === k ? null : k;
    staticText(); renderAll();
  });
  $('selectMode').addEventListener('click', () => {
    state.selecting = !state.selecting;
    if (!state.selecting) state.selected.clear();
    state.openId = null;
    $('selectMode').setAttribute('aria-pressed', state.selecting);
    $('bulkMsg').textContent = '';
    renderAll();
  });
  $('q').addEventListener('input', e => { state.q = e.target.value.trim().toLowerCase(); renderAll(); });

  $('fArea').addEventListener('change', e => {
    if (e.target.value === '__new__') askNewArea(e.target, key => { e.target.value = key || ''; });
  });
  $('fParent').addEventListener('change', e => {  // a subtask takes its main task's area
    const p = byId(e.target.value.trim());
    if (p && p.area && !$('fArea').value) $('fArea').value = p.area;
  });
  $('addForm').addEventListener('submit', async e => {
    e.preventDefault();
    const f = new FormData(e.target);
    const body = Object.fromEntries([...f.entries()].map(([k, v]) => [k, String(v).trim()]).filter(([, v]) => v !== '' && v !== '__new__'));
    body.prio = +body.prio || 0;
    const before = earlierAncestor(body.parent, body.due);
    if (before && $('addMsg').dataset.confirmed !== JSON.stringify(body)) {
      $('addMsg').dataset.confirmed = JSON.stringify(body);
      $('addMsg').innerHTML = `${esc(T.dueAsk(fmt(body.due), before.id, fmt(before.due)))} <button type="submit" class="mini">${esc(T.saveAnyway)}</button>`;
      return;
    }
    delete $('addMsg').dataset.confirmed;
    const t = await call('POST', '/api/tasks', body);
    if (!t) return;
    keep(t);
    e.target.reset();
    $('addMsg').textContent = T.added(t.id);
    staticText(); renderAll(); jumpTo(t.id);
  });

  // ---------- rendering ----------
  const logText = t => (t.log || []).map(l => l.text).join(' ');
  const match = t => (state.area === null || (t.area || '') === state.area) &&
    (!state.q || `${t.id} ${t.text} ${areaName(t.area) || ''} ${logText(t)}`.toLowerCase().includes(state.q));
  // A task sits under its main task while that one is still active.
  const nestedUnder = t => { const p = t.parent && byId(t.parent); return p && isActive(p) ? p : null; };
  const subtreeMatches = t => match(t) || childrenOf(t.id).some(c => isActive(c) && subtreeMatches(c));
  const sortTasks = (a, b) => (a.due || '9').localeCompare(b.due || '9') || a.id.localeCompare(b.id, undefined, {numeric: true});
  const linksOf = t => [...new Set([...(t.text.match(URL_RE) || []), ...(t.log || []).flatMap(l => l.text.match(URL_RE) || [])])];

  function meta(t, depth) {
    const tags = [`<span class="id">${esc(t.id)}</span>`];
    if (t.area) tags.push(`<span class="tag">${esc(areaName(t.area))}</span>`);
    if (depth > 0 || (t.parent && !nestedUnder(t)) || t.prio > 4) tags.push(`<span class="tag pr p${group(t.prio)}">${esc(T.prioShort(t.prio))}</span>`);
    if (t.status === 'in_progress') tags.push(`<span class="tag prog">${esc(T.inProgress)}</span>`);
    if (t.due && isActive(t)) tags.push(`<span class="tag due ${days(t.due) < 0 ? 'late' : ''}">${esc(fmt(t.due))}</span>`);
    const kids = childrenOf(t.id);
    if (kids.length) tags.push(`<span class="tag sub">${esc(T.subtasks(kids.filter(k => k.status === 'done').length, kids.length))}</span>`);
    if (t.parent && depth === 0) {
      const p = byId(t.parent);
      tags.push(`<span>${esc(T.subOf(t.parent, p && !isActive(p) ? T.st.done : ''))}</span>`);
    }
    const log = t.log || [];
    if (log.some(l => l.kind === 'solution')) tags.push(`<span class="tag sol">${esc(T.hasSolution)}</span>`);
    if (log.length) tags.push(`<button class="tag talk" data-log-toggle="${esc(t.id)}" aria-expanded="${state.showLog.has(t.id) || state.openId === t.id}" title="${esc(T.toggleLog)}">${esc(T.comments(log.length))}</button>`);
    return tags.join('');
  }

  function logBox(t) {
    const links = linksOf(t);
    const items = (t.log || []).map(l => `<li class="${l.kind}"><span class="ld">${esc(fmt(l.date))}</span>${l.kind === 'solution' ? `<span class="tag sol">${esc(T.kind.solution)}</span> ` : ''}${esc(l.text)}</li>`).join('');
    const linkList = links.length ? `<div class="links">${links.map(u => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(u.replace(/^https?:\/\/(www\.)?/, '').slice(0, 60))} ↗</a>`).join('')}</div>` : '';
    return items || linkList ? `<div class="logbox">${items ? `<ol class="log">${items}</ol>` : ''}${linkList}</div>` : '';
  }

  function editBox(t) {
    const status = STATUSES.map(s => `<button class="mini st-${s}${s === t.status ? ' on' : ''}" data-status="${s}" aria-pressed="${s === t.status}">${esc(T.st[s])}</button>`).join('');
    const prioBtns = GROUPS.map(g => `<button class="mini${g === group(t.prio) ? ' on' : ''}" data-prio="${g}" aria-pressed="${g === group(t.prio)}">${esc(T.prioBtn(g))}</button>`).join('');
    const ask = state.ask && state.ask.id === t.id
      ? `<div class="confirm warn" role="alertdialog"><b>${esc(state.ask.msg)}</b><button class="btn sm" data-ask="yes">${esc(T.saveAnyway)}</button><button class="mini" data-ask="no">${esc(T.no)}</button></div>` : '';
    const confirm = state.confirmId === t.id
      ? `<div class="confirm" role="alertdialog" aria-label="${esc(T.closeAsk)}"><b>${esc(T.closeAsk)}</b><button class="btn sm sol" data-close="yes">${esc(T.closeYes)}</button><button class="btn sm ghost" data-close="no">${esc(T.closeNo)}</button><button class="mini" data-close="cancel">${esc(T.cancel)}</button></div>`
      : `<div class="actions spread"><span><button class="btn sm" data-log="comment">${esc(T.addComment)}</button> <button class="btn sm ghost" data-sub>${esc(T.addSub)}</button></span><span class="mut small">${esc(T.escHint)}</span><button class="btn sm sol" data-log="solution">${esc(T.addSolution)}</button></div>`;
    const pending = state.ask && state.ask.id === t.id ? state.ask.fields : {};
    const shown = k => (k in pending ? pending[k] : t[k]) || '';
    return `<div class="detail" data-detail="${esc(t.id)}">
      <div class="drow spread"><span class="seg">${status}</span><span class="seg">${prioBtns}</span></div>
      <div class="dgrid">
        <label><span>${esc(T.fArea)}</span><select data-f="area" data-area-select>${areaOptions(t.area, T.noArea)}</select></label>
        <label><span>${esc(T.subPrio)}</span><select class="subprio" data-subprio="${esc(t.id)}">${prioOptions(state.subPrio[t.id] ?? t.prio)}</select></label>
        <label><span>${esc(T.fDue)}</span><input data-f="due" type="date" value="${esc(shown('due'))}"></label>
        <label><span>${esc(T.fParentShort)}</span><span class="pair"><input data-f="parent" value="${esc(shown('parent'))}" list="parents" placeholder="${esc(T.none)}"><button class="mini" type="button" data-move>${esc(T.move)}</button></span></label>
      </div>
      ${ask}
      <textarea data-draft="${esc(t.id)}" rows="2" maxlength="2000" placeholder="${esc(T.logPlaceholder)}">${esc(state.drafts[t.id] || '')}</textarea>
      ${confirm}
    </div>`;
  }

  function row(t, depth = 0) {
    const done = t.status === 'done';
    const open = state.openId === t.id && !done;
    const sel = state.selected.has(t.id);
    const showLog = state.showLog.has(t.id) || open;
    const canUndo = done && undoUntil[t.id] > Date.now();
    const closed = done && t.closed ? `<div class="why">${esc(T.closed(fmt(t.closed)))} ${canUndo
      ? `<button class="mini undo" data-undo="${esc(t.id)}">${esc(T.undo)}</button>`
      : `<button class="mini" data-reopen="${esc(t.id)}">${esc(T.reopen)}</button>`}</div>` : '';
    // In select mode the box selects; it never closes a task.
    const box = state.selecting
      ? `<input type="checkbox" class="selbox" data-select="${esc(t.id)}" ${sel ? 'checked' : ''} ${done ? 'disabled' : ''} aria-label="${esc(T.selectTask(t.id))}">`
      : `<input type="checkbox" data-id="${esc(t.id)}" ${done ? 'checked disabled' : ''} aria-label="${esc(T.markDone(t.id))}">`;
    return `<div class="row${done ? ' ck' : ''}${open ? ' open' : ''}${sel ? ' sel' : ''}${depth ? ' child' : ''}" id="r-${esc(t.id)}" style="--depth:${depth}">
      ${box}
      <div class="body"><div class="meta">${meta(t, depth)}</div>
      <button class="txt" data-open="${esc(t.id)}" aria-expanded="${open}" ${state.selecting ? `aria-pressed="${sel}"` : ''}>${esc(t.text)}</button>
      ${showLog ? logBox(t) : (linksOf(t).length ? logBox({...t, log: []}) : '')}
      ${closed}${open ? editBox(t) : ''}</div></div>`;
  }

  function tree(t, depth = 0) {
    const kids = childrenOf(t.id).filter(c => isActive(c) && subtreeMatches(c))
      .sort((a, b) => (a.prio || 1e9) - (b.prio || 1e9) || sortTasks(a, b));
    return row(t, depth) + kids.map(c => tree(c, depth + 1)).join('');
  }

  // "Task closed - undo (45 s)" for every task closed less than a minute ago.
  function renderToast() {
    const now = Date.now();
    const live = Object.entries(undoUntil).filter(([id, until]) => until > now && byId(id) && byId(id).status === 'done');
    $('toast').hidden = !live.length;
    $('toast').innerHTML = live.map(([id, until]) =>
      `<div class="toast-item"><span>${esc(T.undoToast(id))}</span><button class="mini undo" data-undo="${esc(id)}">${esc(T.undo)} (${Math.ceil((until - now) / 1000)} s)</button></div>`).join('');
  }
  setInterval(() => { if (Object.keys(undoUntil).length) { renderToast(); for (const [id, until] of Object.entries(undoUntil)) if (until <= Date.now()) { delete undoUntil[id]; renderAll(); } } }, 1000);

  // The change "reorder priorities" would make, shown before it is applied.
  function reorderPlan() {
    const used = [...new Set(data.tasks.filter(isActive).map(t => t.prio))].filter(Boolean).sort((a, b) => a - b);
    const map = used.map((p, i) => [p, i + 1]).filter(([a, b]) => a !== b);
    const moved = new Set(map.map(([a]) => a));
    return {map, count: data.tasks.filter(t => isActive(t) && moved.has(t.prio)).length};
  }
  function reorderBox() {
    if (state.reorderMsg) return `<div class="confirm"><b>${esc(state.reorderMsg)}</b><button class="mini" data-reorder-close>OK</button></div>`;
    const plan = reorderPlan();
    if (!plan.map.length) return `<div class="confirm"><b>${esc(T.reorderNone)}</b><button class="mini" data-reorder-close>OK</button></div>`;
    const text = plan.map.map(([a, b]) => `P${a} → P${b}`).join(', ');
    return `<div class="confirm"><b>${esc(T.reorderAsk(text, plan.count))}</b><button class="btn sm" data-reorder-yes>${esc(T.reorderYes)}</button><button class="mini" data-reorder-close>${esc(T.cancel)}</button></div>`;
  }

  function renderAll() {
    const active = data.tasks.filter(isActive);
    $('tabs').innerHTML = GROUPS.map(g => `<button class="tab t${g}" data-p="${g}" aria-pressed="${!state.hiddenPrios.has(g)}"><span>${g ? esc(T.prioBtn(g)) : esc(T.tabNone)}</span><b>${active.filter(t => group(t.prio) === g).length}</b></button>`).join('');

    const dated = active.filter(t => t.due).sort((a, b) => a.due.localeCompare(b.due));
    $('dl').innerHTML = dated.map(t => {
      const n = days(t.due);
      const cls = n < 0 ? 'late' : n <= 7 ? 'soon' : '';
      const [, m, d] = t.due.split('-');
      const lab = n < 0 ? T.overdue : n === 0 ? T.today : n === 1 ? T.tomorrow : T.inDays(n);
      const short = t.text.replace(/^\[[^\]]+\]\s*/, '');
      return `<button class="d ${cls}" data-go="${esc(t.id)}"><div class="when">${d}/${m}<small>${esc(lab)}</small></div><p>${esc(short.slice(0, 110))}${short.length > 110 ? '…' : ''}</p></button>`;
    }).join('');

    const roots = active.filter(t => !nestedUnder(t));
    const byPrio = (a, b) => a.prio - b.prio || sortTasks(a, b);
    $('secs').innerHTML = GROUPS.filter(g => !state.hiddenPrios.has(g) && roots.some(t => group(t.prio) === g)).map(g => {
      const html = roots.filter(t => group(t.prio) === g && subtreeMatches(t)).sort(g === 4 ? byPrio : sortTasks).map(t => tree(t)).join('');
      const count = (html.match(/class="row/g) || []).length;
      return `<section class="sec"><h2 class="t${g}">${esc(T.prio(g))} <small>${esc(T.tasks(count))}</small><button class="reorder" data-reorder="${g}">${esc(T.reorder).replace('\n', '<br>')}</button></h2>${state.reorderAt === g ? reorderBox() : ''}<div class="list">${html || `<div class="empty">${esc(T.empty)}</div>`}</div></section>`;
    }).join('');

    const done = data.tasks.filter(t => t.status === 'done' && match(t)).sort((a, b) => (b.closed || '').localeCompare(a.closed || ''));
    $('doneSum').textContent = T.doneSum(data.tasks.filter(t => t.status === 'done').length);
    $('doneList').innerHTML = done.map(t => row(t)).join('') || `<div class="empty">${esc(T.empty)}</div>`;

    const late = dated.filter(t => days(t.due) < 0).length;
    $('sub').textContent = T.sub(active.filter(t => t.status === 'open').length, active.filter(t => t.status === 'in_progress').length, late);

    renderToast();
    document.body.classList.toggle('selecting', state.selecting);
    $('bulk').hidden = !state.selecting;
    $('bulkCount').textContent = T.selected(state.selected.size);
    $('bulkPrio').innerHTML = GROUPS.map(g => `<button class="mini" data-bulk-prio="${g}">${esc(T.prioBtn(g))}</button>`).join('');
  }

  // ---------- task interactions ----------
  async function addLog(id, kind, close = false) {
    const text = (state.drafts[id] || '').trim();
    if (!text) { const b = document.querySelector(`[data-draft="${CSS.escape(id)}"]`); if (b) b.focus(); return; }
    const saved = await call('POST', `/api/tasks/${encodeURIComponent(id)}/log`, {kind, text, close});
    state.confirmId = null;
    if (saved) {
      keep(saved);
      delete state.drafts[id];
      if (saved.status === 'done') state.openId = null;
    }
    renderAll();
  }
  async function addSubtask(id) {
    const text = (state.drafts[id] || '').trim();
    if (!text) { const b = document.querySelector(`[data-draft="${CSS.escape(id)}"]`); if (b) b.focus(); return; }
    const p = byId(id);
    const body = {text, parent: id, prio: state.subPrio[id] ?? p.prio};
    if (p.area) body.area = p.area;
    const t = await call('POST', '/api/tasks', body);
    if (!t) return;
    keep(t);
    delete state.drafts[id];
    delete state.subPrio[id];
    state.openId = t.id;  // the edit box moves to the new subtask
    state.confirmId = null;
    staticText(); renderAll(); jumpTo(t.id, true);
    const box = document.querySelector(`[data-draft="${CSS.escape(t.id)}"]`); if (box) box.focus({preventScroll: true});
  }

  document.addEventListener('change', e => {
    const c = e.target;
    if (c.dataset && c.dataset.select) {
      const id = c.dataset.select;
      c.checked ? state.selected.add(id) : state.selected.delete(id);
      return renderAll();
    }
    if (c.matches('.row > input[type=checkbox][data-id]')) {
      if (c.checked && !state.selecting) patch(c.dataset.id, {status: 'done'}, true);
      return;
    }
    const box = c.closest('[data-detail]');
    if (box && c.dataset.f) {
      const id = box.dataset.detail;
      if (c.value === '__new__') return askNewArea(c, key => { if (key) patch(id, {area: key}); else c.value = byId(id).area || ''; });
      return change(id, {[c.dataset.f]: c.value.trim()});
    }
  });
  // Save a field; a due date later than a main task's asks first.
  function change(id, fields) {
    const t = byId(id);
    const due = 'due' in fields ? fields.due : t.due;
    const parent = 'parent' in fields ? fields.parent : t.parent;
    const before = ('due' in fields || 'parent' in fields) && earlierAncestor(parent, due);
    if (before) {
      state.ask = {id, fields, msg: T.dueAsk(fmt(due), before.id, fmt(before.due))};
      return renderAll();
    }
    state.ask = null;
    return patch(id, fields, !('area' in fields));
  }

  document.addEventListener('input', e => {
    if (e.target.dataset && e.target.dataset.subprio) state.subPrio[e.target.dataset.subprio] = +e.target.value;
    if (e.target.dataset && e.target.dataset.draft) state.drafts[e.target.dataset.draft] = e.target.value;
  });
  document.addEventListener('click', e => {
    const t = e.target;
    const toggle = t.closest('[data-log-toggle]');
    if (toggle) {
      const id = toggle.dataset.logToggle;
      if (state.openId === id) state.openId = null;
      else state.showLog.has(id) ? state.showLog.delete(id) : state.showLog.add(id);
      return renderAll();
    }
    const open = t.closest('[data-open]');
    if (open) {
      const id = open.dataset.open;
      if (state.selecting) {
        if (isActive(byId(id))) state.selected.has(id) ? state.selected.delete(id) : state.selected.add(id);
      } else if (isActive(byId(id))) {
        state.openId = state.openId === id ? null : id;
        state.confirmId = null;
      } else {
        state.showLog.has(id) ? state.showLog.delete(id) : state.showLog.add(id);
      }
      renderAll();
      const el = document.getElementById('r-' + id);
      if (el && state.openId === id) el.scrollIntoView({block: 'nearest'});
      return;
    }
    const ro = t.closest('[data-reorder]');
    if (ro) { const g = +ro.dataset.reorder; state.reorderAt = state.reorderAt === g ? null : g; state.reorderMsg = ''; return renderAll(); }
    if (t.closest('[data-reorder-close]')) { state.reorderAt = null; state.reorderMsg = ''; return renderAll(); }
    if (t.closest('[data-reorder-yes]')) {
      call('POST', '/api/priorities/compact', {}).then(changed => {
        if (!changed) return;
        keep(changed);
        state.reorderMsg = T.reorderDone(changed.length);
        staticText(); renderAll();
      });
      return;
    }
    const undo = t.closest('[data-undo]');
    if (undo) {
      const id = undo.dataset.undo;
      call('POST', `/api/tasks/${encodeURIComponent(id)}/undo`, {}).then(back => {
        delete undoUntil[id];
        if (back) { keep(back); renderAll(); jumpTo(id); } else renderAll();
      });
      return;
    }
    const reopen = t.closest('[data-reopen]');
    if (reopen) {
      const old = byId(reopen.dataset.reopen);
      call('POST', `/api/tasks/${encodeURIComponent(old.id)}/reopen`, {note: T.reopenNote(old.id, fmt(old.closed))})
        .then(n => { if (n) { keep(n); staticText(); renderAll(); jumpTo(n.id); } });
      return;
    }
    const box = t.closest('[data-detail]');
    if (!box) return;
    const id = box.dataset.detail;
    const a = t.closest('[data-ask]');
    if (a) {
      const ask = state.ask; state.ask = null;
      if (a.dataset.ask === 'yes' && ask) return patch(ask.id, ask.fields, true);
      return renderAll();  // back to the saved values
    }
    if (t.closest('[data-move]')) return change(id, {parent: box.querySelector('[data-f="parent"]').value.trim()});
    const s = t.closest('[data-status]');
    if (s) return patch(id, {status: s.dataset.status}, true);
    const p = t.closest('[data-prio]');
    if (p) {
      const g = +p.dataset.prio;
      if (g === group(byId(id).prio)) return;  // P4+ keeps a P7 as it is
      return patch(id, {prio: g}, true);
    }
    if (t.closest('[data-sub]')) return addSubtask(id);
    const l = t.closest('[data-log]');
    if (l) {
      if (l.dataset.log === 'solution') {
        if (!(state.drafts[id] || '').trim()) return addLog(id, 'solution');
        state.confirmId = id; renderAll();
        const yes = document.querySelector('[data-close="yes"]'); if (yes) yes.focus();
        return;
      }
      return addLog(id, 'comment');
    }
    const c = t.closest('[data-close]');
    if (c) {
      if (c.dataset.close === 'yes') return addLog(id, 'solution', true);
      if (c.dataset.close === 'no') return addLog(id, 'comment');
      state.confirmId = null; renderAll();
    }
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && (state.confirmId || state.ask || state.openId)) {
      if (state.confirmId || state.ask) { state.confirmId = null; state.ask = null; return renderAll(); }
      const id = state.openId;
      state.openId = null; renderAll();
      const b = document.querySelector(`[data-open="${CSS.escape(id)}"]`); if (b) b.focus();
    }
  });

  // ---------- bulk bar ----------
  async function bulk(fields) {
    const ids = [...state.selected];
    if (!ids.length) return;
    try {
      keep(await api('PATCH', '/api/tasks', {ids, fields}));
      $('bulkMsg').textContent = T.bulkDone(ids.length);
      if (fields.status === 'done') state.selected.clear();
    } catch (e) {
      $('bulkMsg').textContent = failMsg(e);
    }
    staticText(); renderAll();
  }
  $('bulkVisible').addEventListener('click', () => {
    document.querySelectorAll('#secs [data-open]').forEach(b => state.selected.add(b.dataset.open));
    renderAll();
  });
  $('bulkPrio').addEventListener('click', e => { const b = e.target.closest('[data-bulk-prio]'); if (b) bulk({prio: +b.dataset.bulkPrio}); });
  $('bulkStatus').addEventListener('change', e => { if (e.target.value) bulk({status: e.target.value}); e.target.value = ''; });
  $('bulkArea').addEventListener('change', e => {
    const v = e.target.value;
    if (v === '__new__') return askNewArea(e.target, key => { e.target.value = ''; if (key) bulk({area: key}); });
    if (v) bulk({area: v === '__none__' ? '' : v});
    e.target.value = '';
  });
  $('bulkParentGo').addEventListener('click', () => {
    const v = $('bulkParent').value.trim();
    if (!v) return $('bulkParent').focus();
    state.selected.delete(v);
    bulk({parent: v}); $('bulkParent').value = '';
  });
  $('bulkUngroup').addEventListener('click', () => bulk({parent: ''}));
  $('bulkClear').addEventListener('click', () => { state.selected.clear(); $('bulkMsg').textContent = ''; renderAll(); });

  function jumpTo(id, keepFilters = false) {
    const target = byId(id);
    if (target && target.status === 'done') $('doneBox').open = true;
    let el = document.getElementById('r-' + id);
    if (!el && !keepFilters) {
      state.hiddenPrios.clear(); state.area = null; state.q = '';
      $('q').value = '';
      staticText(); renderAll(); el = document.getElementById('r-' + id);
    }
    if (!el) return;
    const smooth = !matchMedia('(prefers-reduced-motion: reduce)').matches;
    el.scrollIntoView({behavior: smooth ? 'smooth' : 'auto', block: 'center'});
    el.classList.remove('flash'); void el.offsetWidth; el.classList.add('flash');
  }
  $('dl').addEventListener('click', e => { const b = e.target.closest('[data-go]'); if (b) jumpTo(b.dataset.go); });

  // ---------- menu: restore points ----------
  const pointDate = p => { const [d, t] = p.created.split('T'); return `${fmt(d)} ${t}`; };
  const pointNote = p => {
    const m = /^before restoring (.+)$/.exec(p.note || '');
    return m ? T.autoPoint(m[1].replace(/^(\d{4})-(\d{2})-(\d{2})_(\d{2})-(\d{2})-(\d{2}).*$/, (_, y, mo, d, h, mi, se) => `${fmt(`${y}-${mo}-${d}`)} ${h}:${mi}:${se}`)) : (p.note || '');
  };
  let points = [];
  let restoreAsk = null;
  function setMenu(open) {
    $('menu').hidden = !open;
    $('menuBtn').setAttribute('aria-expanded', open);
    if (!open) { $('menuBody').innerHTML = ''; restoreAsk = null; }
  }
  function renderPoints() {
    if (!points.length) { $('menuBody').innerHTML = `<p class="mut">${esc(T.noPoints)}</p>`; return; }
    $('menuBody').innerHTML = points.map(p => restoreAsk === p.name
      ? `<div class="confirm warn"><b>${esc(T.restoreAsk(pointDate(p)))}</b><button class="btn sm" data-restore-yes="${esc(p.name)}">${esc(T.restoreYes)}</button><button class="mini" data-restore-no>${esc(T.cancel)}</button></div>`
      : `<div class="point"><span>${esc(pointDate(p))} · ${esc(T.tasks(p.tasks))}${p.note ? `<small>${esc(pointNote(p))}</small>` : ''}</span><button class="mini" data-restore="${esc(p.name)}">${esc(T.mRestore)}</button></div>`).join('');
  }
  $('menuBtn').addEventListener('click', e => { e.stopPropagation(); setMenu($('menu').hidden); });
  $('menu').addEventListener('click', async e => {
    e.stopPropagation();
    const item = e.target.closest('[data-menu]');
    if (item && item.dataset.menu === 'create') {
      const p = await call('POST', '/api/restore-points', {});
      if (p) $('menuBody').innerHTML = `<p>${esc(T.pointMade(pointDate(p)))}</p>`;
      return;
    }
    if (item && item.dataset.menu === 'restore') {
      restoreAsk = null;
      const list = await call('GET', '/api/restore-points');
      if (list) { points = list; renderPoints(); }
      return;
    }
    const ask = e.target.closest('[data-restore]');
    if (ask) { restoreAsk = ask.dataset.restore; return renderPoints(); }
    if (e.target.closest('[data-restore-no]')) { restoreAsk = null; return renderPoints(); }
    const yes = e.target.closest('[data-restore-yes]');
    if (yes) {
      const p = points.find(x => x.name === yes.dataset.restoreYes);
      const done = await call('POST', `/api/restore-points/${encodeURIComponent(p.name)}/restore`, {});
      if (!done) return;
      for (const k of Object.keys(undoUntil)) delete undoUntil[k];
      state.openId = null; state.selected.clear();
      await load();
      $('menuBody').innerHTML = `<p>${esc(T.restoredMsg(pointDate(p)))}</p>`;
    }
  });
  document.addEventListener('click', () => { if (!$('menu').hidden) setMenu(false); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && !$('menu').hidden) { setMenu(false); $('menuBtn').focus(); } });

  // Re-read when the window gets focus again: picks up edits made in the file or by a git pull.
  addEventListener('focus', () => {
    const typing = document.activeElement && /^(TEXTAREA|INPUT|SELECT)$/.test(document.activeElement.tagName);
    if (!typing && !document.querySelector('.newarea')) load();
  });
  load();
})();
