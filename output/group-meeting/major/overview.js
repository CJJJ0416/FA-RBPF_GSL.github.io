(() => {
  'use strict';
  const groups = Array.from(document.querySelectorAll('[data-case]'));
  const langLink = document.querySelector('[data-language-switch]');
  const destination = new URL(langLink.href);
  const hashLinks = Array.from(document.querySelectorAll('.toc a'));
  const header = document.querySelector('.site-header');
  const figureState = {};
  function refreshLink() {
    destination.hash = location.hash;
    for (const [kind, choice] of Object.entries(figureState)) {
      if (choice === 'full') destination.searchParams.delete(kind);
      else destination.searchParams.set(kind, choice);
    }
    langLink.href = destination.href;
  }
  function switchLayer(section, value, save) {
    const kind = section.dataset.case;
    const choices = Array.from(section.querySelectorAll('input'));
    const chosen = choices.find(i => i.value === value) || choices.find(i => i.value === 'full');
    chosen.checked = true;
    figureState[kind] = chosen.value;
    for (const view of section.querySelectorAll('[data-view]')) {
      view.hidden = view.dataset.view !== chosen.value;
    }
    if (save) {
      const here = new URL(location.href);
      if (chosen.value === 'full') here.searchParams.delete(kind);
      else here.searchParams.set(kind, chosen.value);
      try { history.replaceState(null, '', here); } catch (_) {}
    }
    refreshLink();
  }
  function restore() {
    // Keep saved links to the retired walkthrough useful.
    const url = new URL(location.href);
    const jump = /^#far(?:-(?:full|plan|result|cost))?$/.test(url.hash);
    if (jump || url.searchParams.has('far')) {
      url.searchParams.delete('far');
      url.searchParams.delete('cost');
      if (jump) url.hash = 'alert';
      try { history.replaceState(history.state, '', url); } catch (_) {}
    }
    for (const section of groups) switchLayer(section, url.searchParams.get(section.dataset.case), false);
    if (jump) requestAnimationFrame(() => document.getElementById('alert').scrollIntoView({behavior:'instant'}));
  }
  for (const section of groups) {
    const controls = section.querySelector('.layers');
    const fallback = section.querySelector('[data-fallback]');
    if (fallback) fallback.hidden = true;
    controls.hidden = false;
    controls.addEventListener('change', e => switchLayer(section, e.target.value, true));
  }
  restore();
  window.addEventListener('popstate', restore);
  window.addEventListener('hashchange', refreshLink);
  const targets = hashLinks.map(link => document.querySelector(link.hash));
  function currentSection() {
    const top = header.getBoundingClientRect().bottom + 50;
    let pick = 0;
    for (let i = 0; i < targets.length; ++i) {
      if (targets[i].getBoundingClientRect().top <= top) pick = i;
    }
    hashLinks.forEach((link, i) => {
      if (i === pick) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }
  const setOffset = () => {
    const height = getComputedStyle(header).position === 'sticky' ? header.offsetHeight : 0;
    document.documentElement.style.setProperty('--offset', (height + 20) + 'px');
    currentSection();
  };
  if ('ResizeObserver' in window) new ResizeObserver(setOffset).observe(header);
  setOffset();
  let scheduled = false;
  window.addEventListener('scroll', () => {
    if (!scheduled) {
      scheduled = true;
      requestAnimationFrame(() => { currentSection(); scheduled = false; });
    }
  }, {passive:true});
  let wasOpen;
  const targetsBox = document.querySelector('details.detail');
  window.addEventListener('beforeprint', () => { wasOpen = targetsBox.open; targetsBox.open = true; });
  window.addEventListener('afterprint', () => { targetsBox.open = wasOpen; });
})();
