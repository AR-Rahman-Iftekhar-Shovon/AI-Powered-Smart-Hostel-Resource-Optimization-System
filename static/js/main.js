/* ═══════════════════════════════════════════
   SMART HOSTEL AI — MAIN JAVASCRIPT
   Author: AR Rahman Iftekhar Shovon
═══════════════════════════════════════════ */

// ── Theme Toggle
const root = document.documentElement;
const savedTheme = localStorage.getItem('theme') || 'dark';
root.setAttribute('data-theme', savedTheme);
updateThemeIcon(savedTheme);

function toggleTheme() {
  const current = root.getAttribute('data-theme');
  const next = current === 'dark' ? 'light' : 'dark';
  root.setAttribute('data-theme', next);
  localStorage.setItem('theme', next);
  updateThemeIcon(next);
}

function updateThemeIcon(theme) {
  const icon = document.getElementById('themeIcon');
  if (icon) icon.className = theme === 'dark' ? 'bi bi-sun' : 'bi bi-moon-stars';
}

// ── Sidebar Toggle (mobile)
function toggleSidebar() {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebarOverlay');
  sidebar.classList.toggle('open');
  overlay.classList.toggle('show');
}

window.addEventListener('DOMContentLoaded', () => {

  // ── Auto-dismiss flash messages
  setTimeout(() => {
    const fc = document.getElementById('flashContainer');
    if (fc) {
      fc.style.transition = 'opacity 0.5s';
      fc.style.opacity = '0';
      setTimeout(() => fc.remove(), 500);
    }
  }, 4500);

  // ── Scroll-triggered animations (IntersectionObserver)
  // Usage: add class="anim-fade-up" (or fade-down/left/right/zoom-in) to any element
  const animTargets = document.querySelectorAll(
    '.anim-fade-up, .anim-fade-down, .anim-fade-left, .anim-fade-right, .anim-zoom-in'
  );
  if (animTargets.length > 0) {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add('animated');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12 });
    animTargets.forEach(el => observer.observe(el));
  }

  // ── Animated number counter
  // Usage: <div class="stat-value" data-target="150">0</div>
  // For decimals: data-target="92.5"
  const counters = document.querySelectorAll('.stat-value[data-target]');
  counters.forEach(el => {
    const target    = parseFloat(el.getAttribute('data-target'));
    const isFloat   = el.getAttribute('data-target').includes('.');
    const duration  = 1200;
    const steps     = 50;
    const increment = target / steps;
    let current = 0;
    let count   = 0;
    const timer = setInterval(() => {
      current += increment;
      count++;
      el.textContent = isFloat
        ? Math.min(current, target).toFixed(1)
        : Math.round(Math.min(current, target));
      if (count >= steps) {
        el.textContent = isFloat ? target.toFixed(1) : Math.round(target);
        clearInterval(timer);
      }
    }, duration / steps);
  });

  // ── Ripple effect on buttons
  document.querySelectorAll('.btn-gold, .btn-teal, .btn-ghost').forEach(btn => {
    btn.style.position = 'relative';
    btn.style.overflow = 'hidden';
    btn.addEventListener('click', function(e) {
      const ripple = document.createElement('span');
      const rect   = this.getBoundingClientRect();
      const size   = Math.max(rect.width, rect.height);
      ripple.style.cssText = `
        position:absolute; border-radius:50%;
        width:${size}px; height:${size}px;
        left:${e.clientX - rect.left - size / 2}px;
        top:${e.clientY - rect.top - size / 2}px;
        background:rgba(255,255,255,0.22);
        transform:scale(0);
        animation:ripple-anim 0.55s linear;
        pointer-events:none;
      `;
      this.appendChild(ripple);
      setTimeout(() => ripple.remove(), 550);
    });
  });

});