/* ═══════════════════════════════════════════
   PREDICTION PAGE JAVASCRIPT
═══════════════════════════════════════════ */

window.addEventListener('DOMContentLoaded', () => {

  const ctx = document.getElementById('weekChart');
  if (!ctx) return;

  Chart.defaults.color       = '#8B8FA8';
  Chart.defaults.font.family = "'Sora', sans-serif";
  Chart.defaults.font.size   = 12;
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) Chart.defaults.animation = false;

  // Same colours as the cooking list: breakfast gold, lunch teal, dinner green
  const colors = ['#F5A623', '#2DD4BF', '#4ADE80'];

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: weekData.map(d => d.day.substring(0, 3)),
      datasets: weekData[0].meals.map(([meal], i) => ({
        label: meal,
        data: weekData.map(d => d.meals[i][1]),
        backgroundColor: colors[i],
        borderRadius: 4,
      }))
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { position: 'top', labels: { usePointStyle: true, boxHeight: 8 } },
        tooltip: { backgroundColor: '#21242F', padding: 12 }
      },
      scales: {
        y: { beginAtZero: true, grid: { color: 'rgba(139,143,168,0.15)' } },
        x: { grid: { display: false } }
      }
    }
  });

});
