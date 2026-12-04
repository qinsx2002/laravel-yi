// 文档交互回归；单个 Chrome、独立配置目录，结束时关闭自己启动的进程。
import assert from 'node:assert/strict';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../public/docs');
const output = process.argv[2];
const chromePath = process.env.CHROME_PATH;
assert(chromePath, 'CHROME_PATH must point to Chrome');
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'laravel-yi-docs-regression-'));
const checks = [];
const errors = [];
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
const mime = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.svg': 'image/svg+xml', '.csv': 'text/csv' };
const server = http.createServer((request, response) => {
  const target = path.resolve(root, '.' + decodeURIComponent(new URL(request.url, 'http://localhost').pathname));
  if (!target.startsWith(root + path.sep) || !fs.existsSync(target)) {
    response.writeHead(404).end();
    return;
  }
  response.writeHead(200, { 'content-type': mime[path.extname(target)] });
  fs.createReadStream(target).pipe(response);
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const origin = `http://127.0.0.1:${server.address().port}`;
const chrome = spawn(chromePath, ['--headless=new', `--user-data-dir=${profile}`,
  '--remote-debugging-port=0', '--no-first-run', '--disable-extensions',
  '--disable-gpu', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', 'about:blank'], { stdio: 'ignore' });
let websocket;
const deadline = setTimeout(() => { chrome.kill(); server.close(); process.exit(1); }, 60000);

async function connect() {
  const portFile = path.join(profile, 'DevToolsActivePort');
  while (!fs.existsSync(portFile)) await pause(50);
  const port = Number(fs.readFileSync(portFile, 'utf8').split('\n')[0]);
  const version = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json();
  websocket = new WebSocket(version.webSocketDebuggerUrl);
  await new Promise(resolve => websocket.addEventListener('open', resolve, { once: true }));
  let sequence = 0;
  const pending = new Map();
  websocket.addEventListener('message', event => {
    const message = JSON.parse(event.data);
    if (message.id) {
      const { resolve, reject } = pending.get(message.id);
      pending.delete(message.id);
      if (message.error) reject(new Error(message.error.message));
      else resolve(message.result);
    }
    if (message.method === 'Runtime.exceptionThrown') errors.push(message.params.exceptionDetails.text);
  });
  return (method, params = {}, sessionId) => new Promise((resolve, reject) => {
    const id = ++sequence;
    pending.set(id, { resolve, reject });
    websocket.send(JSON.stringify({ id, method, params, sessionId }));
  });
}

function record(name, value) {
  assert(value, name);
  checks.push(name);
}

async function interactions(send, evaluate) {
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'k', code: 'KeyK', modifiers: 2 });
  record('Ctrl+K 打开搜索', await evaluate(`document.querySelector('dialog').open`));
  await evaluate(`document.querySelector('#documentation-query').value='SQLite 迁移';document.querySelector('#documentation-query').dispatchEvent(new Event('input'))`);
  record('多词中文搜索定位章节', await evaluate(`[...document.querySelectorAll('.documentation-search-results a')].some(a=>a.textContent.includes('数据库'))`));
  await evaluate(`document.querySelector('#documentation-query').value='zzxxyy不存在';document.querySelector('#documentation-query').dispatchEvent(new Event('input'))`);
  record('搜索无结果提示', await evaluate(`!!document.querySelector('.documentation-empty')`));
  await send('Input.dispatchKeyEvent', { type: 'rawKeyDown', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  await send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  await pause(30);
  record('Escape 关闭搜索', await evaluate(`!document.querySelector('dialog').open`));
  await evaluate(`document.querySelector('[data-toggle-theme]').click()`);
  record('切换深色主题', await evaluate(`document.documentElement.dataset.theme==='dark'`));
  await evaluate(`document.querySelector('[data-toggle-theme]').click()`);
  record('恢复浅色主题', await evaluate(`document.documentElement.dataset.theme==='light'`));
  await evaluate(`document.querySelector('.documentation-copy').click()`);
  await pause(100);
  record('代码复制反馈', await evaluate(`document.querySelector('.documentation-copy').textContent==='已复制'`));
  record('剪贴板内容匹配源码', await evaluate(`navigator.clipboard.readText().then(text=>text===document.querySelector('.documentation-codeblock code').textContent)`));
}

async function layouts(send, evaluate) {
  for (const [width, height] of [[1440, 900], [1024, 768], [820, 1180], [768, 1024], [390, 844]]) {
    await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 600 });
    await pause(30);
    record(`${width}px 页面无横向溢出`, await evaluate(`document.documentElement.scrollWidth<=innerWidth`));
  }
  await evaluate(`document.querySelector('[data-toggle-navigation]').click()`);
  record('手机目录展开及导航完整', await evaluate(`document.querySelector('[data-toggle-navigation]').getAttribute('aria-expanded')==='true'&&document.querySelectorAll('.documentation-sidebar a').length===window.LARAVEL_YI_SEARCH.length`));
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape' });
  record('Escape 收起手机目录', await evaluate(`document.querySelector('[data-toggle-navigation]').getAttribute('aria-expanded')==='false'`));
}

async function performancePage(send, evaluate) {
  await send('Page.navigate', { url: origin + '/experiments.html' });
  while (!(await evaluate(`document.readyState==='complete'&&location.pathname==='/experiments.html'`))) await pause(30);
  record('实验页三张图加载完成', await evaluate(`document.querySelectorAll('article img').length===3&&[...document.querySelectorAll('article img')].every(img=>img.complete&&img.naturalWidth>0)`));
  record('统一表显示八框架及易语言成绩', await evaluate(`document.querySelector('article table tbody').rows.length===8&&document.querySelector('article table tbody tr:last-child').textContent.includes('43.62')`));
  record('排行数据可下载并与表格一致', await evaluate(`fetch('assets/framework_performance_ranking.json').then(r=>r.json()).then(data=>data.ranking.length===8&&data.ranking[7].rps===43.62)`));
  for (const [width, height] of [[1440, 900], [1024, 768], [820, 1180], [768, 1024], [390, 844]]) {
    await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 600 });
    await pause(30);
    record(`实验页 ${width}px 图片和页面无横向溢出`, await evaluate(`document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('article img')].every(img=>img.getBoundingClientRect().right<=innerWidth)`));
  }
}

