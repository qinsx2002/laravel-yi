import fs from 'node:fs';
import path from 'node:path';

export async function layouts(page, context) {
  const { record, output } = context;
  await page.evaluate(`document.querySelector('#workspace-notice').hidden=true`);
  for (const [width, height] of [[1440, 900], [1024, 768], [820, 1180], [768, 1024], [390, 844]]) {
    await page.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 600 });
    await page.evaluate(`document.querySelector('#workspace-root').dataset.panel='editor'`);
    await page.evaluate('document.fonts.ready');
    record(`${width}px 页面及工作台无横向溢出`, await page.evaluate(`document.documentElement.scrollWidth<=innerWidth&&document.querySelector('#workspace-root').scrollWidth<=innerWidth`));
    record(`${width}px 正文与保存操作可见`, await page.evaluate(`document.querySelector('.workspace-document').clientWidth>200&&document.querySelector('[data-action="save"]').getBoundingClientRect().right<=innerWidth`));
    const shot = await page.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
    fs.writeFileSync(path.join(output, `工作台-${width}.png`), Buffer.from(shot.data, 'base64'));
  }
  await page.click('[data-action="back"]');
  record('手机返回笔记列表', await page.evaluate(`getComputedStyle(document.querySelector('.workspace-library')).display!=='none'`));
  await page.click('[data-action="menu"]');
  record('手机导航整屏展开', await page.evaluate(`document.querySelector('.workspace-sidebar').getBoundingClientRect().width===innerWidth`));
  await page.send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape' });
  record('Escape关闭手机导航', await page.evaluate(`document.querySelector('#workspace-root').dataset.navigation==='closed'`));
  await page.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
}

export async function editing(page, record) {
  await page.click('[data-action="new"]');
  await page.fill('#workspace-title', '浏览器回归笔记 📝');
  await page.fill('#workspace-notebook', '测试分组');
  await page.fill('#workspace-body', '## 正文验证\n\n**中文** 与 emoji 📝\n\n<script>window.xss=true</script>\n<img src=x onerror="window.xss=true">\n[危险链接](javascript:alert(1))');
  record('输入修改显示未保存状态', await page.evaluate(`document.querySelector('#workspace-save-status').textContent.includes('未保存')`));
  await page.click('[data-action="save"]');
  record('保存成功并显示版本', await page.evaluate(`document.querySelector('#workspace-save-status').textContent.includes('版本 2')`));
  await page.click('[data-mode="preview"]');
  record('Markdown标题和加粗真实渲染', await page.evaluate(`document.querySelector('.workspace-markdown h2').textContent==='正文验证'&&document.querySelector('.workspace-markdown strong').textContent==='中文'`));
  record('脚本、事件图片和javascript链接已清理', await page.evaluate(`!window.xss&&!document.querySelector('.workspace-markdown script,.workspace-markdown img,.workspace-markdown a[href^="javascript:"]')`));
  await page.evaluate(`document.documentElement.dataset.ready='0'`);
  await page.send('Page.reload');
  await page.wait(`document.documentElement.dataset.ready==='1'&&document.querySelector('h1')?.textContent==='浏览器回归笔记 📝'`);
  record('刷新后从原生API恢复已保存内容', await page.evaluate(`document.querySelector('.workspace-markdown h2').textContent==='正文验证'`));
  await page.fill('#workspace-search', '正文验证');
  record('正文全文搜索', await page.evaluate(`document.querySelectorAll('.workspace-note-card').length===1`));
  await page.fill('#workspace-search', '绝对不存在的关键词');
  record('搜索空态', await page.evaluate(`!!document.querySelector('.workspace-list-empty')`));
  await page.fill('#workspace-search', '');
  await page.click('[data-action="pin"]');
  record('置顶写入后重新排序', await page.evaluate(`document.querySelector('.workspace-note-card').textContent.includes('浏览器回归笔记')`));
}

export async function lifecycle(page, record) {
  await page.click('[data-action="archive"]');
  await page.click('[data-view="archived"]');
  record('归档笔记可见且禁止编辑', await page.evaluate(`document.querySelector('h1').textContent==='浏览器回归笔记 📝'&&document.querySelector('[data-mode="edit"]').disabled`));
  await page.click('[data-action="restore"]');
  await page.click('[data-view="all"]');
  await page.evaluate(`[...document.querySelectorAll('[data-note]')].find(e=>e.textContent.includes('浏览器回归笔记')).click()`);
  await page.click('[data-action="trash"]');
  await page.click('[data-view="trashed"]');
  record('回收站保留笔记', await page.evaluate(`document.querySelector('h1').textContent==='浏览器回归笔记 📝'`));
  await page.click('[data-action="restore"]');
  await page.click('[data-view="all"]');
  await page.evaluate(`[...document.querySelectorAll('[data-note]')].find(e=>e.textContent.includes('浏览器回归笔记')).click()`);
  record('回收站还原后正文仍在', await page.evaluate(`document.querySelector('.workspace-markdown h2').textContent==='正文验证'`));
}

