// Landing page interactions: 3D glass header, hero entrance, scroll reveals, card tilt, counters.
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    var header = document.getElementById('glassHeader');
    var links = Array.prototype.slice.call(document.querySelectorAll('.gh-link'));

    // Header: shrink on scroll + highlight current section (works without GSAP)
    function onScroll() {
      if (header) { header.classList.toggle('scrolled', window.scrollY > 40); }
      var cur = null;
      links.forEach(function (a) {
        var t = document.querySelector(a.getAttribute('href'));
        if (t && t.getBoundingClientRect().top < window.innerHeight * .4) { cur = a; }
      });
      links.forEach(function (a) { a.classList.toggle('active', a === cur); });
    }
    window.addEventListener('scroll', onScroll, { passive: true }); onScroll();

    if (typeof gsap === 'undefined' || window.matchMedia('(prefers-reduced-motion: reduce)').matches) { return; }
    if (typeof ScrollTrigger !== 'undefined') { gsap.registerPlugin(ScrollTrigger); }

    // Header entrance + 3D tilt toward the cursor
    gsap.from('.glass-header', { y: -90, opacity: 0, rotationX: -50, transformPerspective: 900, duration: 1, ease: 'expo.out' });
    if (header) {
      header.addEventListener('mousemove', function (e) {
        var r = header.getBoundingClientRect();
        var x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
        gsap.to(header, { rotationY: x * 7, rotationX: -y * 14, transformPerspective: 900, duration: .4, ease: 'power2.out' });
      });
      header.addEventListener('mouseleave', function () { gsap.to(header, { rotationX: 0, rotationY: 0, duration: .7, ease: 'power3.out' }); });
    }

    // Hero entrance
    gsap.from('.gsap-in', { y: 50, opacity: 0, duration: .9, stagger: .14, delay: .35, ease: 'power3.out' });

    // Stat count-up
    document.querySelectorAll('[data-count]').forEach(function (el) {
      var end = parseInt(el.getAttribute('data-count'), 10) || 0, o = { v: 0 };
      gsap.to(o, { v: end, duration: 1.6, delay: 1, ease: 'power2.out', onUpdate: function () { el.textContent = Math.round(o.v); } });
    });

    // Scroll reveals
    if (typeof ScrollTrigger !== 'undefined') {
      gsap.utils.toArray('.reveal').forEach(function (el, i) {
        gsap.from(el, { y: 60, opacity: 0, rotationX: -15, transformPerspective: 900, duration: .9, ease: 'power3.out', delay: (i % 4) * .08,
          scrollTrigger: { trigger: el, start: 'top 88%', toggleActions: 'play none none none' } });
      });
    }

    // 3D tilt for cards
    document.querySelectorAll('.tilt').forEach(function (c) {
      c.addEventListener('mousemove', function (e) {
        var r = c.getBoundingClientRect();
        var x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
        gsap.to(c, { rotationY: x * 16, rotationX: -y * 16, transformPerspective: 900, duration: .35, ease: 'power2.out' });
      });
      c.addEventListener('mouseleave', function () { gsap.to(c, { rotationX: 0, rotationY: 0, duration: .6, ease: 'power3.out' }); });
    });
  });
})();
