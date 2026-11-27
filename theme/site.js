// Sidebar
(function () {
  var btn = document.querySelector('.menu-toggle');
  var mobile = function () { return window.matchMedia('(max-width:900px)').matches; };
  btn.addEventListener('click', function () {
    var b = document.body;
    if (mobile()) {
      b.classList.toggle('sidebar-open');
      btn.setAttribute('aria-expanded', b.classList.contains('sidebar-open'));
    } else {
      b.classList.toggle('sidebar-closed');
      btn.setAttribute('aria-expanded', !b.classList.contains('sidebar-closed'));
    }
  });
  document.addEventListener('click', function (e) {
    if (mobile() && document.body.classList.contains('sidebar-open') &&
        !e.target.closest('.sidebar') && !e.target.closest('.menu-toggle')) {
      document.body.classList.remove('sidebar-open');
    }
  });
})();

// Flashcards
document.querySelectorAll('.card').forEach(function (c) {
  c.addEventListener('click', function () {
    c.setAttribute('aria-pressed', c.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
  });
});

// Tabs
document.querySelectorAll('.tabs').forEach(function (t) {
  var tabs = t.querySelectorAll('[role=tab]');
  tabs.forEach(function (tab, i) {
    tab.addEventListener('click', function () {
      tabs.forEach(function (x) {
        x.setAttribute('aria-selected', x === tab);
        document.getElementById(x.getAttribute('aria-controls')).hidden = x !== tab;
      });
    });
    tab.addEventListener('keydown', function (e) {
      var d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
      if (d) { var n = tabs[(i + d + tabs.length) % tabs.length]; n.focus(); n.click(); }
    });
  });
});

// Carousel
document.querySelectorAll('.carousel').forEach(function (c) {
  var track = c.querySelector('.track');
  var go = function (d) { track.scrollBy({ left: d * track.clientWidth, behavior: 'smooth' }); };
  c.querySelector('.prev').addEventListener('click', function () { go(-1); });
  c.querySelector('.next').addEventListener('click', function () { go(1); });
});

// Hotspots
document.querySelectorAll('.hotspots').forEach(function (h) {
  var spots = h.querySelectorAll('.spot');
  var close = function () {
    spots.forEach(function (s) { s.setAttribute('aria-expanded', 'false'); s.nextElementSibling.hidden = true; });
  };
  spots.forEach(function (s) {
    s.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = s.getAttribute('aria-expanded') === 'true';
      close();
      if (open) return;
      var pop = s.nextElementSibling;
      var x = parseFloat(s.style.left), y = parseFloat(s.style.top);
      pop.style.left = x > 55 ? '' : 'calc(' + x + '% + 26px)';
      pop.style.right = x > 55 ? 'calc(' + (100 - x) + '% + 26px)' : '';
      pop.style.top = y > 55 ? '' : y + '%';
      pop.style.bottom = y > 55 ? (100 - y) + '%' : '';
      pop.hidden = false;
      s.setAttribute('aria-expanded', 'true');
    });
  });
  document.addEventListener('click', function (e) { if (!e.target.closest('.pop')) close(); });
});

// Lightbox
(function () {
  var lb = document.querySelector('.lightbox');
  var img = lb.querySelector('img');
  document.querySelectorAll('img.zoom').forEach(function (i) {
    i.addEventListener('click', function () { img.src = i.src; img.alt = i.alt; lb.hidden = false; });
  });
  lb.addEventListener('click', function () { lb.hidden = true; });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') lb.hidden = true; });
})();