try {
  const send = await connect();
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const page = (method, params) => send(method, params, sessionId);
  const evaluate = async expression => {
    const result = await page('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true, userGesture: true });
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.text);
    return result.result.value;
  };
  await page('Page.enable');
  await page('Runtime.enable');
  await page('Page.bringToFront');
  await send('Browser.grantPermissions', { origin, permissions: ['clipboardReadWrite', 'clipboardSanitizedWrite'] });
  await page('Page.navigate', { url: origin + '/index.html' });
  while (!(await evaluate(`document.readyState==='complete'&&!!window.LARAVEL_YI_SEARCH`))) await pause(30);
  await interactions(page, evaluate);
  await layouts(page, evaluate);
  await performancePage(page, evaluate);
  record('无浏览器未捕获异常', errors.length === 0);
} catch (error) {
  errors.push(error.stack);
} finally {
  const report = { passed: errors.length === 0, checks_run: checks.length, checks, errors };
  if (output) fs.writeFileSync(output, JSON.stringify(report, null, 2) + '\n');
  console.log(JSON.stringify(report, null, 2));
  websocket?.close();
  chrome.kill();
  await new Promise(resolve => chrome.exitCode !== null ? resolve() : chrome.once('exit', resolve));
  await new Promise(resolve => server.close(resolve));
  fs.rmSync(profile, { recursive: true, force: true });
  clearTimeout(deadline);
  process.exitCode = report.passed ? 0 : 1;
}
