import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';

export const pause = ms => new Promise(resolve => setTimeout(resolve, ms));

export async function chromeSession() {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'yi-notes-browser-'));
  const chrome = spawn(process.env.CHROME_PATH || '/usr/bin/google-chrome', [
    '--headless=new', `--user-data-dir=${profile}`, '--remote-debugging-port=0',
    '--no-first-run', '--disable-extensions', '--disable-gpu', '--use-angle=swiftshader',
    '--enable-unsafe-swiftshader', 'about:blank'], { stdio: 'ignore' });
  const portFile = path.join(profile, 'DevToolsActivePort');
  const deadline = Date.now() + 10000;
  while (!fs.existsSync(portFile)) {
    if (Date.now() > deadline || chrome.exitCode !== null) throw new Error('Chrome startup failed');
    await pause(50);
  }
  const port = Number(fs.readFileSync(portFile, 'utf8').split('\n')[0]);
  const version = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json();
  const websocket = new WebSocket(version.webSocketDebuggerUrl);
  await new Promise(resolve => websocket.addEventListener('open', resolve, { once: true }));
  const pending = new Map();
  const errors = [];
  const requests = [];
  let sequence = 0;
  websocket.addEventListener('message', event => {
    const message = JSON.parse(event.data);
    if (message.id) {
      const { resolve, reject } = pending.get(message.id);
      pending.delete(message.id);
      if (message.error) reject(new Error(message.error.message));
      else resolve(message.result);
    }
    if (message.method === 'Runtime.exceptionThrown') errors.push(message.params.exceptionDetails);
    if (message.method === 'Network.requestWillBeSent') requests.push(message.params.request.url);
  });
  const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
    const id = ++sequence; pending.set(id, { resolve, reject });
    websocket.send(JSON.stringify({ id, method, params, sessionId }));
  });
  return { send, errors, requests, close: async () => {
    await send('Browser.close');
    await new Promise(resolve => chrome.exitCode !== null ? resolve() : chrome.once('exit', resolve));
    websocket.close();
    fs.rmSync(profile, { recursive: true, force: true });
  } };
}

export async function connectPage(session, origin, options = {}) {
  const { targetId } = await session.send('Target.createTarget', { url: 'about:blank', ...options });
  const { sessionId } = await session.send('Target.attachToTarget', { targetId, flatten: true });
  const send = (method, params) => session.send(method, params, sessionId);
  const evaluate = async expression => {
    const result = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true, userGesture: true });
    if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails));
    return result.result.value;
  };
  await send('Page.enable'); await send('Runtime.enable');
  await send('Network.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url: origin });
  const wait = async expression => {
    const deadline = Date.now() + 8000;
    while (!await evaluate(expression)) {
      if (Date.now() > deadline) throw new Error(`Timed out: ${expression}`);
      await pause(30);
    }
  };
  await wait(`document.documentElement?.dataset.ready==='1'`);
  return { targetId, send, evaluate, wait, click: async selector => {
    await evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`);
    await pause(30);
    await wait(`document.querySelector('#workspace-root').getAttribute('aria-busy')==='false'`);
  }, fill: async (selector, value) => evaluate(`(() => {const e=document.querySelector(${JSON.stringify(selector)});e.value=${JSON.stringify(value)};e.dispatchEvent(new Event('input',{bubbles:true}));})()`) };
}
