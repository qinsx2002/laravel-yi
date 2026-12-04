import { documents } from './api.js';
import { renderList } from './render.js';
import { openCommands, renderCommands, confirmAction } from './commands.js';
import { Workspace } from './workspace.js';

const root = document.querySelector('#workspace-root');
const workspace = new Workspace({ root, api: documents, confirm: confirmAction });
const actions = Object.freeze({
  new: () => workspace.create(), starter: () => workspace.starter(),
  refresh: () => workspace.refresh(), destroy: () => workspace.destroy(),
  backup: () => workspace.backup(), theme: () => workspace.theme(),
  save: () => workspace.execute(() => workspace.save()),
  export: () => workspace.exportNote(), commands: openCommands,
  import: () => document.querySelector('#workspace-import').click(),
  pin: () => workspace.updateDocument({ pinned: workspace.state.draft?.pinned ? 0 : 1 }),
  archive: () => workspace.updateDocument({ status: 'archived' }),
  trash: () => workspace.updateDocument({ status: 'trashed' }),
  restore: () => workspace.updateDocument({ status: 'active' }),
  menu: () => { root.dataset.navigation = root.dataset.navigation === 'open' ? 'closed' : 'open'; },
  back: () => { root.dataset.panel = 'library'; },
  edit: () => { workspace.change({ mode: 'edit' }); workspace.paint(); },
  preview: () => { workspace.change({ mode: 'preview' }); workspace.paint(); },
});

async function onClick(event) {
  const target = event.target.closest('button');
  if (!target || target.disabled || workspace.state.busy) return;
  if (target.dataset.confirm) return document.querySelector('#workspace-confirm').close(target.dataset.confirm);
  if (target.dataset.note && await workspace.mayLeave()) {
    workspace.select(Number(target.dataset.note)); root.dataset.panel = 'editor';
  }
  if (target.dataset.view) await workspace.changeView(target.dataset.view);
  if (target.hasAttribute('data-notebook')) await workspace.changeView('all', target.dataset.notebook);
  if (target.dataset.mode) { workspace.change({ mode: target.dataset.mode }); workspace.paint(); }
  if (target.dataset.action) {
    document.querySelector('#workspace-command').close();
    await actions[target.dataset.action]();
  }
}

function search(value) {
  workspace.change({ query: value });
  const markup = document.createElement('div'); markup.innerHTML = renderList(workspace.state);
  root.querySelector('.workspace-notes-list').replaceWith(markup.querySelector('.workspace-notes-list'));
  root.querySelector('.workspace-library-heading h2').innerHTML = markup.querySelector('h2').innerHTML;
}

function onInput(event) {
  const id = event.target.id;
  if (id === 'workspace-command-query') return renderCommands(event.target.value);
  if (id === 'workspace-search') return search(event.target.value);
  const key = { 'workspace-title': 'title', 'workspace-body': 'body', 'workspace-notebook': 'notebook' }[id];
  if (!key || !workspace.state.draft) return;
  workspace.change({ draft: { ...workspace.state.draft, [key]: event.target.value }, dirty: true });
  root.querySelector('#workspace-save-status').textContent = '有未保存的修改';
  root.querySelector('#workspace-word-count').textContent = `${[...workspace.state.draft.body].length} 字符`;
}

function onKey(event) {
  if (event.key === 'Escape') root.dataset.navigation = 'closed';
  if ((event.ctrlKey || event.metaKey) && ['s', 'k'].includes(event.key.toLowerCase())) {
    event.preventDefault();
    if (event.key.toLowerCase() === 's') void workspace.execute(() => workspace.save());
    else openCommands();
  }
  if (event.key === 'Enter' && event.target.id === 'workspace-command-query') {
    document.querySelector('#workspace-command-results button')?.click();
  }
}

document.addEventListener('click', event => { void onClick(event); });
document.addEventListener('input', onInput);
document.addEventListener('keydown', onKey);
document.querySelector('#workspace-import').addEventListener('change', event => {
  void workspace.importFile(event.target.files[0]); event.target.value = '';
});
window.addEventListener('beforeunload', event => {
  if (workspace.state.dirty) { event.preventDefault(); event.returnValue = ''; }
});
workspace.paint();
void workspace.refresh();

root.dataset.panel = 'editor';
document.addEventListener('yi-notes-demo-reset', () => {
  workspace.change({ dirty: false, selected: null, draft: null, view: 'all', notebook: null, query: '', mode: 'preview' });
  localStorage.removeItem('yi-notes-demo-selected');
  root.dataset.panel = 'editor';
  void workspace.refresh();
});
