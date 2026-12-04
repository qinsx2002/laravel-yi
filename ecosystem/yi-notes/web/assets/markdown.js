export function escape(text) {
  return String(text).replace(/[&<>"']/g, character => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[character]);
}

export function markdown(source) {
  const html = window.marked.parse(source, { gfm: true, breaks: false });
  return window.DOMPurify.sanitize(html, {
    FORBID_TAGS: ['img', 'video', 'audio', 'iframe', 'form', 'input', 'style', 'svg', 'math'],
    FORBID_ATTR: ['style', 'id', 'name'],
  });
}

export const starterNotes = Object.freeze([
  {
    title: '欢迎来到易笺', notebook: '使用指南', pinned: 1,
    body: '## 给想法一个落脚点\n\n易笺是一间安静的个人知识工作室。写下一段代码、一次阅读，或今天还没想清楚的问题。\n\n> 文字属于你，数据也属于你。\n\n### 从这里开始\n\n1. 点击「编辑」，修改这条笔记。\n2. 用 **Ctrl / ⌘ + S** 保存到本机。\n3. 在左侧搜索标题、正文或分组。\n4. 不再常用的笔记可以归档，删除的笔记先进入回收站。\n\n### 一个真实的 Web 起点\n\n浏览器中的每次保存，都经过 Laravel 易的 HTTP 服务和参数化 SQL，最终写入 SQLite。刷新页面、关闭程序后再打开，笔记仍然在这里。\n\n---\n\n你可以随时把笔记导出为 Markdown，或备份全部笔记为 JSON。',
  },
  {
    title: 'Markdown 写作手册', notebook: '使用指南', pinned: 0,
    body: '## 简单的文字，清楚的表达\n\n用 `#` 创建标题，用 `**文字**` 加粗。\n\n### 列表与链接\n\n- 用短句记录关键事实\n- 用分组组织不同主题\n- [Laravel 易文档](https://qinsx2002.github.io/laravel-yi/)\n\n### 代码\n\n```javascript\nconst idea = "把一个想法写下来";\nconsole.log(idea);\n```\n\n### 表格\n\n| 快捷键 | 操作 |\n| --- | --- |\n| Ctrl / ⌘ + S | 保存笔记 |\n| Ctrl / ⌘ + K | 打开命令 |\n| Esc | 关闭弹窗 |\n\n> 预览会清理可执行 HTML。远程图片不会加载。',
  },
  {
    title: 'Laravel 易应用开发笔记', notebook: '开发记录', pinned: 0,
    body: '## 从框架到工作台\n\n易笺是 Laravel 易的首个完整 Web 生态应用。\n\n### 请求如何变成数据\n\n1. 浏览器发送表单编码的 HTTP 请求。\n2. Laravel 易解析方法、路径和正文。\n3. 路由将请求交给文档服务。\n4. SQLite 参数绑定写入数据。\n5. 返回 JSON，页面显示保存后的版本。\n\n### 目录\n\n```text\nnative/   易语言应用与数据服务\nweb/      工作台与 Markdown 预览\ntools/    构建、数据与验收脚本\ntests/    API 与浏览器回归\n```\n\n### 本次研究的问题\n\n在现有易语言同步网络能力下，一个可运行、可编辑、可持久化的 Web 应用能做到什么程度？答案由代码和实测记录给出。',
  },
]);
