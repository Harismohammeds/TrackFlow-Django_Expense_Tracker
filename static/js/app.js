(() => {
  const read = id => { const el = document.getElementById(id); return el ? JSON.parse(el.textContent) : null; };
  const inr = n => '₹' + Number(n).toLocaleString('en-IN');
  const v = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  function draw() {
    if (!window.Chart) return;
    Chart.defaults.font.family = 'Figtree, sans-serif'; Chart.defaults.color = v('--soft');
    const ring = read('ring-data'), rc = document.getElementById('ring');
    if (ring && rc) { Chart.getChart(rc)?.destroy();
      new Chart(rc, { type: 'doughnut', data: { labels: ring.labels, datasets: [{ data: ring.data,
        backgroundColor: ring.colors, borderWidth: 0, spacing: 3, hoverOffset: 6 }] },
        options: { cutout: '74%', plugins: { legend: { display: false }, tooltip: { callbacks: { label: x => ` ${x.label}: ${inr(x.parsed)}` } } } } }); }
    const tr = read('trend-data'), tc = document.getElementById('trend');
    if (tr && tc) { Chart.getChart(tc)?.destroy();
      new Chart(tc, { type: 'bar', data: { labels: tr.labels, datasets: [{ data: tr.data, borderRadius: 8,
        backgroundColor: tr.data.map((_, i) => i === tr.data.length - 1 ? v('--hi') : v('--bar')) }] },
        options: { maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { callbacks: { label: x => ` ${inr(x.parsed.y)}` } } },
        scales: { y: { beginAtZero: true, grid: { color: v('--grid') }, border: { display: false }, ticks: { callback: inr } }, x: { grid: { display: false } } } } }); }
  }
  draw();
  const t = document.getElementById('theme');
  if (t) t.addEventListener('click', () => {
    const d = document.documentElement, n = d.dataset.theme === 'light' ? 'dark' : 'light';
    d.dataset.theme = n; try { localStorage.setItem('tf-theme', n); } catch (e) {} draw();
  });
  document.querySelectorAll('.toast').forEach(el => setTimeout(() => el.classList.add('gone'), 4200));
  const dlg = document.getElementById('confirm');
  document.querySelectorAll('a[data-delete]').forEach(a => a.addEventListener('click', e => {
    if (!dlg || !dlg.showModal) return;
    e.preventDefault(); dlg.querySelector('form').action = a.href;
    dlg.querySelector('[data-what]').textContent = a.dataset.delete; dlg.showModal();
  }));
})();
