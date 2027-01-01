/* ═══════════════════════════════════════════
   PREDICTION PAGE JAVASCRIPT
═══════════════════════════════════════════ */

window.addEventListener('DOMContentLoaded', () => {

  if (!weekData || weekData.length === 0) return;

  const labels      = weekData.map(d => d.day.substring(0, 3));
  const predictions = weekData.map(d => d.prediction);
  const foodKg      = weekData.map(d => d.food_kg);
  const colors      = weekData.map(d =>
    d.is_weekend ? 'rgba(255,107,107,0.8)' : 'rgba(245,166,35,0.85)'
  );
  const borderColors = weekData.map(d =>
    d.is_weekend ? '#FF6B6B' : '#F5A623'
  );

  const ctx = document.getElementById('weekChart');
  if (!ctx) return;

  Chart.defaults.color       = '#8B8FA8';
  Chart.defaults.font.family = "'Sora', sans-serif";
  Chart.defaults.font.size   = 12;

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [
        {
          label: 'Predicted Students',
          data: predictions,
          backgroundColor: colors,
          borderColor: borderColors,
          borderWidth: 2,
          borderRadius: 8,
          borderSkipped: false,
          yAxisID: 'y',
        },
        {
          label: 'Food Required (kg)',
          data: foodKg,
          type: 'line',
          borderColor: '#2DD4BF',
          backgroundColor: 'rgba(45,212,191,0.08)',
          borderWidth: 2.5,
          pointBackgroundColor: '#2DD4BF',
          pointRadius: 5,
          tension: 0.4,
          fill: true,
          yAxisID: 'y2',
        }
      ]
    },
    options: {
      responsive: true,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { position: 'top' },
        tooltip: {
          backgroundColor: '#21242F',
          borderColor: 'rgba(255,255,255,0.07)',
          borderWidth: 1,
          padding: 12,
        }
      },
      scales: {
        y: {
          position: 'left',
          grid: { color: 'rgba(139,143,168,0.1)' },
          ticks: { color: '#555870' },
          title: { display: true, text: 'Students', color: '#555870' },
        },
        y2: {
          position: 'right',
          grid: { drawOnChartArea: false },
          ticks: { color: '#2DD4BF' },
          title: { display: true, text: 'Food (kg)', color: '#2DD4BF' },
        },
        x: {
          grid: { color: 'rgba(139,143,168,0.1)' },
          ticks: { color: '#555870' },
        }
      }
    }
  });

});