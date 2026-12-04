import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { chromeSession, connectPage } from './cdp.mjs';
import { serveDemo } from './demo_server.mjs';
import { layouts, editing, lifecycle, commandsAndTheme, filesAndDelete } from './browser_cases.mjs';
import { conflictBetweenTabs, storageFailure, isolationAndReset } from './demo_cases.mjs';

const output = process.argv[2];
assert(output && path.isAbsolute(output), 'Supply an absolute external artifact directory');
fs.mkdirSync(output, { recursive: true });
const checks = [];
const record = (name, passed) => {
  assert(passed, name); checks.push(name.replace('原生API', '浏览器存储'));
};
const server = await serveDemo();
const session = await chromeSession();
const report = { passed: false, checks, errors: [], url: server.url };
try {
  const page = await connectPage(session, server.url);
  const context = { record, session, url: server.url, output };
  record('子目录部署直接显示三篇演示笔记', await page.evaluate(`document.querySelectorAll('[data-note]').length===3&&document.querySelector('h1').textContent==='欢迎体验易笺'`));
  record('持续显示浏览器保存与后端范围说明', await page.evaluate(`document.querySelector('.yi-notes-demo-bar').textContent.includes('仅保存在此浏览器')&&document.body.textContent.includes('未运行易语言后端')`));
  await layouts(page, context);
  await editing(page, record);
  await lifecycle(page, record);
  await conflictBetweenTabs(page, context);
  await commandsAndTheme(page, record);
  const downloads = fs.mkdtempSync(path.join(output, '文件往返-'));
  await filesAndDelete(page, { ...context, output: downloads });
  await storageFailure(page, record);
  await isolationAndReset(page, context);
  record('没有请求原生HTTP API', session.requests.every(url => !new URL(url).pathname.startsWith('/api/')));
  record('资源从项目子目录正确加载', await page.evaluate(`document.fonts.check('16px "Host Grotesk"')&&[...document.images].every(image=>image.complete&&image.naturalWidth>0)`));
  record('无未捕获浏览器异常', session.errors.length === 0);
  report.passed = true;
} catch (error) { report.errors.push(error.stack, ...session.errors); }
finally {
  await session.close();
  await server.close();
  fs.writeFileSync(path.join(output, '演示回归.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report, null, 2));
  process.exitCode = report.passed ? 0 : 1;
}
