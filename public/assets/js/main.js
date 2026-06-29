/* Thread Vault CLI — Documentation JS */
'use strict';

// ── Service Worker (PWA) ─────────────────────────────────────────
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    // Dynamically compute the relative base path to the root from the script tag src
    const mainScript = document.querySelector('script[src*="main.js"]');
    let basePath = './';
    if (mainScript) {
      const src = mainScript.getAttribute('src');
      const index = src.indexOf('assets/js/main.js');
      if (index !== -1) {
        basePath = src.substring(0, index);
      }
    }
    navigator.serviceWorker.register(`${basePath}sw.js`).catch(() => {});
  });
}

// ── Scroll reveal ────────────────────────────────────────────────
const revealObserver = new IntersectionObserver((entries) => {
  entries.forEach(e => {
    if (e.isIntersecting) {
      e.target.classList.add('visible');
      revealObserver.unobserve(e.target);
    }
  });
}, { threshold: 0.1, rootMargin: '0px 0px -40px 0px' });

document.querySelectorAll('.reveal').forEach(el => revealObserver.observe(el));

// ── Copy to clipboard ────────────────────────────────────────────
document.querySelectorAll('.code-copy').forEach(btn => {
  btn.addEventListener('click', () => {
    const block = btn.closest('.code-block');
    const text = block.querySelector('.code-body').innerText.replace(/^\$ /gm, '').trim();
    navigator.clipboard.writeText(text).then(() => {
      const original = btn.textContent;
      btn.textContent = 'COPIED ✓';
      btn.style.color = 'var(--cyan)';
      btn.style.borderColor = 'var(--cyan)';
      setTimeout(() => {
        btn.textContent = original;
        btn.style.color = '';
        btn.style.borderColor = '';
      }, 2000);
    });
  });
});

// ── FAQ accordion ────────────────────────────────────────────────
document.querySelectorAll('.faq-q').forEach(btn => {
  btn.addEventListener('click', () => {
    const item = btn.closest('.faq-item');
    const isOpen = item.classList.contains('open');
    document.querySelectorAll('.faq-item').forEach(i => i.classList.remove('open'));
    if (!isOpen) item.classList.add('open');
  });
});

// ── Platform tabs ────────────────────────────────────────────────
document.querySelectorAll('.tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const group = btn.closest('.platform-tab-group');
    const target = btn.dataset.tab;
    group.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    group.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    group.querySelector(`[data-panel="${target}"]`).classList.add('active');
  });
});

// ── Hamburger menu ────────────────────────────────────────────────
const hamburger = document.querySelector('.nav-hamburger');
const drawer = document.querySelector('.nav-drawer');

if (hamburger && drawer) {
  hamburger.addEventListener('click', () => {
    const isOpen = drawer.classList.toggle('open');
    hamburger.classList.toggle('open', isOpen);
    hamburger.setAttribute('aria-expanded', isOpen);
    document.body.style.overflow = isOpen ? 'hidden' : '';
  });

  // Close on drawer link click
  drawer.querySelectorAll('a').forEach(a => {
    a.addEventListener('click', () => {
      drawer.classList.remove('open');
      hamburger.classList.remove('open');
      hamburger.setAttribute('aria-expanded', 'false');
      document.body.style.overflow = '';
    });
  });

  // Close on outside click
  document.addEventListener('click', (e) => {
    if (!hamburger.contains(e.target) && !drawer.contains(e.target)) {
      drawer.classList.remove('open');
      hamburger.classList.remove('open');
      hamburger.setAttribute('aria-expanded', 'false');
      document.body.style.overflow = '';
    }
  });
}


const nav = document.querySelector('.nav');
window.addEventListener('scroll', () => {
  nav.style.borderBottomColor = window.scrollY > 40
    ? 'rgba(0,229,200,0.2)'
    : 'rgba(0,229,200,0.12)';
}, { passive: true });

// ── Smooth anchor scroll ──────────────────────────────────────────
document.querySelectorAll('a[href^="#"]').forEach(a => {
  a.addEventListener('click', e => {
    const id = a.getAttribute('href').slice(1);
    const el = document.getElementById(id);
    if (el) {
      e.preventDefault();
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  });
});

// ── Lazy load images ──────────────────────────────────────────────
if ('loading' in HTMLImageElement.prototype) {
  document.querySelectorAll('img[data-src]').forEach(img => {
    img.src = img.dataset.src;
  });
} else {
  const lazyObserver = new IntersectionObserver(entries => {
    entries.forEach(e => {
      if (e.isIntersecting) {
        e.target.src = e.target.dataset.src;
        lazyObserver.unobserve(e.target);
      }
    });
  });
  document.querySelectorAll('img[data-src]').forEach(img => lazyObserver.observe(img));
}

// ── Terminal typewriter effect ───────────────────────────────────
function typewriter(el, speed = 30) {
  const text = el.textContent;
  el.textContent = '';
  el.style.visibility = 'visible';
  let i = 0;
  const interval = setInterval(() => {
    el.textContent += text[i++];
    if (i >= text.length) clearInterval(interval);
  }, speed);
}

const termEl = document.querySelector('[data-typewriter]');
if (termEl) {
  const twObserver = new IntersectionObserver(([entry]) => {
    if (entry.isIntersecting) {
      typewriter(termEl);
      twObserver.disconnect();
    }
  });
  twObserver.observe(termEl);
}
