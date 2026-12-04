const API = '/api/documents';
const FIELDS = ['title', 'body', 'notebook', 'pinned', 'status', 'revision'];

async function request(method, url, document) {
  const options = { method, headers: { Accept: 'application/json' } };
  if (document) {
    options.headers['Content-Type'] = 'application/x-www-form-urlencoded;charset=UTF-8';
    options.body = new URLSearchParams(FIELDS.map(key => [key, document[key] ?? '']));
  }
  const response = await fetch(url, options);
  if (response.status === 204) return null;
  const payload = await response.json();
  if (!response.ok) {
    const error = new Error(response.status === 409
      ? '这条笔记已在其他窗口修改。当前文字已保留，请先导出，再重新载入最新版本。'
      : `请求失败（${response.status}）：${payload.message}`);
    error.status = response.status;
    throw error;
  }
  return payload.data;
}

export const documents = Object.freeze({
  list: () => request('GET', API),
  create: async document => (await request('POST', API, document))[0],
  update: async document => (await request('PUT', `${API}/${document.id}`, document))[0],
  destroy: document => request('DELETE', `${API}/${document.id}?revision=${document.revision}`),
});

export function download(name, content, type = 'text/markdown;charset=utf-8') {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const anchor = Object.assign(document.createElement('a'), { href: url, download: name });
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
