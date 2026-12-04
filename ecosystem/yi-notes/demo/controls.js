import { confirmAction } from './commands.js';
import { resetDemo } from './demo-storage.js';

const reset = document.querySelector('[data-demo-reset]');
reset.addEventListener('click', async () => {
  const accepted = await confirmAction('恢复演示将清空此浏览器保存的全部演示笔记，并重新添加三篇入门指南。重要内容请先导出。确定继续吗？');
  if (!accepted) return;
  reset.disabled = true;
  const error = document.querySelector('#yi-notes-demo-error');
  error.hidden = true;
  try {
    await resetDemo();
    document.dispatchEvent(new Event('yi-notes-demo-reset'));
  } catch (failure) {
    error.textContent = `恢复失败：${failure.message}`;
    error.hidden = false;
  } finally {
    reset.disabled = false;
  }
});
