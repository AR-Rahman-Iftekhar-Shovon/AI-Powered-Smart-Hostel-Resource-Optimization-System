/* ═══════════════════════════════════════════
   RECORD A MEAL PAGE JAVASCRIPT
═══════════════════════════════════════════ */
const mealForm = document.getElementById('mealForm');

if (mealForm) {
  const rows = [...mealForm.querySelectorAll('.tick')];
  const boxes = rows.map((row) => row.querySelector('[type=checkbox]'));
  const search = document.getElementById('studentSearch');
  let changed = false;

  const showCount = () => {
    document.getElementById('tickCount').textContent = boxes.filter((box) => box.checked).length;
  };

  const setShown = (checked) => {
    rows.forEach((row, i) => { if (!row.hidden) boxes[i].checked = checked; });
    changed = true;
    showCount();
  };

  document.getElementById('tickAll').addEventListener('click', () => setShown(true));
  document.getElementById('untickAll').addEventListener('click', () => setShown(false));
  mealForm.addEventListener('change', () => { changed = true; showCount(); });

  search.addEventListener('input', () => {
    const text = search.value.trim().toLowerCase();
    rows.forEach((row) => { row.hidden = !row.dataset.search.includes(text); });
    document.getElementById('noMatch').hidden = rows.some((row) => !row.hidden);
  });

  // Ask before leaving with unsaved ticks
  window.addEventListener('beforeunload', (e) => { if (changed) e.preventDefault(); });
  mealForm.addEventListener('submit', () => {
    changed = false;
    const button = mealForm.querySelector('[type=submit]');
    button.disabled = true;
    button.textContent = 'Saving…';
  });

  // The browser may restore ticks after the Back button
  window.addEventListener('pageshow', showCount);
}