export async function conflict(page, record) {
  await page.click('[data-mode="edit"]');
  await page.fill('#workspace-body', '未保存的本地文字');
  await page.click('[data-view="pinned"]');
  record('离开未保存内容需要确认', await page.evaluate(`document.querySelector('#workspace-confirm').open`));
  await page.click('[data-confirm="cancel"]');
  record('取消离开保留草稿', await page.evaluate(`document.querySelector('#workspace-body').value==='未保存的本地文字'`));
  await page.evaluate(`(async()=>{const {data}=await (await fetch('/api/documents')).json();const n=data.find(n=>n.title==='浏览器回归笔记 📝');const r=await fetch('/api/documents/'+n.id,{method:'PUT',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({...n,body:'另一个窗口的更新'})});if(!r.ok)throw new Error('concurrent update failed');})()`);
  await page.click('[data-action="save"]');
  record('冲突显示错误并保留草稿', await page.evaluate(`document.querySelector('.workspace-error').textContent.includes('其他窗口')&&document.querySelector('#workspace-body').value==='未保存的本地文字'`));
  await page.click('[data-action="refresh"]');
  await page.click('[data-confirm="accept"]');
  await page.wait(`document.querySelector('#workspace-root').getAttribute('aria-busy')==='false'&&!document.querySelector('#workspace-confirm').open`);
  record('用户确认后载入最新版本', await page.evaluate(`document.querySelector('#workspace-body').value==='另一个窗口的更新'`));
  await page.fill('#workspace-title', '   ');
  await page.click('[data-action="save"]');
  record('空标题不伪报保存成功', await page.evaluate(`document.querySelector('.workspace-error').textContent.includes('填写笔记标题')`));
  await page.fill('#workspace-title', '浏览器回归笔记 📝');
  await page.click('[data-action="save"]');
}

export async function commandsAndTheme(page, record) {
  await page.send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'k', code: 'KeyK', modifiers: 2 });
  record('Ctrl+K打开命令面板', await page.evaluate(`document.querySelector('#workspace-command').open`));
  await page.fill('#workspace-command-query', '主题');
  record('命令搜索', await page.evaluate(`document.querySelectorAll('#workspace-command-results button').length===1`));
  await page.click('#workspace-command-results button');
  record('命令切换深色主题', await page.evaluate(`document.documentElement.dataset.theme==='dark'`));
  await page.evaluate(`document.documentElement.dataset.ready='0'`);
  await page.send('Page.reload');
  await page.wait(`document.documentElement.dataset.ready==='1'`);
  record('刷新保留主题偏好', await page.evaluate(`document.documentElement.dataset.theme==='dark'`));
  await page.click('[data-action="theme"]');
}

export async function filesAndDelete(page, context) {
  const { record, output, session } = context;
  const source = path.join(output, '导入往返.md');
  const content = '# 导入往返 📝\n\n引号 " 与换行\n\n```sql\nSELECT 1;\n```';
  fs.writeFileSync(source, content);
  await session.send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: output });
  const { root } = await page.send('DOM.getDocument');
  const { nodeId } = await page.send('DOM.querySelector', { nodeId: root.nodeId, selector: '#workspace-import' });
  await page.send('DOM.setFileInputFiles', { nodeId, files: [source] });
  await page.wait(`document.querySelector('h1')?.textContent==='导入往返 📝'&&document.querySelector('#workspace-root').getAttribute('aria-busy')==='false'`);
  record('真实文件导入Markdown并保存', await page.evaluate(`document.querySelector('.workspace-markdown code').textContent.trim()==='SELECT 1;'`));
  await page.click('[data-action="export"]');
  const exportPath = path.join(output, '导入往返 📝.md');
  await page.wait(`document.querySelector('#workspace-notice').textContent.includes('导出')`);
  const deadline = Date.now() + 5000;
  while (!fs.existsSync(exportPath) || fs.statSync(exportPath).size !== Buffer.byteLength(content)) {
    if (Date.now() > deadline) throw new Error('Markdown download failed');
    await new Promise(resolve => setTimeout(resolve, 30));
  }
  record('Markdown下载逐字与导入文件一致', fs.readFileSync(exportPath, 'utf8') === content);
  await page.click('[data-action="backup"]');
  const backupPath = path.join(output, `yi-notes-${new Date().toISOString().slice(0, 10)}.json`);
  const backupDeadline = Date.now() + 5000;
  while (!fs.existsSync(backupPath) || fs.statSync(backupPath).size === 0 || fs.existsSync(backupPath + '.crdownload')) {
    if (Date.now() > backupDeadline) throw new Error('Backup download failed');
    await new Promise(resolve => setTimeout(resolve, 30));
  }
  const backup = JSON.parse(fs.readFileSync(backupPath, 'utf8'));
  record('JSON备份下载含真实数据库记录', backup.format === 'yi-notes/v1' && backup.documents.some(note => note.title === '导入往返 📝'));
  await page.click('[data-action="trash"]');
  await page.click('[data-view="trashed"]');
  await page.click('[data-action="destroy"]');
  record('永久删除需要显式确认', await page.evaluate(`document.querySelector('#workspace-confirm').open`));
  await page.click('[data-confirm="accept"]');
  await page.wait(`document.querySelector('#workspace-root').getAttribute('aria-busy')==='false'&&!document.querySelector('#workspace-confirm').open`);
  record('永久删除后列表不再存在该笔记', await page.evaluate(`!document.querySelector('.workspace-notes-list').textContent.includes('导入往返')`));
}
