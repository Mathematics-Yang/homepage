(() => {
  'use strict';

  const root = document.documentElement;
  const byId = id => document.getElementById(id);
  const text = (zh, en) => root.lang === 'en' ? en : zh;
  const menu = byId('menu');
  const nav = byId('navigation');
  const links = [...nav.querySelectorAll('a')];
  const sections = links.map(link => byId(link.hash.slice(1)));
  const theme = byId('theme');
  const systemTheme = matchMedia('(prefers-color-scheme: dark)');

  const languageButtons = byId('language').querySelectorAll('button');

  function syncLanguage() {
    const lang = text('zh', 'en');
    languageButtons.forEach(button => {
      button.setAttribute('aria-pressed', String(root.lang === button.lang));
    });
    document.querySelectorAll('[data-label-zh]').forEach(el => {
      const label = el.getAttribute('data-label-' + lang);
      el.setAttribute('aria-label', label);
      if (el.matches('a, button')) el.title = label;
    });
    document.querySelectorAll('[data-alt-zh]').forEach(img => {
      img.alt = img.getAttribute('data-alt-' + lang);
    });
    const university = byId('university').querySelector('[data-locale="' + lang + '"]');
    document.title = byId('profile-name').textContent.trim() + ' · ' + university.textContent;
  }

  function syncTheme() {
    const selected = root.dataset.theme;
    const dark = selected === 'dark' || (selected === 'auto' && systemTheme.matches);
    root.classList.toggle('dark', dark);
    theme.setAttribute('aria-pressed', String(dark));
  }

  function changeLanguage(language) {
    if (language === root.lang) return;
    // Keep the same paper or project in view as the translated text reflows.
    const items = document.querySelectorAll('main h2, .updates li, .paper, .timeline li, #github, .project, .personal');
    const anchor = scrollY > 80 && [...items].find(item => item.getBoundingClientRect().bottom > 100);
    const top = anchor && anchor.getBoundingClientRect().top;
    root.lang = language;
    syncLanguage();
    if (anchor) {
      window.scrollBy({ top: anchor.getBoundingClientRect().top - top, behavior: 'instant' });
    }
    updateNavigation();
  }

  languageButtons.forEach(button => {
    button.addEventListener('click', () => changeLanguage(button.lang));
  });
  theme.addEventListener('click', () => {
    root.dataset.theme = root.classList.contains('dark') ? 'light' : 'dark';
    try { localStorage.setItem('theme', root.dataset.theme); } catch { /* Storage may be disabled. */ }
    syncTheme();
  });
  systemTheme.addEventListener('change', syncTheme);

  function setMenu(open) {
    menu.setAttribute('aria-expanded', String(open));
    nav.classList.toggle('open', open);
  }
  menu.addEventListener('click', () => {
    const open = !nav.classList.contains('open');
    setMenu(open);
    if (open) nav.querySelector('[aria-current]').focus({ preventScroll: true });
  });
  document.addEventListener('click', event => {
    if (!menu.contains(event.target)) setMenu(false);
  });
  document.addEventListener('focusin', event => {
    if (!event.target.closest('.masthead')) setMenu(false);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && nav.classList.contains('open')) {
      setMenu(false);
      menu.focus();
    }
  });
  matchMedia('(max-width: 840px)').addEventListener('change', () => setMenu(false));

  // The last, shorter section may never reach the header.
  function updateNavigation() {
    const atEnd = scrollY > 0 && Math.ceil(scrollY + innerHeight) >= root.scrollHeight - 2;
    let active = 0;
    sections.forEach((section, index) => {
      if (section.getBoundingClientRect().top <= 128) active = index;
    });
    if (atEnd) {
      const selected = links.findIndex(link => link.hash === location.hash);
      active = selected >= 0 && sections[selected].getBoundingClientRect().top >= 80
        ? selected : sections.length - 1;
    }
    links.forEach((link, index) => {
      if (index === active) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
    root.classList.toggle('scrolled', scrollY > 20);
  }
  let scheduled = false;
  function scheduleNavigation() {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => {
      updateNavigation();
      scheduled = false;
    });
  }
  window.addEventListener('scroll', scheduleNavigation, { passive: true });
  window.addEventListener('resize', scheduleNavigation);
  window.addEventListener('hashchange', scheduleNavigation);
  window.addEventListener('load', updateNavigation);
  document.querySelectorAll('details').forEach(panel => {
    panel.addEventListener('toggle', scheduleNavigation);
  });
  document.querySelectorAll('.disclosure').forEach(button => {
    const target = byId(button.getAttribute('aria-controls'));
    target.hidden = true;
    button.addEventListener('click', () => {
      const top = button.getBoundingClientRect().top;
      target.hidden = !target.hidden;
      button.setAttribute('aria-expanded', String(!target.hidden));
      // Keep the button in reach when collapsing the additional project rows.
      if (target.hidden && button.getBoundingClientRect().top < 84) {
        window.scrollBy({ top: button.getBoundingClientRect().top - top, behavior: 'instant' });
      }
      updateNavigation();
    });
  });

  // The complete curve is readable without JS. Enhance it with range and point selection.
  const graph = byId('star-graph');
  if (graph) {
    const history = JSON.parse(graph.dataset.history);
    const marker = graph.querySelector('.star-marker');
    const tip = graph.querySelector('.star-tip');
    const ranges = [...document.querySelectorAll('.ranges button')];
    const dates = [...document.querySelectorAll('.axis-x time')];
    const formatMonth = new Intl.DateTimeFormat('en', {
      month: 'short', year: 'numeric', timeZone: 'UTC'
    });
    let points = history;
    let index = history.length - 1;

    function dateLabel(date) {
      return text(date.replace('-', '.'), formatMonth.format(new Date(date + '-01T00:00:00Z')));
    }

    function selectPoint(next, inspect = true) {
      index = Math.min(points.length - 1, Math.max(0, next));
      const { x, y, month, stars } = points[index];
      marker.style.left = x + '%';
      marker.style.top = y + '%';
      const value = dateLabel(month) + ' · ' + stars + text(' 个 Star', stars === 1 ? ' star' : ' stars');
      graph.setAttribute('aria-valuenow', index);
      graph.setAttribute('aria-valuetext', value);
      tip.hidden = !inspect;
      if (inspect) {
        tip.textContent = value;
        const half = Math.ceil(tip.offsetWidth / 2);
        tip.style.left = 'clamp(' + half + 'px, ' + x + '%, calc(100% - ' + half + 'px))';
        tip.style.top = y + '%';
        tip.classList.toggle('below', y < 35);
      }
    }

    function resetPoint() {
      selectPoint(points.length - 1, false);
    }

    function setRange(size) {
      const subset = size ? history.slice(-size) : history;
      points = subset.map((point, i) => ({ ...point, x: 100 * i / (subset.length - 1) }));
      const line = points.map(p => p.x + ',' + p.y).join(' ');
      graph.querySelector('polygon').setAttribute('points', '0,100 ' + line + ' 100,100');
      graph.querySelector('polyline').setAttribute('points', line);
      graph.setAttribute('aria-valuemax', points.length - 1);
      dates.forEach((label, i) => {
        const point = points[Math.floor(i * (points.length - 1) / (dates.length - 1))];
        label.dateTime = point.month;
        if (i === 1) label.style.setProperty('--middle', point.x + '%');
        label.querySelector('[data-locale="zh"]').textContent = point.month.replace('-', '.');
        label.querySelector('[data-locale="en"]').textContent =
          formatMonth.format(new Date(point.month + '-01T00:00:00Z'));
      });
      ranges.forEach(button => {
        button.setAttribute('aria-pressed', String(Number(button.dataset.months) === size));
      });
      resetPoint();
    }

    ranges.forEach(button => {
      button.addEventListener('click', () => setRange(Number(button.dataset.months)));
    });
    graph.tabIndex = 0;
    graph.setAttribute('role', 'slider');
    graph.setAttribute('aria-valuemin', '0');
    graph.setAttribute('aria-valuemax', points.length - 1);
    graph.addEventListener('keydown', event => {
      const next = {
        Home: 0, End: points.length - 1, ArrowLeft: index - 1, ArrowRight: index + 1,
        ArrowUp: index + 1, ArrowDown: index - 1
      }[event.key];
      if (next === undefined) return;
      event.preventDefault();
      selectPoint(next);
    });
    graph.addEventListener('focus', () => selectPoint(index));
    graph.addEventListener('blur', resetPoint);
    graph.addEventListener('pointerleave', event => {
      if (event.pointerType === 'mouse') resetPoint();
    });
    for (const type of ['pointermove', 'pointerdown']) {
      graph.addEventListener(type, event => {
        const rect = graph.getBoundingClientRect();
        const ratio = (event.clientX - rect.left) / rect.width;
        selectPoint(Math.round(ratio * (points.length - 1)));
      });
    }
    byId('language').addEventListener('click', resetPoint);
    resetPoint();
  }

  let toastTimer;
  const toast = byId('toast');
  function notify(message) {
    clearTimeout(toastTimer);
    toast.textContent = message;
    toast.classList.add('visible');
    toastTimer = setTimeout(() => toast.classList.remove('visible'), 2200);
  }
  async function copy(value, success) {
    try {
      await navigator.clipboard.writeText(value);
    } catch {
      // Some local HTTP previews have no Clipboard API.
      const previous = document.activeElement;
      const area = document.createElement('textarea');
      area.className = 'sr-only';
      area.value = value;
      document.body.appendChild(area);
      area.select();
      let copied = false;
      try { copied = document.execCommand('copy'); } catch { /* Manual fallback below. */ }
      area.remove();
      previous.focus({ preventScroll: true });
      if (!copied) {
        window.prompt(text('请复制以下内容', 'Copy the following text'), value);
        return;
      }
    }
    notify(success);
  }
  document.querySelectorAll('[data-copy]').forEach(button => {
    button.addEventListener('click', () => {
      if (button.dataset.copy === 'email') {
        copy(button.previousElementSibling.textContent.trim(), text('邮箱已复制', 'Email address copied'));
      } else {
        const citation = byId(button.getAttribute('aria-controls'));
        copy(citation.textContent, text('已复制 BibTeX 引用', 'BibTeX copied'));
      }
    });
  });

  const viewer = byId('viewer');
  const image = viewer.querySelector('img');
  const caption = viewer.querySelector('figcaption span');
  const original = viewer.querySelector('figcaption a');
  document.querySelectorAll('[data-view]').forEach(trigger => {
    trigger.addEventListener('click', event => {
      if (!viewer.showModal || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      const wallpaper = trigger.dataset.view === 'wallpaper';
      viewer.classList.toggle('wallpaper', wallpaper);
      image.alt = wallpaper ? text('个人壁纸', 'Personal wallpaper') : trigger.querySelector('img').alt;
      image.src = trigger.href;
      original.href = trigger.href;
      caption.textContent = image.alt;
      viewer.showModal();
      root.classList.add('viewing');
    });
  });
  viewer.querySelector('button').addEventListener('click', () => viewer.close());
  viewer.addEventListener('click', event => {
    if (event.target === viewer || event.target === image) viewer.close();
  });
  viewer.addEventListener('close', () => {
    root.classList.remove('viewing');
    image.removeAttribute('src');
  });

  syncTheme();
  syncLanguage();
  root.classList.remove('no-js');
  updateNavigation();
})();
