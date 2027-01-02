/* ═══════════════════════════════════════════
   SMART HOSTEL AI — MAIN JAVASCRIPT
   Author: AR Rahman Iftekhar Shovon
═══════════════════════════════════════════ */

// ── Popups and the mobile sidebar. One can be open at a time. While it is open the
//    keyboard stays inside it, and closing it returns to the button that opened it.
let openedPanel = null;

function openPanel(id, firstFocus) {
  closePanel();
  const panel   = document.getElementById(id);
  const overlay = document.getElementById(`${id}Overlay`);
  openedPanel = { panel, overlay, opener: document.activeElement };
  // Buttons with their own transition would stay hidden for one more frame and refuse focus
  panel.classList.add('open', 'opening');
  overlay.classList.add('show');
  panel.querySelector(firstFocus).focus();
  panel.classList.remove('opening');
}

function closePanel() {
  if (!openedPanel) return;
  const { panel, overlay, opener } = openedPanel;
  openedPanel = null;
  panel.classList.remove('open');
  overlay.classList.remove('show');
  opener.focus({ preventScroll: true });
}

document.addEventListener('keydown', (e) => {
  if (!openedPanel) return;
  if (e.key === 'Escape') closePanel();
  if (e.key !== 'Tab') return;
  const { panel } = openedPanel;
  const controls = [...panel.querySelectorAll('a[href], button, input:not([type=hidden]), select')]
    .filter(el => !el.disabled && el.offsetParent);
  const first = controls[0], last = controls[controls.length - 1];
  const inside = panel.contains(document.activeElement);
  if (e.shiftKey ? document.activeElement === first || !inside : document.activeElement === last || !inside) {
    e.preventDefault();
    (e.shiftKey ? last : first).focus();
  }
});

// ── Sidebar Toggle (mobile)
function toggleSidebar() {
  if (openedPanel) closePanel();
  else openPanel('sidebar', '.nav-link');
}
// On a wide screen the sidebar is always visible, so it must not hold the keyboard
matchMedia('(min-width: 769px)').addEventListener('change', (e) => {
  if (e.matches && openedPanel?.panel.id === 'sidebar') closePanel();
});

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

// ── Show a long table of students in pages. All rows are in the page, so a search finds
//    students on every page. Returns a function that keeps only the rows that pass a test.
const ROWS_PER_PAGE = 20;

function addPager(table) {
  const rows = [...table.querySelectorAll('tbody tr')];
  let matching = rows;
  let page = 1;

  const none = document.createElement('p');
  none.className = 'no-match';
  none.textContent = 'No student matches this search.';
  const pager = document.createElement('nav');
  pager.className = 'pager';
  pager.setAttribute('aria-label', 'Table pages');
  pager.innerHTML = `
    <span aria-live="polite"></span>
    <button type="button" class="btn-ghost"><i class="bi bi-chevron-left"></i> Previous</button>
    <button type="button" class="btn-ghost">Next <i class="bi bi-chevron-right"></i></button>`;
  const [text, previous, next] = pager.children;
  table.parentElement.after(none, pager);

  const draw = () => {
    const pages = Math.ceil(matching.length / ROWS_PER_PAGE);
    const start = (page - 1) * ROWS_PER_PAGE;
    const shown = new Set(matching.slice(start, start + ROWS_PER_PAGE));
    rows.forEach(row => { row.style.display = shown.has(row) ? '' : 'none'; });
    none.hidden = matching.length > 0;
    pager.hidden = pages < 2;
    text.textContent = `${start + 1}–${start + shown.size} of ${matching.length} students`;
    previous.disabled = page === 1;
    next.disabled = page >= pages;
  };

  const turn = (step) => {
    page += step;
    draw();
    // The pressed button may be locked now. Keep the keyboard in the pager.
    (step > 0 ? (next.disabled ? previous : next) : (previous.disabled ? next : previous)).focus({ preventScroll: true });
    table.closest('.card').scrollIntoView({ block: 'start' });
  };
  previous.addEventListener('click', () => turn(-1));
  next.addEventListener('click', () => turn(1));

  draw();
  return (test) => {
    matching = rows.filter(test);
    page = 1;
    draw();
    return matching.length;
  };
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
  const lessMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const counters = document.querySelectorAll('.stat-value[data-target]');
  counters.forEach(el => {
    const target    = parseFloat(el.getAttribute('data-target'));
    const isFloat   = el.getAttribute('data-target').includes('.');
    if (lessMotion) {
      el.textContent = isFloat ? target.toFixed(1) : Math.round(target);
      return;
    }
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