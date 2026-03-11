/* ===== Navigation ===== */
document.addEventListener('DOMContentLoaded', () => {
  const nav = document.querySelector('.nav');
  const toggle = document.querySelector('.nav-toggle');
  const links = document.querySelector('.nav-links');

  // Scroll effect
  window.addEventListener('scroll', () => {
    nav.classList.toggle('scrolled', window.scrollY > 50);
  });

  // Mobile toggle
  if (toggle) {
    toggle.addEventListener('click', () => links.classList.toggle('open'));
    links.querySelectorAll('a').forEach(a =>
      a.addEventListener('click', () => links.classList.remove('open'))
    );
  }

  // Active nav link based on current page
  const currentPage = window.location.pathname.split('/').pop() || 'index.html';
  document.querySelectorAll('.nav-links a').forEach(a => {
    const href = a.getAttribute('href');
    if (href === currentPage || (currentPage === '' && href === 'index.html')) {
      a.classList.add('active');
    }
  });

  // Intersection observer for fade-in animations
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
      }
    });
  }, { threshold: 0.1, rootMargin: '0px 0px -50px 0px' });

  document.querySelectorAll('.fade-in, .stagger').forEach(el => observer.observe(el));
});

/* ===== Publications Filtering & Search ===== */
function initPublications() {
  const searchInput = document.getElementById('pub-search');
  const filterBtns = document.querySelectorAll('.filter-btn');
  const pubItems = document.querySelectorAll('.pub-item');
  const yearGroups = document.querySelectorAll('.pub-year-group');
  const countEl = document.getElementById('pub-count');
  let activeFilter = 'all';

  function updateVisibility() {
    const query = (searchInput?.value || '').toLowerCase();
    let visibleCount = 0;

    pubItems.forEach(item => {
      const matchesFilter = activeFilter === 'all' || item.dataset.topics?.includes(activeFilter);
      const text = item.textContent.toLowerCase();
      const matchesSearch = !query || text.includes(query);
      const show = matchesFilter && matchesSearch;
      item.style.display = show ? '' : 'none';
      if (show) visibleCount++;
    });

    // Hide empty year groups
    yearGroups.forEach(group => {
      const hasVisible = [...group.querySelectorAll('.pub-item')].some(
        item => item.style.display !== 'none'
      );
      group.style.display = hasVisible ? '' : 'none';
    });

    if (countEl) countEl.textContent = `Showing ${visibleCount} publication${visibleCount !== 1 ? 's' : ''}`;
  }

  filterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      filterBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      activeFilter = btn.dataset.filter;
      updateVisibility();
    });
  });

  if (searchInput) {
    searchInput.addEventListener('input', updateVisibility);
  }
}

document.addEventListener('DOMContentLoaded', initPublications);

/* ===== PubMed Links ===== */
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.pub-item[data-pmid]').forEach(item => {
    const pmid = item.dataset.pmid;
    if (!pmid) return;
    let linksDiv = item.querySelector('.pub-links');
    if (!linksDiv) {
      linksDiv = document.createElement('div');
      linksDiv.className = 'pub-links';
      item.appendChild(linksDiv);
    }
    const a = document.createElement('a');
    a.href = `https://pubmed.ncbi.nlm.nih.gov/${pmid}/`;
    a.target = '_blank';
    a.rel = 'noopener';
    a.className = 'pub-link';
    a.textContent = 'PubMed';
    linksDiv.appendChild(a);
  });
});

/* ===== Values Accordion ===== */
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.values-detail-section h3').forEach(h3 => {
    h3.style.cursor = 'pointer';
    const content = h3.nextElementSibling;
    // Collect all siblings until next h3 or end
    const siblings = [];
    let el = h3.nextElementSibling;
    while (el && el.tagName !== 'H3') {
      siblings.push(el);
      el = el.nextElementSibling;
    }
  });
});
