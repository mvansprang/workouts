{
  // Level: buttons, or #l1 / #l2 / #l3 at the end of the link
  const tabs = [...document.querySelectorAll('.tabs button')];
  const has = (e, l) => e.dataset.l.split(' ').includes(l);
  const show = l => {
    if (!tabs.some(t => has(t, l))) return;
    tabs.forEach(t => t.setAttribute('aria-pressed', has(t, l)));
    document.querySelectorAll('.lv').forEach(e => { e.hidden = !has(e, l); });
  };
  const fromLink = () => show(location.hash.slice(1).toLowerCase());
  tabs.forEach(t => t.addEventListener('click', () => {
    const l = t.dataset.l.split(' ')[0];
    show(l);
    try { history.replaceState(null, '', '#' + l); } catch { /* previews may refuse */ }
  }));
  addEventListener('hashchange', fromLink);
  fromLink();

  // Own targets from FTP, threshold pace or CSS, kept on this device only
  const boxes = [...document.querySelectorAll('.me input')], hint = document.getElementById('hint');
  const first = hint && hint.textContent;
  const time = (v, min, max) => {
    const m = v.trim().match(/^(\d{1,2})[:.,](\d{2})$/);
    const s = m && m[2] < 60 ? m[1] * 60 + Number(m[2]) : 0;
    return s >= min && s <= max ? s : null;
  };
  const clock = s => { s = Math.round(s); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
  const kinds = {
    ftp: { read: v => { const n = Number(v); return n >= 50 && n <= 600 ? n : null; }, own: (a, p) => Math.round(a * p / 100), unit: ' W', help: 'Type your FTP as a number between 50 and 600.' },
    pace: { read: v => time(v, 150, 720), own: (a, p) => clock(a / (p / 100)), unit: ' /km', help: 'Type your pace as minutes:seconds, for example 5:30.' },
    css: { read: v => time(v, 55, 240), own: (a, p) => clock(a + Number(p)), unit: ' /100 m', help: 'Type your CSS as minutes:seconds, for example 1:50.' },
  };
  const draw = () => {
    let any = false, help = '';
    for (const box of boxes) {
      const k = kinds[box.dataset.k], a = k.read(box.value);
      any = any || a;
      if (!a && box.value.trim()) help = k.help;
      document.querySelectorAll(`.mine[data-k=${box.dataset.k}]`).forEach(e => {
        e.textContent = a ? e.dataset.p.split(',').map(p => k.own(a, p)).join('–') + k.unit : '';
      });
      try { if (a || !box.value) localStorage.setItem('anchor-' + box.dataset.k, box.value); } catch { /* storage off */ }
    }
    if (hint) hint.textContent = help || (any ? 'Your own targets are shown below. This number stays on this device.' : first);
  };
  for (const box of boxes) {
    try { box.value = localStorage.getItem('anchor-' + box.dataset.k) || ''; } catch { /* storage off */ }
    box.addEventListener('input', draw);
  }
  draw();
}
