// ── Menu Tabs ──────────────────────────────────────────────
const tabs = document.querySelectorAll('.tab');
const grids = {
  hot:  document.getElementById('tab-hot'),
  cold: document.getElementById('tab-cold'),
  food: document.getElementById('tab-food'),
};

tabs.forEach(tab => {
  tab.addEventListener('click', () => {
    tabs.forEach(t => t.classList.remove('active'));
    tab.classList.add('active');

    const target = tab.dataset.tab;
    Object.entries(grids).forEach(([key, el]) => {
      el.classList.toggle('hidden', key !== target);
    });
  });
});

// ── Mobile Nav Toggle ──────────────────────────────────────
const toggle = document.querySelector('.menu-toggle');
const navbar = document.querySelector('.navbar');

toggle.addEventListener('click', () => {
  navbar.classList.toggle('open');
});

// Close nav when a link is clicked
document.querySelectorAll('.navbar nav a').forEach(link => {
  link.addEventListener('click', () => navbar.classList.remove('open'));
});

// ── Scroll: Navbar background opacity ─────────────────────
window.addEventListener('scroll', () => {
  navbar.style.background =
    window.scrollY > 40
      ? 'rgba(27, 12, 3, 0.97)'
      : 'rgba(27, 12, 3, 0.92)';
});

// ── Contact Form ───────────────────────────────────────────
function handleSubmit(e) {
  e.preventDefault();
  const success = document.getElementById('form-success');
  success.classList.remove('hidden');
  e.target.reset();
  setTimeout(() => success.classList.add('hidden'), 5000);
}

// ── Scroll-in Animations ───────────────────────────────────
const observer = new IntersectionObserver(
  entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        observer.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.1 }
);

document.querySelectorAll('.card, .testimonial-card, .gallery-item').forEach(el => {
  el.classList.add('fade-in');
  observer.observe(el);
});
