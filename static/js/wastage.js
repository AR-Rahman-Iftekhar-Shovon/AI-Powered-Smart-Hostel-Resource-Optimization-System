/* ═══════════════════════════════════════════
   FOOD WASTAGE PAGE JAVASCRIPT
═══════════════════════════════════════════ */
const wasteForm = document.getElementById('wasteForm');

if (wasteForm) {
  const { cooked, left } = wasteForm.elements;
  // The browser shows this message at the field before anything is sent
  wasteForm.addEventListener('input', () => {
    const tooMuch = cooked.value && Number(left.value) > Number(cooked.value);
    left.setCustomValidity(tooMuch ? 'This cannot be more than the food cooked.' : '');
  });
}
