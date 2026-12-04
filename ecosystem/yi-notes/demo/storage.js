import { initialDocuments } from './demo-seed.js';

const DATABASE = 'laravel-yi-notes-demo-v1';
const STORE = 'documents';
const VERSION = 1;

function openDatabase() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE, VERSION);
    request.onupgradeneeded = () => {
      const store = request.result.createObjectStore(STORE, { keyPath: 'id', autoIncrement: true });
      for (const note of initialDocuments()) store.add(note);
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(new Error(`浏览器存储打开失败：${request.error.message}`));
    request.onblocked = () => reject(new Error('浏览器数据库升级被其他标签页阻止，请关闭旧页面后重新载入。'));
  });
}

async function transaction(mode, operation) {
  const database = await openDatabase();
  try {
    return await new Promise((resolve, reject) => {
      const current = database.transaction(STORE, mode);
      let result;
      let failure;
      current.oncomplete = () => resolve(structuredClone(result));
      current.onabort = () => reject(failure ?? current.error ?? new Error('浏览器存储事务已中止，修改没有保存。'));
      const context = {
        store: current.objectStore(STORE),
        done: value => { result = value; },
        fail: error => { failure = error; current.abort(); },
      };
      try { operation(context); }
      catch (error) { context.fail(error); }
    });
  } finally {
    database.close();
  }
}

function fields(document) {
  if (typeof document.title !== 'string' || !document.title.trim()) throw new Error('请填写笔记标题，当前文字尚未保存。');
  if (typeof document.body !== 'string' || typeof document.notebook !== 'string') throw new Error('笔记正文和分组必须是文本。');
  if (![0, 1].includes(document.pinned) || !['active', 'archived', 'trashed'].includes(document.status)) throw new Error('笔记状态无效，修改没有保存。');
  return Object.fromEntries(['title', 'body', 'notebook', 'pinned', 'status'].map(key => [key, document[key]]));
}

function conflict() {
  return Object.assign(new Error('这条笔记已在其他窗口修改或删除。当前文字已保留，请先导出，再重新载入最新版本。'), { status: 409 });
}

function create(document) {
  const timestamp = new Date().toISOString();
  const note = { ...fields(document), revision: 1, created_at: timestamp, updated_at: timestamp };
  return transaction('readwrite', context => {
    const request = context.store.add(note);
    request.onsuccess = () => context.done({ ...note, id: request.result });
  });
}

function update(document) {
  const values = fields(document);
  return transaction('readwrite', context => {
    const request = context.store.get(document.id);
    request.onsuccess = () => {
      const current = request.result;
      if (!current || current.revision !== document.revision) return context.fail(conflict());
      const saved = { ...current, ...values, revision: current.revision + 1, updated_at: new Date().toISOString() };
      context.store.put(saved);
      context.done(saved);
    };
  });
}

function destroy(document) {
  return transaction('readwrite', context => {
    const request = context.store.get(document.id);
    request.onsuccess = () => {
      const current = request.result;
      if (!current || current.revision !== document.revision || current.status !== 'trashed') return context.fail(conflict());
      context.store.delete(document.id);
    };
  });
}

export const documents = Object.freeze({
  list: () => transaction('readonly', context => {
    const request = context.store.getAll();
    request.onsuccess = () => context.done(request.result);
  }),
  create, update, destroy,
});

export function resetDemo() {
  return transaction('readwrite', context => {
    context.store.clear();
    for (const note of initialDocuments()) context.store.add(note);
  });
}
