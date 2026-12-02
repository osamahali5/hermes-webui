/*
 * Projects + Playbooks panels.
 *
 * Projects: a catalog list (backed by the existing /api/projects CRUD) with a
 * detail view that adds the delivery layer — milestones and a Kanban-style
 * issues board (backed by /api/projects/board and the milestone/issue routes,
 * stored in webui.db via api/projects.py).
 *
 * Playbooks: a gallery of markdown starter guides (/api/playbooks) with a
 * detail reader and a Launch action that scaffolds templates into a NEW
 * workspace and mints a linked project (/api/playbooks/instantiate).
 *
 * Pure vanilla JS — no framework, no bundler (see AGENTS.md). Uses the shared
 * `api()`, `esc()`, `showToast()`, and `renderMd()` helpers already on the page.
 */
(function () {
  'use strict';

  // ── State ─────────────────────────────────────────────────────────────────
  let _projects = [];
  let _projectsLoaded = false;
  let _activeProjectId = null;
  let _board = null; // { milestones, issues, summary }
  let _playbooks = [];
  let _playbooksLoaded = false;

  const ISSUE_COLUMNS = [
    { key: 'open', label: 'Open' },
    { key: 'in_progress', label: 'In progress' },
    { key: 'done', label: 'Done' },
  ];

  function _qs(sel, root) { return (root || document).querySelector(sel); }
  function _esc(s) { return typeof esc === 'function' ? esc(s) : String(s == null ? '' : s); }

  function _toast(msg) {
    if (typeof showToast === 'function') { try { showToast(msg); return; } catch (e) {} }
    console.log('[projects]', msg);
  }

  async function _apiGet(path) {
    // api() already parses JSON and returns the decoded body.
    return await api(path);
  }
  async function _apiPost(path, body) {
    const data = await api(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body || {}),
    });
    if (data && data.error) throw new Error(typeof data.error === 'string' ? data.error : JSON.stringify(data.error));
    return data;
  }

  // ── Projects: list ─────────────────────────────────────────────────────────
  async function loadProjects(force) {
    if (_projectsLoaded && !force) return;
    const listEl = _qs('#projectsList');
    if (listEl) listEl.innerHTML = '<div class="pp-empty">Loading…</div>';
    try {
      const data = await _apiGet('/api/projects');
      _projects = (data && data.projects) || [];
      _projectsLoaded = true;
    } catch (e) {
      _projects = [];
      if (listEl) listEl.innerHTML = '<div class="pp-empty">Failed to load projects.</div>';
      return;
    }
    _renderProjects();
  }

  function _renderProjects() {
    const listEl = _qs('#projectsList');
    if (!listEl) return;
    const q = (_qs('#projectsSearch') && _qs('#projectsSearch').value || '').toLowerCase();
    const rows = _projects.filter(p => !q || (p.name || '').toLowerCase().includes(q));
    if (!rows.length) {
      listEl.innerHTML = '<div class="pp-empty">No projects yet. Create one with <b>+</b>.</div>';
      return;
    }
    listEl.innerHTML = rows.map(p => {
      const color = p.color || '#6366f1';
      const badge = p.playbook ? '<span class="pp-chip">' + _esc(p.playbook) + '</span>' : '';
      const ws = p.workspace ? '<div class="pp-card-sub">' + _esc(p.workspace) + '</div>' : '';
      return '<div class="pp-card" data-project-id="' + _esc(p.project_id) + '" onclick="openProjectBoard(\'' + _esc(p.project_id) + '\')">'
        + '<span class="pp-dot" style="background:' + _esc(color) + '"></span>'
        + '<div class="pp-card-body"><div class="pp-card-title">' + _esc(p.name || 'Untitled') + '</div>'
        + ws + '</div>' + badge + '</div>';
    }).join('');
  }

  function filterProjects() { _renderProjects(); }

  function _projectById(id) { return _projects.find(p => p.project_id === id); }

  async function openProjectBoard(projectId) {
    _activeProjectId = projectId;
    const detail = _qs('#projectDetail');
    const listEl = _qs('#projectsList');
    const search = _qs('.projects-search');
    if (listEl) listEl.hidden = true;
    if (search) search.hidden = true;
    if (detail) { detail.hidden = false; detail.innerHTML = '<div class="pp-empty">Loading…</div>'; }
    try {
      const data = await _apiGet('/api/projects/board?project_id=' + encodeURIComponent(projectId));
      _board = data;
    } catch (e) {
      if (detail) detail.innerHTML = '<div class="pp-empty">Failed to load board.</div>';
      return;
    }
    _renderBoard();
  }

  function closeProjectBoard() {
    _activeProjectId = null;
    _board = null;
    const detail = _qs('#projectDetail');
    const listEl = _qs('#projectsList');
    const search = _qs('.projects-search');
    if (detail) { detail.hidden = true; detail.innerHTML = ''; }
    if (listEl) listEl.hidden = false;
    if (search) search.hidden = false;
  }

  function _renderBoard() {
    const detail = _qs('#projectDetail');
    if (!detail || !_board) return;
    const proj = _projectById(_activeProjectId) || { name: 'Project' };
    const s = _board.summary || {};
    const pct = Math.round((s.progress || 0) * 100);
    const milestones = _board.milestones || [];
    const issues = _board.issues || [];

    let html = '<div class="pd-head">'
      + '<button class="pp-back" onclick="closeProjectBoard()" aria-label="Back">←</button>'
      + '<h2 class="pd-title">' + _esc(proj.name || 'Project') + '</h2>'
      + '<span class="pd-progress">' + pct + '% done</span>'
      + '</div>';

    // Milestones
    html += '<section class="pd-section"><div class="pd-section-head"><h3>Milestones</h3>'
      + '<button class="btn secondary pd-add" onclick="promptAddMilestone()">+ Milestone</button></div>';
    if (!milestones.length) {
      html += '<div class="pp-empty">No milestones yet.</div>';
    } else {
      const doneMs = new Set(issues.filter(i => i.milestone_id && i.status === 'done').map(i => i.milestone_id));
      html += '<ul class="pd-milestones">' + milestones.map(m => {
        const cnt = issues.filter(i => i.milestone_id === m.id).length;
        const d = issues.filter(i => i.milestone_id === m.id && i.status === 'done').length;
        return '<li class="pd-ms' + (m.status === 'closed' ? ' closed' : '') + '">'
          + '<span class="pd-ms-title">' + _esc(m.title) + '</span>'
          + (m.due_date ? '<span class="pd-ms-due">' + _esc(m.due_date) + '</span>' : '')
          + '<span class="pd-ms-count">' + d + '/' + cnt + '</span>'
          + '<button class="pd-ms-del" title="Delete" onclick="deleteMilestone(\'' + _esc(m.id) + '\')">×</button>'
          + '</li>';
      }).join('') + '</ul>';
    }
    html += '</section>';

    // Issues board
    html += '<section class="pd-section"><div class="pd-section-head"><h3>Issues</h3>'
      + '<button class="btn secondary pd-add" onclick="promptAddIssue()">+ Issue</button></div>'
      + '<div class="pd-board">';
    ISSUE_COLUMNS.forEach(col => {
      const colIssues = issues.filter(i => i.status === col.key);
      html += '<div class="pd-col" data-status="' + col.key + '" ondragover="event.preventDefault()" ondrop="dropIssue(event,\'' + col.key + '\')">'
        + '<div class="pd-col-head">' + col.label + ' <span class="pd-col-count">' + colIssues.length + '</span></div>'
        + colIssues.map(iss => _renderIssueCard(iss)).join('')
        + '</div>';
    });
    html += '</div></section>';

    detail.innerHTML = html;
  }

  function _renderIssueCard(iss) {
    const labels = (iss.labels || []).map(l => '<span class="pp-chip">' + _esc(l) + '</span>').join('');
    const prio = iss.priority && iss.priority !== 'medium' ? '<span class="pd-prio pd-prio-' + _esc(iss.priority) + '">' + _esc(iss.priority) + '</span>' : '';
    return '<div class="pd-issue" draggable="true" data-issue-id="' + _esc(iss.id) + '" ondragstart="dragIssue(event,\'' + _esc(iss.id) + '\')">'
      + '<div class="pd-issue-title">' + _esc(iss.title) + '</div>'
      + '<div class="pd-issue-meta">' + prio + labels + '</div>'
      + '<div class="pd-issue-actions">'
      + '<button class="pd-issue-del" title="Delete" onclick="deleteIssue(\'' + _esc(iss.id) + '\')">×</button>'
      + '</div></div>';
  }

  // ── Issue drag & drop ──────────────────────────────────────────────────────
  let _dragIssueId = null;
  function dragIssue(ev, id) { _dragIssueId = id; if (ev.dataTransfer) ev.dataTransfer.setData('text/plain', id); }
  async function dropIssue(ev, status) {
    ev.preventDefault();
    const id = _dragIssueId || (ev.dataTransfer && ev.dataTransfer.getData('text/plain'));
    if (!id) return;
    const iss = (_board.issues || []).find(i => i.id === id);
    if (iss && iss.status === status) { _dragIssueId = null; return; }
    try {
      await _apiPost('/api/projects/issue/update', { project_id: _activeProjectId, issue_id: id, status: status });
      _dragIssueId = null;
      await openProjectBoard(_activeProjectId);
    } catch (e) { _toast('Update failed: ' + e.message); }
  }

  // ── Create / delete ────────────────────────────────────────────────────────
  async function openProjectCreate() {
    const name = window.prompt('New project name:');
    if (!name) return;
    try {
      const data = await _apiPost('/api/projects/create', { name: name });
      if (data && data.project) { _projects.push(data.project); _renderProjects(); _toast('Project created'); }
    } catch (e) { _toast('Create failed: ' + e.message); }
  }

  async function promptAddMilestone() {
    const title = window.prompt('Milestone title:');
    if (!title || !_activeProjectId) return;
    const due = window.prompt('Due date (YYYY-MM-DD, optional):') || null;
    try {
      await _apiPost('/api/projects/milestone/create', { project_id: _activeProjectId, title: title, due_date: due });
      await openProjectBoard(_activeProjectId);
    } catch (e) { _toast('Add failed: ' + e.message); }
  }

  async function promptAddIssue() {
    const title = window.prompt('Issue title:');
    if (!title || !_activeProjectId) return;
    try {
      await _apiPost('/api/projects/issue/create', { project_id: _activeProjectId, title: title });
      await openProjectBoard(_activeProjectId);
    } catch (e) { _toast('Add failed: ' + e.message); }
  }

  async function deleteMilestone(id) {
    if (!confirm('Delete this milestone? Its issues will be unassigned, not deleted.')) return;
    try {
      await _apiPost('/api/projects/milestone/delete', { project_id: _activeProjectId, milestone_id: id });
      await openProjectBoard(_activeProjectId);
    } catch (e) { _toast('Delete failed: ' + e.message); }
  }

  async function deleteIssue(id) {
    if (!confirm('Delete this issue?')) return;
    try {
      await _apiPost('/api/projects/issue/delete', { project_id: _activeProjectId, issue_id: id });
      await openProjectBoard(_activeProjectId);
    } catch (e) { _toast('Delete failed: ' + e.message); }
  }

  // ── Playbooks ──────────────────────────────────────────────────────────────
  async function loadPlaybooks(force) {
    if (_playbooksLoaded && !force) return;
    const grid = _qs('#playbooksGrid');
    if (grid) grid.innerHTML = '<div class="pp-empty">Loading…</div>';
    try {
      const data = await _apiGet('/api/playbooks');
      _playbooks = (data && data.playbooks) || [];
      _playbooksLoaded = true;
    } catch (e) {
      if (grid) grid.innerHTML = '<div class="pp-empty">Failed to load playbooks.</div>';
      return;
    }
    _renderPlaybooks();
  }

  function _renderPlaybooks() {
    const grid = _qs('#playbooksGrid');
    if (!grid) return;
    const q = (_qs('#playbooksSearch') && _qs('#playbooksSearch').value || '').toLowerCase();
    const rows = _playbooks.filter(p => !q || (p.title || '').toLowerCase().includes(q) || (p.slug || '').toLowerCase().includes(q));
    if (!rows.length) { grid.innerHTML = '<div class="pp-empty">No playbooks found.</div>'; return; }
    grid.innerHTML = rows.map(p =>
      '<div class="pb-card" onclick="openPlaybook(\'' + _esc(p.slug) + '\')">'
      + '<div class="pb-card-title">' + _esc(p.title) + '</div>'
      + '<div class="pb-card-desc">' + _esc(p.description || '') + '</div>'
      + '<div class="pb-card-meta"><span class="pp-chip">' + (p.template_count || 0) + ' templates</span></div>'
      + '</div>'
    ).join('');
  }

  function filterPlaybooks() { _renderPlaybooks(); }

  async function openPlaybook(slug) {
    const detail = _qs('#playbookDetail');
    const grid = _qs('#playbooksGrid');
    const search = _qs('.playbooks-search');
    if (grid) grid.hidden = true;
    if (search) search.hidden = true;
    if (detail) { detail.hidden = false; detail.innerHTML = '<div class="pp-empty">Loading…</div>'; }
    let pb;
    try {
      const data = await _apiGet('/api/playbooks/' + encodeURIComponent(slug));
      pb = data && data.playbook;
    } catch (e) { if (detail) detail.innerHTML = '<div class="pp-empty">Failed to load.</div>'; return; }
    if (!pb) { if (detail) detail.innerHTML = '<div class="pp-empty">Not found.</div>'; return; }

    // Strip a leading YAML frontmatter block before rendering — it is metadata
    // (title/tags), not prose, and the raw `---`/`title:` lines look unrendered.
    let md = pb.markdown || '';
    if (md.startsWith('---')) {
      const end = md.indexOf('\n---', 3);
      if (end !== -1) md = md.slice(md.indexOf('\n', end + 1) + 1);
    }
    const html = (typeof renderMd === 'function') ? renderMd(md) : _esc(md);
    detail.innerHTML = '<div class="pd-head">'
      + '<button class="pp-back" onclick="closePlaybook()" aria-label="Back">←</button>'
      + '<h2 class="pd-title">' + _esc(pb.title) + '</h2>'
      + '<button class="btn primary" onclick="launchPlaybook(\'' + _esc(pb.slug) + '\')">Launch</button>'
      + '</div>'
      + '<div class="pb-body">' + html + '</div>';
  }

  function closePlaybook() {
    const detail = _qs('#playbookDetail');
    const grid = _qs('#playbooksGrid');
    const search = _qs('.playbooks-search');
    if (detail) { detail.hidden = true; detail.innerHTML = ''; }
    if (grid) grid.hidden = false;
    if (search) search.hidden = false;
  }

  async function launchPlaybook(slug) {
    if (!confirm('Launch "' + slug + '" into a new workspace and create a linked project?')) return;
    try {
      const data = await _apiPost('/api/playbooks/instantiate', { slug: slug, create_project: true });
      const res = data && data.result;
      _toast('Launched into ' + (res && res.target ? res.target : 'workspace'));
      // Refresh the projects list so the new linked project appears.
      _projectsLoaded = false;
      await loadProjects(true);
    } catch (e) { _toast('Launch failed: ' + e.message); }
  }

  // ── Exports (panel switchPanel calls these by name) ────────────────────────
  window.loadProjects = loadProjects;
  window.filterProjects = filterProjects;
  window.openProjectBoard = openProjectBoard;
  window.closeProjectBoard = closeProjectBoard;
  window.openProjectCreate = openProjectCreate;
  window.promptAddMilestone = promptAddMilestone;
  window.promptAddIssue = promptAddIssue;
  window.deleteMilestone = deleteMilestone;
  window.deleteIssue = deleteIssue;
  window.dragIssue = dragIssue;
  window.dropIssue = dropIssue;
  window.loadPlaybooks = loadPlaybooks;
  window.filterPlaybooks = filterPlaybooks;
  window.openPlaybook = openPlaybook;
  window.closePlaybook = closePlaybook;
  window.launchPlaybook = launchPlaybook;
})();
