import { download } from './api.js';
import { renderWorkspace, filteredNotes } from './render.js';
import { starterNotesForDemo as starterNotes } from './demo-seed.js';

const NOTICE_DURATION = 4000;
const blankDocument = notebook => ({ title: '未命名笔记', body: '', notebook: notebook ?? '', pinned: 0, status: 'active' });

export class Workspace {
  constructor({ root, api, confirm }) {
    this.root = root;
    this.api = api;
    this.confirm = confirm;
    this.state = { notes: [], selected: null, draft: null, query: '', notebook: null,
      view: 'all', mode: 'preview', dirty: false, busy: false, error: null,
      theme: localStorage.getItem('yi-notes-demo-theme') || 'light' };
  }

  paint() {
    this.root.innerHTML = renderWorkspace(this.state);
    this.root.setAttribute('aria-busy', String(this.state.busy));
    this.root.querySelectorAll('button,input,textarea').forEach(element => { if (this.state.busy) element.disabled = true; });
    document.title = `${this.state.draft?.title || '个人知识工作台'} · 易笺`;
  }

  notice(message) {
    const element = document.querySelector('#workspace-notice');
    clearTimeout(this.noticeTimer);
    element.textContent = message;
    element.hidden = false;
    this.noticeTimer = setTimeout(() => { element.hidden = true; }, NOTICE_DURATION);
  }

  async execute(operation) {
    if (this.state.busy) return;
    this.state = { ...this.state, busy: true, error: null };
    this.paint();
    try { await operation(); }
    catch (error) { this.state = { ...this.state, error: error.message }; this.notice(error.message); }
    finally { this.state = { ...this.state, busy: false }; this.paint(); }
  }

  async mayLeave() {
    return !this.state.dirty || await this.confirm('当前修改还没有保存。离开会丢弃这些修改，确定继续吗？');
  }

  select(id) {
    const note = this.state.notes.find(item => item.id === id) || null;
    this.state = { ...this.state, selected: note?.id ?? null, draft: note ? { ...note } : null, dirty: false, error: null };
    if (note) localStorage.setItem('yi-notes-demo-selected', String(note.id));
    this.paint();
  }

  async refresh() {
    if (!await this.mayLeave()) return;
    await this.execute(async () => {
      const notes = await this.api.list();
      this.state = { ...this.state, notes };
      const preferred = this.state.selected ?? Number(localStorage.getItem('yi-notes-demo-selected'));
      const visible = filteredNotes(this.state);
      this.select(visible.find(note => note.id === preferred)?.id ?? visible[0]?.id ?? null);
      document.documentElement.dataset.ready = '1';
    });
  }

  acceptDocument(note) {
    localStorage.setItem('yi-notes-demo-selected', String(note.id));
    this.state = { ...this.state, notes: [...this.state.notes.filter(item => item.id !== note.id), note],
      selected: note.id, draft: { ...note }, dirty: false, error: null };
  }

  async save() {
    if (!this.state.draft || this.state.draft.status !== 'active') return;
    if (!this.state.draft.title.trim()) throw new Error('请填写笔记标题，当前文字尚未保存。');
    this.acceptDocument(await this.api.update(this.state.draft));
    this.notice('笔记已保存到此浏览器');
  }

  async create() {
    if (!await this.mayLeave()) return;
    await this.execute(async () => {
      this.acceptDocument(await this.api.create(blankDocument(this.state.notebook)));
      this.state = { ...this.state, mode: 'edit', view: 'all', query: '' };
      this.root.dataset.panel = 'editor';
    });
    const title = document.querySelector('#workspace-title');
    title?.focus(); title?.select();
  }

  async updateDocument(patch) {
    if (!this.state.draft) return;
    await this.execute(async () => {
      if (this.state.dirty) await this.save();
      this.acceptDocument(await this.api.update({ ...this.state.draft, ...patch }));
      const visible = filteredNotes(this.state);
      if (!visible.some(note => note.id === this.state.selected)) this.select(visible[0]?.id ?? null);
    });
  }

  async destroy() {
    if (!this.state.draft || !await this.confirm(`永久删除「${this.state.draft.title}」？此操作无法还原。`)) return;
    await this.execute(async () => {
      await this.api.destroy(this.state.draft);
      this.state = { ...this.state, notes: this.state.notes.filter(note => note.id !== this.state.selected) };
      this.select(filteredNotes(this.state)[0]?.id ?? null);
      this.notice('笔记已永久删除');
    });
  }

  async starter() {
    await this.execute(async () => {
      for (const note of starterNotes) {
        const created = await this.api.create({ ...note, status: 'active' });
        this.state = { ...this.state, notes: [...this.state.notes, created] };
      }
      this.select(this.state.notes.find(note => note.title === '欢迎来到易笺').id);
      this.root.dataset.panel = 'editor';
      this.notice('三篇入门手册已保存，可直接编辑');
    });
  }

  exportNote() {
    if (!this.state.draft) return this.notice('请先打开一条笔记');
    const name = this.state.draft.title.replace(/[\\/:*?"<>|]/g, '_');
    download(`${name}.md`, `# ${this.state.draft.title}\n\n${this.state.draft.body}`);
    this.notice(this.state.dirty ? '已导出包含未保存修改的 Markdown' : '已导出 Markdown');
  }

  async backup() {
    await this.execute(async () => {
      const notes = await this.api.list();
      download(`yi-notes-${new Date().toISOString().slice(0, 10)}.json`, JSON.stringify({
        format: 'yi-notes/v1', exported_at: new Date().toISOString(), documents: notes,
      }, null, 2), 'application/json;charset=utf-8');
      this.notice(`已备份 ${notes.length} 条已保存笔记，包含归档和回收站`);
    });
  }

  async importFile(file) {
    if (!file || !await this.mayLeave()) return;
    await this.execute(async () => {
      const text = await file.text();
      const heading = text.match(/^#\s+(.+)\r?\n/);
      const title = heading?.[1].trim() || file.name.replace(/\.(md|markdown)$/i, '');
      const body = heading ? text.slice(heading[0].length).replace(/^\r?\n/, '') : text;
      this.acceptDocument(await this.api.create({ ...blankDocument(this.state.notebook), title, body }));
      this.state = { ...this.state, view: 'all', query: '', mode: 'preview' };
      this.root.dataset.panel = 'editor';
      this.notice('Markdown 已导入并保存');
    });
  }

  async changeView(view, notebook = null) {
    if (!await this.mayLeave()) return;
    this.state = { ...this.state, view, notebook, query: '' };
    this.select(filteredNotes(this.state)[0]?.id ?? null);
    this.root.dataset.navigation = 'closed';
    this.root.dataset.panel = 'library';
  }

  theme() {
    this.state = { ...this.state, theme: this.state.theme === 'light' ? 'dark' : 'light' };
    localStorage.setItem('yi-notes-demo-theme', this.state.theme);
    this.paint();
  }

  change(patch) {
    this.state = { ...this.state, ...patch };
  }
}
