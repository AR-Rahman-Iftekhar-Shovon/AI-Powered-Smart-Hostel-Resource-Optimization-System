/* ═══════════════════════════════════════════
   REPORTS PAGE JAVASCRIPT
═══════════════════════════════════════════ */

// ── Tab switching
function showTab(tabId, btn) {
  document.querySelectorAll('.tab-content').forEach(t => t.style.display = 'none');
  document.querySelectorAll('.report-tab').forEach(b => b.classList.remove('active'));
  document.getElementById(tabId).style.display = 'block';
  btn.classList.add('active');
  document.getElementById('reportFind').hidden = tabId === 'meal-tab';  // it has no students
}

// ── Pages and one search for the three student tables
const studentTables = [...document.querySelectorAll('.tab-content table')]
  .filter(table => table.querySelector('[data-search]'))
  .map(addPager);

document.getElementById('studentSearch').addEventListener('input', (e) => {
  const search = e.target.value.trim().toLowerCase();
  studentTables.forEach(show => show(row => row.dataset.search.includes(search)));
});

window.addEventListener('DOMContentLoaded', () => {

  useThemeInCharts();
  Chart.defaults.font.family = "'Sora', sans-serif";
  Chart.defaults.font.size   = 12;

  if (matchMedia('(prefers-reduced-motion: reduce)').matches) Chart.defaults.animation = false;

  const muted = 'rgba(139,143,168,0.1)';

  // ── Attendance Summary Bar Chart (Top 10)
  const attCtx = document.getElementById('attendanceSummaryChart');
  if (attCtx && attendanceSummaryData.length > 0) {
    const top10    = [...attendanceSummaryData]
      .sort((a, b) => b.meals_present - a.meals_present)
      .slice(0, 10);
    const labels   = top10.map(r => r.name.split(' ')[0]);
    const present  = top10.map(r => r.meals_present);
    const absent   = top10.map(r => r.meals_absent);

    new Chart(attCtx, {
      type: 'bar',
      data: {
        labels,
        datasets: [
          {
            label: 'Present',
            data: present,
            backgroundColor: 'rgba(245,166,35,0.75)',
            borderColor: '#F5A623',
            borderWidth: 1.5,
            borderRadius: 6,
          },
          {
            label: 'Absent',
            data: absent,
            backgroundColor: 'rgba(255,107,107,0.5)',
            borderColor: '#FF6B6B',
            borderWidth: 1.5,
            borderRadius: 6,
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: 'top' },
          tooltip: {
            backgroundColor: '#21242F',
            borderColor: 'rgba(255,255,255,0.07)',
            borderWidth: 1,
            padding: 10,
          }
        },
        scales: {
          x: { grid: { color: muted } },
          y: { grid: { color: muted }, stacked: false }
        }
      }
    });
  }

  // ── Meal-wise Chart
  const mealCtx = document.getElementById('mealChart');
  if (mealCtx && mealWiseData.length > 0) {
    const labels  = mealWiseData.map(r => r.meal_type);
    const present = mealWiseData.map(r => r.total_present);
    const pct     = mealWiseData.map(r => parseFloat(r.attendance_percentage).toFixed(1));

    const wide    = innerWidth > 600;  // on a phone the legend names the axes

    new Chart(mealCtx, {
      type: 'bar',
      data: {
        labels,
        datasets: [
          {
            label: 'Meals eaten',
            data: present,
            backgroundColor: [
              'rgba(251,191,36,0.75)',
              'rgba(245,166,35,0.75)',
              'rgba(167,139,250,0.75)',
            ],
            borderColor: ['#FBBF24', '#F5A623', '#a78bfa'],
            borderWidth: 2,
            borderRadius: 8,
            yAxisID: 'y',
          },
          {
            label: 'Attendance %',
            data: pct,
            type: 'line',
            borderColor: '#2DD4BF',
            backgroundColor: 'rgba(45,212,191,0.06)',
            borderWidth: 2.5,
            pointBackgroundColor: '#2DD4BF',
            pointRadius: 6,
            tension: 0.4,
            fill: true,
            yAxisID: 'y2',
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: 'top' },
          tooltip: {
            backgroundColor: '#21242F',
            borderColor: 'rgba(255,255,255,0.07)',
            borderWidth: 1,
            padding: 10,
          }
        },
        scales: {
          y:  { position: 'left',  grid: { color: muted }, title: { display: wide, text: 'Meals eaten' } },
          y2: { position: 'right', grid: { drawOnChartArea: false }, title: { display: wide, text: 'Attendance %' } },
          x:  { grid: { color: muted }, ticks: { autoSkip: false, maxRotation: 0, font: { size: wide ? 12 : 11 } } }
        }
      }
    });
  }

});