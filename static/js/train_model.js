/* ═══════════════════════════════════════════
   TRAIN MODEL PAGE JAVASCRIPT
═══════════════════════════════════════════ */

document.getElementById('trainForm').addEventListener('submit', function () {
  const btnText   = document.getElementById('trainBtnText');
  const btnLoader = document.getElementById('trainBtnLoader');
  const trainBtn  = document.getElementById('trainBtn');

  btnText.style.display   = 'none';
  btnLoader.style.display = 'inline-flex';
  trainBtn.disabled       = true;
  trainBtn.style.opacity  = '0.8';
});