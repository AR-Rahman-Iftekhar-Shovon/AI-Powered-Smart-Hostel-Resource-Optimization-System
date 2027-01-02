/* ═══════════════════════════════════════════
   SMART HOSTEL AI — MAIN JAVASCRIPT
   Author: AR Rahman Iftekhar Shovon
═══════════════════════════════════════════ */

// ── Sidebar Toggle (mobile)
function toggleSidebar() {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebarOverlay');
  sidebar.classList.toggle('open');
  overlay.classList.toggle('show');
}

// ── Chart text follows the theme, also when it is switched
function useThemeInCharts() {
  const setColor = () => {
    Chart.defaults.color = getComputedStyle(document.documentElement).getPropertyValue('--text-secondary').trim();
  };
  setColor();
  new MutationObserver(() => {
    setColor();
    Object.values(Chart.instances).forEach(chart => {
      // Each axis keeps its own copy of the colour from when the chart was made
      Object.values(chart.options.scales).forEach(axis => {
        axis.ticks.color = axis.title.color = Chart.defaults.color;
      });
      chart.update('none');
    });
  }).observe(document.documentElement, { attributeFilter: ['data-theme'] });
}

// ── Show progress on the pressed button and stop a second click from sending twice
document.addEventListener('submit', (e) => {
  const button = e.submitter || e.target.querySelector('[type=submit]');
  if (e.defaultPrevented || !button || button.disabled) return;
  button.classList.add('is-loading');
  button.disabled = true;
});
// The Back button may bring the page back with the button still locked
window.addEventListener('pageshow', () => {
  document.querySelectorAll('.is-loading').forEach(button => {
    button.classList.remove('is-loading');
    button.disabled = false;
  });
});

window.addEventListener('DOMContentLoaded', () => {

  // ── Auto-dismiss flash messages. Errors stay until the user closes them.
  setTimeout(() => {
    document.querySelectorAll('.flash-msg:not(.flash-error)').forEach(msg => {
      msg.style.transition = 'opacity 0.5s';
      msg.style.opacity = '0';
      setTimeout(() => msg.remove(), 500);
    });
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
    }, { threshold: 0 });  // any visible part: a long table never shows a fixed share of itself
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