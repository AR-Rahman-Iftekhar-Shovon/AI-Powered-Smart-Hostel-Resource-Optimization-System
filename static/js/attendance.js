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

// ── Search and meal filter
function filterRecords() {
  const meal   = document.getElementById('mealFilter').value;
  const search = document.getElementById('attSearch').value.trim().toLowerCase();
  let visible  = 0;

  document.querySelectorAll('.att-row').forEach(row => {
    const match = (!meal || row.dataset.meal === meal) && row.dataset.search.includes(search);
    row.style.display = match ? '' : 'none';
    if (match) visible++;
  });

  document.getElementById('attCount').textContent = `${visible} Records`;
  document.getElementById('attNone').hidden = visible > 0 || !document.querySelector('.att-row');
}

// ── Escape key closes modal
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') closeRecordModal();
});