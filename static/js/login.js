/* ═══════════════════════════════════════════
   LOGIN PAGE JAVASCRIPT
═══════════════════════════════════════════ */

// ── Password show/hide toggle
function togglePassword() {
  const input   = document.getElementById('passwordInput');
  const eyeIcon = document.getElementById('eyeIcon');
  if (input.type === 'password') {
    input.type        = 'text';
    eyeIcon.className = 'bi bi-eye-slash';
  } else {
    input.type        = 'password';
    eyeIcon.className = 'bi bi-eye';
  }
}

// ── Login button loading state
document.getElementById('loginForm').addEventListener('submit', function () {
  const btnText   = document.getElementById('btnText');
  const btnLoader = document.getElementById('btnLoader');
  const loginBtn  = document.getElementById('loginBtn');

  btnText.style.display   = 'none';
  btnLoader.style.display = 'flex';
  loginBtn.disabled       = true;
});

window.addEventListener('DOMContentLoaded', () => {
  // Trigger scroll animations manually (page is fully visible)
  setTimeout(() => {
    document.querySelectorAll(
      '.anim-fade-up, .anim-fade-down, .anim-fade-left, .anim-fade-right, .anim-zoom-in'
    ).forEach(el => el.classList.add('animated'));
  }, 100);

  // Auto-dismiss flash
  setTimeout(() => {
    const fc = document.getElementById('flashContainer');
    if (fc) {
      fc.style.transition = 'opacity 0.5s';
      fc.style.opacity    = '0';
      setTimeout(() => fc.remove(), 500);
    }
  }, 4500);
});