/* ═══════════════════════════════════════════
   ATTENDANCE PAGE JAVASCRIPT
═══════════════════════════════════════════ */

// ── Record Modal
function openRecordModal() {
  document.getElementById('recordModal').classList.add('open');
  document.getElementById('recordModalOverlay').classList.add('show');
}
function closeRecordModal() {
  document.getElementById('recordModal').classList.remove('open');
  document.getElementById('recordModalOverlay').classList.remove('show');
}

// ── Meal filter
function filterByMeal() {
  const meal = document.getElementById('mealFilter').value.toLowerCase();
  const rows = document.querySelectorAll('.att-row');
  rows.forEach(row => {
    const rowMeal = row.dataset.meal.toLowerCase();
    row.style.display = (!meal || rowMeal === meal) ? '' : 'none';
  });
}

// ── Escape key closes modal
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') closeRecordModal();
});