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
    const choices = Array.from(section.querySelectorAll('.layers input[type="radio"]'));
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
  // FAR, Eq. (17). Only the distance weight changes in this fixed example.
  const costs = document.querySelector('#far-cost');
  const output = document.querySelector('[data-far-message]');
  const options = Array.from(document.querySelectorAll('[data-point]'), row => ({
    row, name:row.dataset.point, ei:Number(row.dataset.ei),
    distance:Number(row.dataset.distance), leg:Number(row.dataset.leg),
    score:row.querySelector('[data-score]'),
    trace:document.querySelector('[data-pick="'+row.dataset.point+'"]'),
  }));
  const maxEI = Math.max(...options.map(p => p.ei));
  const maxLength = Math.max(...options.map(p => p.distance));
  function rescore(percent, save) {
    const lambda = percent / 100;
    let winner, best = -Infinity;
    for (const p of options) {
      const score = (1 - lambda) * p.ei / maxEI + lambda * (1 - p.distance / maxLength);
      if (score > best) { best = score; winner = p; }
      p.score.textContent = score.toFixed(3);
    }
    for (const p of options) {
      if (p === winner) p.row.setAttribute('aria-current', 'true');
      else p.row.removeAttribute('aria-current');
      p.trace.toggleAttribute('hidden', p !== winner);
    }
    const text = output.dataset.farMessage.replace('{v}', winner.name)
      .replace('{l}', winner.leg.toFixed(2)).replace('{d}', winner.distance.toFixed(2));
    if (output.textContent !== text) output.textContent = text;
    costs.value = String(percent);
    costs.setAttribute('aria-valuetext', percent + '%');
    document.querySelector('[data-far-percent]').textContent = percent + '%';
    const here = new URL(location.href);
    for (const url of [here, destination]) {
      if (percent === 50) url.searchParams.delete('cost');
      else url.searchParams.set('cost', percent);
    }
    if (save) {
      try { history.replaceState(null, '', here); } catch (_) {}
    }
    refreshLink();
  }
  document.querySelector('.far-control').hidden = false;
  document.querySelector('[data-far-hint]').hidden = false;
  costs.addEventListener('input', () => rescore(Number(costs.value), true));
  document.querySelector('[data-far-reset]').addEventListener('click', () => rescore(50, true));

  function restore() {
    const params = new URL(location.href).searchParams;
    for (const section of groups) switchLayer(section, params.get(section.dataset.case), false);
    const raw = params.get('cost');
    const percent = raw && /^\d{1,3}$/.test(raw) && Number(raw) <= 100 ? Number(raw) : 50;
    rescore(percent, false);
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
