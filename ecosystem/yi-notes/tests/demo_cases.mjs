import { connectPage } from './cdp.mjs';

export async function conflictBetweenTabs(page, context) {
  const { session, url, record } = context;
  await page.click('[data-mode="edit"]');
  await page.fill('#workspace-body', '第一个标签页未保存的文字');
  const second = await connectPage(session, url);
  await second.click('[data-mode="edit"]');
  await second.fill('#workspace-body', '另一个标签页已经保存的更新');
  await second.click('[data-action="save"]');
  await page.send('Page.bringToFront');
  await page.click('[data-action="save"]');
  record('两个真实标签页的版本冲突保留本地草稿', await page.evaluate(`document.querySelector('.workspace-error').textContent.includes('其他窗口')&&document.querySelector('#workspace-body').value==='第一个标签页未保存的文字'`));
  await page.click('[data-action="refresh"]');
  await page.click('[data-confirm="accept"]');
  await page.wait(`document.querySelector('#workspace-body')?.value==='另一个标签页已经保存的更新'`);
  record('确认后载入浏览器数据库的最新版本', await page.evaluate(`document.querySelector('#workspace-body').value==='另一个标签页已经保存的更新'`));
  await session.send('Target.closeTarget', { targetId: second.targetId });
}

export async function storageFailure(page, record) {
  const { identifier } = await page.send('Page.addScriptToEvaluateOnNewDocument', {
    source: `Object.defineProperty(window,'indexedDB',{value:{open(){throw new Error('验收：浏览器禁止数据库')}}});`,
  });
  await page.evaluate(`document.documentElement.dataset.ready='0'`);
  await page.send('Page.reload');
  await page.wait(`document.querySelector('.workspace-welcome h1')?.textContent==='浏览器存储不可用'`);
  record('浏览器禁止存储时明确报错', await page.evaluate(`document.querySelector('.workspace-welcome').textContent.includes('浏览器禁止数据库')`));
  record('存储失败没有伪报成功或写入内存替代品', await page.evaluate(`!document.querySelector('[data-action="save"]')&&document.documentElement.dataset.ready!=='1'`));
  await page.send('Page.removeScriptToEvaluateOnNewDocument', { identifier });
  await page.send('Page.reload');
  await page.wait(`document.documentElement?.dataset.ready==='1'`);
}

export async function isolationAndReset(page, context) {
  const { session, url, record } = context;
  const { browserContextId } = await session.send('Target.createBrowserContext');
  try {
    const isolated = await connectPage(session, url, { browserContextId });
    record('独立浏览器上下文获得独立的三篇演示笔记', await isolated.evaluate(`document.querySelectorAll('[data-note]').length===3&&!document.querySelector('.workspace-notes-list').textContent.includes('浏览器回归笔记')`));
  } finally { await session.send('Target.disposeBrowserContext', { browserContextId }); }
  await page.evaluate(`localStorage.setItem('yi-notes-demo-unrelated','preserved')`);
  await page.click('[data-demo-reset]');
  record('恢复演示前确认清空范围', await page.evaluate(`document.querySelector('#workspace-confirm').open&&document.querySelector('#workspace-confirm-message').textContent.includes('此浏览器')`));
  await page.click('[data-confirm="cancel"]');
  record('取消恢复保留现有笔记', await page.evaluate(`document.querySelectorAll('[data-note]').length===4`));
  await page.click('[data-demo-reset]');
  await page.click('[data-confirm="accept"]');
  await page.wait(`document.querySelectorAll('[data-note]').length===3&&document.querySelector('h1')?.textContent==='欢迎体验易笺'`);
  record('恢复演示重新写入三篇指南', await page.evaluate(`!document.querySelector('.workspace-notes-list').textContent.includes('浏览器回归笔记')`));
  record('恢复演示不清除其他站点偏好键', await page.evaluate(`localStorage.getItem('yi-notes-demo-unrelated')==='preserved'`));
}
