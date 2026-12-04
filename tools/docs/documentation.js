(() => {
  const root = document.documentElement;
  const dialog = document.querySelector('.documentation-search-dialog');
  const query = document.querySelector('#documentation-query');
  const results = document.querySelector('.documentation-search-results');
  const navigation = document.querySelector('.documentation-sidebar');
  const menu = document.querySelector('[data-toggle-navigation]');
  const searchIndex = window.LARAVEL_YI_SEARCH;

  function showSearch() {
    if (!dialog.open) dialog.showModal();
    query.focus();
    renderResults();
  }

  function renderResults() {
    const words = query.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const matches = searchIndex.filter(page => words.every(word => page.text.toLowerCase().includes(word)));
    results.replaceChildren();
    for (const page of matches) {
      const item = document.createElement('li');
      const link = document.createElement('a');
      const title = document.createElement('strong');
      const description = document.createElement('small');
      link.href = page.url;
      title.textContent = page.title;
      description.textContent = page.description;
      link.append(title, description);
      item.append(link);
      results.append(item);
    }
    if (!matches.length) {
      const empty = document.createElement('li');
      empty.className = 'documentation-empty';
      empty.textContent = '没有找到相关章节。';
      results.append(empty);
    }
  }

  document.querySelector('[data-open-search]').addEventListener('click', showSearch);
  query.addEventListener('input', renderResults);
  document.addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
      event.preventDefault();
      showSearch();
    }
  });
  dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
  document.querySelector('[data-toggle-theme]').addEventListener('click', () => {
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
  });
  menu.addEventListener('click', () => {
    const open = navigation.dataset.open !== 'true';
    navigation.dataset.open = String(open);
    menu.setAttribute('aria-expanded', String(open));
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      if (dialog.open) dialog.close();
      navigation.dataset.open = 'false';
      menu.setAttribute('aria-expanded', 'false');
    }
  });
  for (const button of document.querySelectorAll('.documentation-copy')) {
    button.addEventListener('click', async () => {
      const code = button.parentElement.querySelector('code').textContent;
      try {
        await navigator.clipboard.writeText(code);
        button.textContent = '已复制';
      } catch (error) {
        button.textContent = '复制失败，请选择代码复制';
        console.error('Cannot copy code', error);
      }
    });
  }
  const tocLinks = [...document.querySelectorAll('.documentation-toc a')];
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      for (const link of tocLinks) {
        link.setAttribute('aria-current', String(link.hash === '#' + entry.target.id));
      }
    }
  }, { rootMargin: '-100px 0px -65% 0px' });
  for (const heading of document.querySelectorAll('.documentation-article h2[id],.documentation-article h3[id]')) observer.observe(heading);
})();
