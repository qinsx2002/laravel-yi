import { escape, markdown } from './markdown.js';

const paths = Object.freeze({
  notes: '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 8h6M9 12h6M9 16h4"/>',
  pin: '<path d="m9 3 6 0-1 6 4 4H6l4-4zM12 13v8"/>',
  archive: '<path d="M4 8h16v13H4zM3 3h18v5H3zM9 12h6"/>',
  trash: '<path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7M14 10v7"/>',
  folder: '<path d="M3 7V4h7l2 3h9v13H3z"/>',
  plus: '<path d="M12 4v16M4 12h16"/>',
  search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>',
  arrow: '<path d="m8 4 8 8-8 8"/>',
  back: '<path d="m15 4-8 8 8 8"/>',
  edit: '<path d="m4 16 12-12 4 4L8 20H4zM13 7l4 4"/>',
  save: '<path d="M5 3h12l4 4v14H3V3zM7 3v6h10V3M7 21v-8h10v8"/>',
  download: '<path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 1v3M12 20v3M1 12h3M20 12h3M4 4l2 2M18 18l2 2M4 20l2-2M18 6l2-2"/>',
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  close: '<path d="m5 5 14 14M5 19 19 5"/>',
  restore: '<path d="M4 10a8 8 0 1 1 1 8M4 4v6h6M12 7v5l3 2"/>',
});
export const icon = name => `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name]}</svg>`;
export const button = (action, label, symbol, extra = '') => `<button class="workspace-button ${extra}" data-action="${action}" aria-label="${label}" title="${label}">${symbol ? icon(symbol) : ''}<span>${label}</span></button>`;
const formatDate = value => new Intl.DateTimeFormat('zh-CN', { month: 'short', day: 'numeric' }).format(new Date(value));
const views = [['all', '全部笔记', 'notes'], ['pinned', '置顶笔记', 'pin'], ['archived', '归档', 'archive'], ['trashed', '回收站', 'trash']];
export const activeNotes = state => state.notes.filter(note => note.status === 'active');

export function filteredNotes(state) {
  const query = state.query.trim().toLocaleLowerCase();
  return state.notes.filter(note => {
    const matchesView = state.view === 'all' || state.view === 'pinned'
      ? note.status === 'active' && (state.view !== 'pinned' || note.pinned === 1)
      : note.status === state.view;
    const matchesNotebook = state.notebook === null || note.notebook === state.notebook;
    return matchesView && matchesNotebook && `${note.title}\n${note.body}\n${note.notebook}`.toLocaleLowerCase().includes(query);
  }).toSorted((a, b) => b.pinned - a.pinned || b.updated_at.localeCompare(a.updated_at) || b.id - a.id);
}

function navigation(state) {
  const current = activeNotes(state);
  const counts = { all: current.length, pinned: current.filter(note => note.pinned).length,
    archived: state.notes.filter(note => note.status === 'archived').length,
    trashed: state.notes.filter(note => note.status === 'trashed').length };
  return views.map(([view, label, symbol]) => `<button class="workspace-nav-item ${state.view === view && state.notebook === null ? 'is-current' : ''}" data-view="${view}" ${state.view === view && state.notebook === null ? 'aria-current="page"' : ''}>${icon(symbol)}<span>${label}</span><span class="workspace-count">${counts[view]}</span></button>`).join('');
}

function notebooks(state) {
  const grouped = Map.groupBy(activeNotes(state), note => note.notebook);
  return [...grouped.entries()].toSorted(([a], [b]) => a.localeCompare(b, 'zh-CN')).map(([name, notes]) =>
    `<button class="workspace-nav-item ${state.notebook === name ? 'is-current' : ''}" data-notebook="${escape(name)}">${icon('folder')}<span>${escape(name || '未分组')}</span><span class="workspace-count">${notes.length}</span></button>`).join('') || '<p class="workspace-sidebar-hint">在编辑器中为笔记添加分组。</p>';
}

function distribution(state) {
  const current = activeNotes(state);
  const grouped = [...Map.groupBy(current, note => note.notebook).entries()].toSorted((a, b) => b[1].length - a[1].length);
  const rows = grouped.slice(0, 3).map(([name, notes], index) => `<text x="0" y="${20 + index * 40}" fill="currentColor" font-size="12">${escape(name || '未分组')}</text><rect x="0" y="${27 + index * 40}" width="168" height="3" rx="1.5" fill="currentColor" opacity=".1"/><rect x="0" y="${27 + index * 40}" width="${168 * notes.length / current.length}" height="3" rx="1.5" fill="currentColor" opacity=".6"/><text x="168" y="${20 + index * 40}" text-anchor="end" fill="currentColor" font-size="12">${notes.length}</text>`).join('');
  return `<div class="workspace-distribution"><h3>笔记分布 <span>${current.length} 篇</span></h3>${rows ? `<svg viewBox="0 0 168 ${grouped.slice(0, 3).length * 40}" role="img" aria-label="各分组笔记数量">${rows}</svg>` : '<p class="workspace-sidebar-hint">让记录慢慢积累。</p>'}</div>`;
}

