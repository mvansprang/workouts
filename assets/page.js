{
  // Level: buttons, or #l1 / #l2 / #l3 at the end of the link
  const tabs = [...document.querySelectorAll('.tabs button')];
  const show = l => {
    if (!tabs.some(t => t.dataset.l === l)) return;
    tabs.forEach(t => t.setAttribute('aria-pressed', t.dataset.l === l));
    document.querySelectorAll('.lv').forEach(e => { e.hidden = e.dataset.l !== l; });
  };
  const fromLink = () => show(location.hash.slice(1).toLowerCase());
  tabs.forEach(t => t.addEventListener('click', () => {
    show(t.dataset.l);
    try { history.replaceState(null, '', '#' + t.dataset.l); } catch { /* previews may refuse */ }
  }));
  addEventListener('hashchange', fromLink);
  fromLink();

  // Own targets from FTP or threshold pace, kept on this device only
  const box = document.getElementById('anchor'), hint = document.getElementById('hint');
  const run = box.dataset.k === 'pace', first = hint.textContent;
  const read = v => {
    if (!run) { const n = Number(v); return n >= 50 && n <= 600 ? n : null; }
    const m = v.trim().match(/^(\d{1,2})[:.,](\d{2})$/);
    const s = m && m[2] < 60 ? m[1] * 60 + Number(m[2]) : 0;
    return s >= 150 && s <= 720 ? s : null;
  };
  const pace = s => { s = Math.round(s); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
  const draw = () => {
    const a = read(box.value);
    document.querySelectorAll('.mine').forEach(e => {
      const v = e.dataset.p.split(',').map(p => run ? pace(a / (p / 100)) : Math.round(a * p / 100));
      e.textContent = a ? v.join('–') + (run ? ' /km' : ' W') : '';
    });
    hint.textContent = a ? 'Your own targets are shown below. This number stays on this device.'
      : box.value.trim() ? (run ? 'Type your pace as minutes:seconds, for example 5:30.' : 'Type your FTP as a number between 50 and 600.') : first;
    try { if (a || !box.value) localStorage.setItem('anchor-' + box.dataset.k, box.value); } catch { /* storage off */ }
  };
  try { box.value = localStorage.getItem('anchor-' + box.dataset.k) || ''; } catch { /* storage off */ }
  box.addEventListener('input', draw);
  draw();
}
