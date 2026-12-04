import { starterNotes } from './markdown.js';

export const demoNotes = Object.freeze([
  {
    title: '欢迎体验易笺', notebook: '演示指南', pinned: 1,
    body: '## 直接开始写作\n\n这是易笺的 GitHub Pages 在线演示。你可以编辑、搜索、置顶、归档笔记，体验与原生版相同的工作台。\n\n> 演示内容仅保存在当前浏览器的 IndexedDB，不会上传到服务器，也不会与其他访客共享。\n\n### 试着做几件事\n\n1. 点击「编辑」，写下一段 Markdown。\n2. 点击「保存笔记」，或按 **Ctrl / ⌘ + S**。\n3. 刷新页面，刚才保存的内容仍在。\n4. 用左侧搜索和分组整理笔记。\n5. 点击顶部「恢复演示」可清空本浏览器的演示笔记并恢复这三篇指南。\n\n### 带走你的文字\n\n可导入、导出 Markdown，也可下载全部笔记的 JSON 备份。清除站点数据会删除浏览器中的演示记录，重要内容请先导出。\n\n---\n\n原生版使用易语言 HTTP 服务与 SQLite；本页用于体验界面，不代表原生程序的性能。',
  },
  { ...starterNotes[1], notebook: '演示指南' },
  {
    title: '原生版本与在线演示', notebook: '项目说明', pinned: 0,
    body: '## 同一套工作台，两种运行环境\n\n| 版本 | 数据保存位置 | 运行方式 |\n| --- | --- | --- |\n| 当前在线演示 | 当前浏览器 IndexedDB | GitHub Pages 静态网页 |\n| 易语言原生版 | 本机 SQLite 文件 | Windows x86 易语言程序 |\n\n### 原生版做了什么\n\n易笺是 Laravel 易的首个 Web 生态应用。原生版由一个易语言 EXE 提供网页、HTTP API 与 SQLite 读写。\n\n### 演示版做了什么\n\n复用相同的编辑、预览、搜索和整理界面，在浏览器中实际保存笔记。不同访客的数据彼此独立；同一浏览器的多个标签页保存时也检查版本，避免旧内容覆盖新内容。\n\n这里没有运行易语言后端，浏览器操作耗时不能用作原生版跑分。\n\n- [原生版使用手册](https://qinsx2002.github.io/laravel-yi/yi-notes.html)\n- [源代码与 MIT 许可证](https://github.com/qinsx2002/laravel-yi/tree/main/ecosystem/yi-notes)',
  },
]);

export function initialDocuments() {
  const timestamp = new Date().toISOString();
  return demoNotes.map((note, index) => ({ ...note, id: index + 1, status: 'active',
    revision: 1, created_at: timestamp, updated_at: timestamp }));
}

export const starterNotesForDemo = demoNotes;