function sidebar(state) {
  return `<aside class="workspace-sidebar" aria-label="工作台导航"><div class="workspace-brand"><img src="./assets/brand.svg" width="34" height="34" alt=""><span>易笺<small>Yi Notes</small></span>${button('menu', '关闭导航', 'close', 'workspace-mobile-only workspace-icon-button')}</div>
  <div class="workspace-space"><span class="workspace-space-avatar">个</span><div>个人空间<small>浏览器演示空间</small></div><span class="workspace-space-dot" aria-label="仅此浏览器保存"></span></div>
  <button class="workspace-command-trigger" data-action="commands">${icon('search')}<span>查找命令</span><kbd>⌘ K</kbd></button>
  <nav class="workspace-navigation">${navigation(state)}</nav>
  <div class="workspace-sidebar-heading">笔记分组</div><div class="workspace-notebooks">${notebooks(state)}</div>
  <div class="workspace-sidebar-bottom">${distribution(state)}<div class="workspace-sidebar-footer"><a href="https://qinsx2002.github.io/laravel-yi/yi-notes.html" target="_blank" rel="noreferrer">原生版使用手册 ${icon('arrow')}</a><span>v0.1.0 · MIT</span></div></div></aside>`;
}

function noteCard(note, state) {
  const excerpt = note.body.replace(/[#*`>\[\]|_]/g, '').replace(/\s+/g, ' ').trim();
  return `<button class="workspace-note-card ${state.selected === note.id ? 'is-selected' : ''}" data-note="${note.id}" aria-pressed="${state.selected === note.id}"><div class="workspace-note-card-heading"><h3>${escape(note.title)}</h3>${note.pinned ? icon('pin') : ''}</div><p>${escape(excerpt || '还没有正文')}</p><div class="workspace-note-card-meta"><time datetime="${note.updated_at}">${formatDate(note.updated_at)}</time><span>${escape(note.notebook || '未分组')}</span></div></button>`;
}

export function renderList(state) {
  const notes = filteredNotes(state);
  const heading = state.notebook ?? views.find(([view]) => view === state.view)[1];
  return `<div class="workspace-library-heading"><div><p>你的知识，妥善安放</p><h2>${escape(heading || '未分组')} <span>${notes.length}</span></h2></div>${button('new', '新建笔记', 'plus', 'workspace-primary workspace-icon-button')}</div>
  <label class="workspace-search">${icon('search')}<input id="workspace-search" type="search" value="${escape(state.query)}" placeholder="搜索标题、正文…" aria-label="搜索笔记"></label>
  <div class="workspace-list-toolbar"><span>${state.query ? '搜索结果' : '最近更新'}</span><span>${state.query ? '' : '置顶优先'}</span></div>
  <div class="workspace-notes-list" aria-label="笔记列表">${notes.map(note => noteCard(note, state)).join('') || `<div class="workspace-list-empty">${icon(state.query ? 'search' : 'notes')}<h3>${state.query ? '没有匹配的笔记' : '这里还没有笔记'}</h3><p>${state.query ? '试试其他关键词。' : '记录从一条笔记开始。'}</p></div>`}</div>
  <div class="workspace-library-footer">${button('import', '导入 Markdown', 'download')}${button('backup', '备份笔记', 'archive')}</div>`;
}

function toolbar(state) {
  const note = state.draft;
  const tools = note ? `${button('pin', note.pinned ? '取消置顶' : '置顶笔记', 'pin', 'workspace-icon-button')}${button('export', '导出笔记', 'download', 'workspace-icon-button')}${button(note.status === 'active' ? 'archive' : 'restore', note.status === 'active' ? '归档笔记' : '还原笔记', note.status === 'active' ? 'archive' : 'restore', 'workspace-icon-button')}${button(note.status === 'trashed' ? 'destroy' : 'trash', note.status === 'trashed' ? '永久删除' : '移入回收站', 'trash', 'workspace-icon-button')}` : '';
  return `<div class="workspace-document-bar"><div class="workspace-breadcrumb">${button('back', '返回列表', 'back', 'workspace-mobile-editor workspace-icon-button')}${icon('folder')}<span>${escape(note?.notebook || '个人空间')}</span>${icon('arrow')}<span>笔记</span></div><div class="workspace-document-actions">${tools}${button('theme', '切换主题', 'sun', 'workspace-icon-button')}${button('commands', '查找命令', 'menu', 'workspace-icon-button')}</div></div>`;
}

function emptyEditor(state) {
  return `<div class="workspace-welcome"><div class="workspace-welcome-mark">${icon('notes')}</div><p class="workspace-eyebrow">一间属于自己的知识工作室</p><h1>${state.error ? '浏览器存储不可用' : '从第一条笔记开始'}</h1><p>${state.error ? escape(state.error) : '把阅读、代码和日常想法留在这里。<br>用 Markdown 书写，在自己的电脑上保存。'}</p><div class="workspace-welcome-actions">${state.error ? button('refresh', '重新连接', 'restore', 'workspace-primary') : `${button('new', '新建笔记', 'plus', 'workspace-primary')}${button('starter', '添加入门手册', 'notes')}`}</div><div class="workspace-welcome-foot">Markdown 写作 <span>·</span> 浏览器 IndexedDB <span>·</span> 开源 MIT</div></div>`;
}

function documentEditor(state) {
  const note = state.draft;
  const editing = state.mode === 'edit' && note.status === 'active';
  const status = note.status === 'active' ? '' : `<div class="workspace-document-status">这条笔记已${note.status === 'archived' ? '归档' : '移入回收站'}。还原后可继续编辑。</div>`;
  return `<div class="workspace-editor-controls"><div class="workspace-editor-tabs" role="group" aria-label="正文模式"><button data-mode="preview" aria-pressed="${!editing}">阅读</button><button data-mode="edit" aria-pressed="${editing}" ${note.status !== 'active' ? 'disabled' : ''}>${icon('edit')}编辑</button></div><span id="workspace-save-status" class="workspace-save-status">${state.dirty ? '有未保存的修改' : `已保存 · 版本 ${note.revision}`}</span>${button('save', state.busy ? '正在保存' : '保存笔记', 'save', 'workspace-primary')}</div>
  ${state.error ? `<div class="workspace-error" role="alert">${escape(state.error)} ${button('refresh', '重新载入', 'restore')}</div>` : ''}${status}
  <article id="workspace-content" class="workspace-document ${editing ? 'is-editing' : ''}" tabindex="-1">
  ${editing ? `<label class="workspace-field-label" for="workspace-title">笔记标题</label><input id="workspace-title" class="workspace-title-input" value="${escape(note.title)}" aria-label="笔记标题"><div class="workspace-notebook-field"><label for="workspace-notebook">分组</label><input id="workspace-notebook" value="${escape(note.notebook)}" placeholder="未分组" list="workspace-notebook-options"><datalist id="workspace-notebook-options">${[...new Set(state.notes.map(item => item.notebook).filter(Boolean))].map(name => `<option value="${escape(name)}">`).join('')}</datalist></div><label class="workspace-field-label" for="workspace-body">Markdown 正文</label><textarea id="workspace-body" class="workspace-body-input" spellcheck="false" placeholder="写下此刻的想法…">${escape(note.body)}</textarea>` : `<div class="workspace-document-eyebrow">${icon('notes')}<span>${escape(note.notebook || '未分组')}</span>${note.pinned ? `<span class="workspace-pinned">${icon('pin')} 已置顶</span>` : ''}</div><h1>${escape(note.title)}</h1><div class="workspace-document-info"><time datetime="${note.updated_at}">${formatDate(note.updated_at)}更新</time><span>·</span><span>${[...note.body].length} 字符</span></div><div class="workspace-markdown">${markdown(note.body) || '<p>点击编辑，写下正文。</p>'}</div>`}
  </article><footer class="workspace-document-footer"><span id="workspace-word-count">${[...note.body].length} 字符</span><span>${editing ? 'Ctrl / ⌘ + S 保存' : 'Markdown · UTF-8'}<span class="workspace-footer-dot">·</span>仅此浏览器保存</span></footer>`;
}

export function renderWorkspace(state) {
  document.documentElement.dataset.theme = state.theme;
  return `${sidebar(state)}<section class="workspace-library" aria-label="笔记库"><header class="workspace-mobile-bar">${button('menu', '打开导航', 'menu', 'workspace-icon-button')}<span>易笺 · 个人空间</span>${button('theme', '切换主题', 'sun', 'workspace-icon-button')}</header><div id="workspace-library-content" class="workspace-library-content">${renderList(state)}</div></section><main class="workspace-editor" aria-label="笔记工作区">${toolbar(state)}${state.draft ? documentEditor(state) : emptyEditor(state)}</main>`;
}
