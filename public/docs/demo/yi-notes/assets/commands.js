import { button } from './render.js';

const commands = Object.freeze([
  ['new', '新建笔记', 'plus'], ['save', '保存笔记', 'save'],
  ['preview', '切换阅读模式', 'notes'], ['edit', '切换编辑模式', 'edit'],
  ['import', '导入 Markdown', 'download'], ['export', '导出当前笔记', 'download'],
  ['backup', '备份全部笔记', 'archive'], ['refresh', '重新载入工作台', 'restore'],
  ['theme', '切换明暗主题', 'sun'],
]);

export function openCommands() {
  const dialog = document.querySelector('#workspace-command');
  document.querySelector('#workspace-command-query').value = '';
  renderCommands('');
  dialog.showModal();
  document.querySelector('#workspace-command-query').focus();
}

export function renderCommands(query) {
  const found = commands.filter(([, title]) => title.includes(query.trim()));
  document.querySelector('#workspace-command-results').innerHTML = found
    .map(([action, title, symbol]) => button(action, title, symbol)).join('') || '<p>没有匹配的命令。</p>';
}

export function confirmAction(message) {
  const dialog = document.querySelector('#workspace-confirm');
  document.querySelector('#workspace-confirm-message').textContent = message;
  dialog.returnValue = 'cancel';
  dialog.showModal();
  dialog.querySelector('[data-confirm="cancel"]').focus();
  return new Promise(resolve => dialog.addEventListener('close', () => resolve(dialog.returnValue === 'accept'), { once: true }));
}
