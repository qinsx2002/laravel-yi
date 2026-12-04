import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { chromeSession, connectPage } from './cdp.mjs';
import { layouts, editing, lifecycle, conflict, commandsAndTheme, filesAndDelete } from './browser_cases.mjs';

const origin = process.argv[2] || 'http://127.0.0.1:18765';
const output = process.argv[3];
assert(output && path.isAbsolute(output), 'Supply an absolute external artifact directory');
fs.mkdirSync(output, { recursive: true });
const checks = [];
const record = (name, passed) => { assert(passed, name); checks.push(name); };
const session = await chromeSession();
const report = { passed: false, checks, errors: [] };
try {
  const page = await connectPage(session, origin);
  record('真实API空库启动', await page.evaluate(`document.querySelector('.workspace-welcome h1').textContent==='从第一条笔记开始'`));
  await page.click('[data-action="starter"]');
  record('主动添加三篇真实入门手册', await page.evaluate(`document.querySelectorAll('.workspace-note-card').length===3&&document.querySelector('h1').textContent==='欢迎来到易笺'`));
  await layouts(page, { record, output });
  await editing(page, record);
  await lifecycle(page, record);
  await conflict(page, record);
  await commandsAndTheme(page, record);
  await filesAndDelete(page, { record, output, session });
  record('无未捕获浏览器异常', session.errors.length === 0);
  report.passed = true;
} catch (error) {
  report.errors.push(error.stack, ...session.errors);
} finally {
  await session.close();
  fs.writeFileSync(path.join(output, '浏览器回归.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report, null, 2));
  process.exitCode = report.passed ? 0 : 1;
}
