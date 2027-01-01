/* ═══════════════════════════════════════════
   DASHBOARD JAVASCRIPT — Charts
═══════════════════════════════════════════ */

window.addEventListener('DOMContentLoaded', () => {

  // ── Color helpers
  const gold    = '#F5A623';
  const teal    = '#2DD4BF';
  const danger  = '#FF6B6B';
  const success = '#4ADE80';
  const muted   = 'rgba(139,143,168,0.15)';

  // ── Chart default style
  Chart.defaults.color           = '#8B8FA8';
  Chart.defaults.font.family     = "'Sora', sans-serif";
  Chart.defaults.font.size       = 12;
  Chart.defaults.plugins.legend.labels.usePointStyle = true;

  // ════════════════════════════════
  //  MAIN CHART — Actual vs Predicted
  // ════════════════════════════════
  const mainCtx = document.getElementById('mainChart');
  if (mainCtx) {
    new Chart(mainCtx, {
      type: 'line',
      data: {
        labels: chartLabels.length ? chartLabels : ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],
        datasets: [
          {
            label: 'Actual Meals',
            data: chartActual.length ? chartActual : [180,195,210,188,220,205,215],
            borderColor: gold,
            backgroundColor: 'rgba(245,166,35,0.08)',
            borderWidth: 2.5,
            pointBackgroundColor: gold,
            pointRadius: 5,
            pointHoverRadius: 7,
            tension: 0.4,
            fill: true,
          },
          {
            label: 'Predicted Meals',
            data: chartPredicted.length ? chartPredicted : [175,200,205,192,218,200,220],
            borderColor: teal,
            backgroundColor: 'rgba(45,212,191,0.06)',
            borderWidth: 2.5,
            pointBackgroundColor: teal,
            pointRadius: 5,
            pointHoverRadius: 7,
            tension: 0.4,
            borderDash: [6, 3],
            fill: true,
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
            titleFont: { weight: '600' },
          }
        },
        scales: {
          x: {
            grid: { color: muted },
            ticks: { color: '#555870' }
          },
          y: {
            grid: { color: muted },
            ticks: { color: '#555870' },
            beginAtZero: false,
          }
        }
      }
    });
  }

  // ════════════════════════════════
  //  ATTENDANCE DONUT CHART
  // ════════════════════════════════
  const attCtx = document.getElementById('attendanceChart');
  if (attCtx) {
    const present = presentToday || 0;
    const absent  = (totalStudents - presentToday) || 0;

    new Chart(attCtx, {
      type: 'doughnut',
      data: {
        labels: ['Present', 'Absent'],
        datasets: [{
          data: present + absent > 0 ? [present, absent] : [1, 0],
          backgroundColor: [
            'rgba(245,166,35,0.85)',
            'rgba(255,107,107,0.4)',
          ],
          borderColor: ['#F5A623', '#FF6B6B'],
          borderWidth: 2,
          hoverOffset: 6,
        }]
      },
      options: {
        responsive: true,
        cutout: '72%',
        plugins: {
          legend: { position: 'bottom' },
          tooltip: {
            backgroundColor: '#21242F',
            borderColor: 'rgba(255,255,255,0.07)',
            borderWidth: 1,
            padding: 10,
          }
        }
      }
    });
  }

});