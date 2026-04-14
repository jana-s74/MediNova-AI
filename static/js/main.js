/**
 * MediNova AI — Main JavaScript
 */

// ─── Dark Mode ────────────────────────────────────────────────────────────────
(function() {
  const saved = localStorage.getItem('medinova-theme') || 'light';
  document.documentElement.setAttribute('data-theme', saved);
})();

function initThemeToggle() {
  const btn = document.getElementById('themeToggle');
  if (!btn) return;

  btn.addEventListener('click', () => {
    const current = document.documentElement.getAttribute('data-theme');
    const next    = current === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('medinova-theme', next);

    // Sync title
    btn.title = next === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode';
  });

  const cur = document.documentElement.getAttribute('data-theme');
  btn.title = cur === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode';
}

// ─── Alert Auto-dismiss ───────────────────────────────────────────────────────
function initAlerts() {
  document.querySelectorAll('.alert').forEach(alert => {
    setTimeout(() => {
      alert.style.opacity = '0';
      alert.style.transform = 'translateY(-8px)';
      alert.style.transition = 'all 0.4s ease';
      setTimeout(() => alert.remove(), 400);
    }, 5000);
  });
}

// ─── Animate on Scroll (simple IntersectionObserver) ────────────────────────
function initScrollAnimations() {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.opacity = '1';
        entry.target.style.transform = 'translateY(0)';
      }
    });
  }, { threshold: 0.1 });

  document.querySelectorAll('.animate-in').forEach(el => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(20px)';
    el.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
    observer.observe(el);
  });
}

// ─── Number Counter Animation ─────────────────────────────────────────────────
function animateCounters() {
  document.querySelectorAll('.stat-value').forEach(el => {
    const text = el.textContent.trim();
    const num  = parseFloat(text.replace(/[^0-9.]/g, ''));
    if (isNaN(num) || num === 0) return;

    const prefix = text.match(/^[^0-9]*/)?.[0] || '';
    const suffix = text.match(/[^0-9.]*$/)?.[0] || '';
    const dec    = (text.split('.')[1] || '').length;
    const dur    = 1200;
    const step   = 16;
    const steps  = dur / step;
    let cur = 0;

    const timer = setInterval(() => {
      cur += num / steps;
      if (cur >= num) { cur = num; clearInterval(timer); }
      el.textContent = prefix + cur.toFixed(dec) + suffix;
    }, step);
  });
}

// ─── RegID Copy Helper ────────────────────────────────────────────────────────
function copyToClipboard(text) {
  navigator.clipboard.writeText(text).then(() => {
    showToast('Copied to clipboard!', 'success');
  });
}

// ─── Toast Notification ───────────────────────────────────────────────────────
function showToast(message, type = 'info') {
  const toast = document.createElement('div');
  toast.style.cssText = `
    position:fixed; bottom:2rem; right:2rem; z-index:9999;
    background:var(--card); box-shadow:var(--neu-shadow);
    border-radius:var(--r-md); padding:1rem 1.5rem;
    border-left: 4px solid var(--${type==='success'?'secondary':'primary'});
    font-family:'Inter',sans-serif; font-size:0.9rem; color:var(--text);
    animation: slideIn 0.3s ease;
  `;
  toast.textContent = (type === 'success' ? '✅ ' : 'ℹ️ ') + message;
  document.body.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(20px)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, 3000);
}

// ─── Form Validation Enhancement ─────────────────────────────────────────────
function initFormValidation() {
  document.querySelectorAll('form').forEach(form => {
    form.querySelectorAll('.form-control').forEach(input => {
      input.addEventListener('blur', function() {
        if (this.required && !this.value.trim()) {
          this.style.boxShadow = 'var(--neu-inset), 0 0 0 2px var(--danger)';
        } else {
          this.style.boxShadow = '';
        }
      });
      input.addEventListener('focus', function() {
        this.style.boxShadow = 'var(--neu-inset), 0 0 0 2px var(--primary)';
      });
    });
  });
}

// ─── Checkbox UX (symptom checkboxes) ────────────────────────────────────────
function initCheckboxes() {
  document.querySelectorAll('.check-item').forEach(item => {
    const input = item.querySelector('input[type="checkbox"]');
    if (!input) return;
    item.addEventListener('click', () => {
      input.checked = !input.checked;
      item.classList.toggle('checked', input.checked);
    });
  });
}

// ─── Initialize ───────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  initThemeToggle();
  initAlerts();
  initScrollAnimations();
  animateCounters();
  initFormValidation();
  initCheckboxes();

  // Animate confidence bar if present
  const confBar = document.getElementById('confBar');
  if (confBar) {
    setTimeout(() => {
      confBar.style.width = confBar.dataset.target || confBar.style.width;
    }, 400);
  }

  console.log('%c🏥 MediNova AI', 'color:#1a73e8;font-size:20px;font-weight:bold');
  console.log('%cAI-Powered Healthcare Management System', 'color:#5f6368;font-size:12px');
});
