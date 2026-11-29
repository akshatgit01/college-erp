// Interactive 3D background (Three.js) + GSAP entrance and card tilt for login/signup.
(function () {
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  document.addEventListener('DOMContentLoaded', function () {
    // ---------- GSAP entrance ----------
    if (typeof gsap !== 'undefined' && !reduce && document.querySelector('.auth-card')) {
      var tl = gsap.timeline({ defaults: { ease: 'power3.out' } });
      tl.from('.auth-hero .brand', { y: -30, opacity: 0, duration: .6 })
        .from('.auth-hero h1', { y: 40, opacity: 0, duration: .8 }, '-=.3')
        .from('.auth-hero p', { y: 30, opacity: 0, duration: .6 }, '-=.5')
        .from('.auth-hero .chip', { y: 20, opacity: 0, scale: .8, stagger: .1, duration: .5, ease: 'back.out(2)' }, '-=.3')
        .from('.auth-card', { rotationY: -35, x: 80, opacity: 0, transformPerspective: 1200, duration: 1, ease: 'expo.out' }, 0.2)
        .from('.auth-card .form-group, .auth-card .btn-primary', { y: 20, opacity: 0, stagger: .06, duration: .5 }, '-=.6');

      // ---------- 3D tilt of the card following the mouse ----------
      var card = document.querySelector('.auth-card');
      if (card) {
        window.addEventListener('mousemove', function (e) {
          var x = e.clientX / window.innerWidth - .5, y = e.clientY / window.innerHeight - .5;
          gsap.to(card, { rotationY: x * 14, rotationX: -y * 14, transformPerspective: 1200, duration: .6, ease: 'power2.out' });
        });
        document.addEventListener('mouseleave', function () {
          gsap.to(card, { rotationY: 0, rotationX: 0, duration: .8, ease: 'power3.out' });
        });
      }
    }

    // ---------- Three.js scene ----------
    var canvas = document.getElementById('bg3d');
    if (!canvas || typeof THREE === 'undefined') { return; }

    var renderer = new THREE.WebGLRenderer({ canvas: canvas, alpha: true, antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    var scene = new THREE.Scene();
    var camera = new THREE.PerspectiveCamera(55, 1, .1, 100);
    camera.position.z = 14;

    scene.add(new THREE.AmbientLight(0xffffff, .7));
    var key = new THREE.PointLight(0xf59e0b, 1.4, 60); key.position.set(8, 8, 10); scene.add(key);
    var fill = new THREE.PointLight(0x38bdf8, 1.2, 60); fill.position.set(-10, -6, 8); scene.add(fill);

    // Floating academic shapes: books (boxes), globes (icosahedra), mortarboard tops (flat boxes), rings
    var shapes = [];
    var palette = [0xf59e0b, 0x38bdf8, 0xffffff, 0x818cf8];
    function mat(c) { return new THREE.MeshStandardMaterial({ color: c, roughness: .35, metalness: .3, transparent: true, opacity: .85 }); }
    var makers = [
      function () { return new THREE.Mesh(new THREE.BoxGeometry(1.4, .3, 1), mat(palette[0])); },        // book
      function () { return new THREE.Mesh(new THREE.IcosahedronGeometry(.7, 1), mat(palette[1])); },     // globe
      function () { return new THREE.Mesh(new THREE.BoxGeometry(1.6, .12, 1.6), mat(palette[2])); },     // cap top
      function () { return new THREE.Mesh(new THREE.TorusGeometry(.6, .16, 16, 40), mat(palette[3])); }  // ring
    ];
    var count = window.innerWidth < 700 ? 14 : 28;
    for (var i = 0; i < count; i++) {
      var m = makers[i % makers.length]();
      m.position.set((Math.random() - .5) * 26, (Math.random() - .5) * 16, (Math.random() - .5) * 10 - 2);
      m.rotation.set(Math.random() * 3, Math.random() * 3, Math.random() * 3);
      var s = .6 + Math.random() * 1.1; m.scale.setScalar(s);
      m.userData = { vx: (Math.random() - .5) * .006, vy: (Math.random() - .5) * .008, vz: (Math.random() - .5) * .006, f: Math.random() * 6, base: m.position.y };
      scene.add(m); shapes.push(m);
    }

    // Starfield particles
    var pg = new THREE.BufferGeometry(), pc = 400, pos = new Float32Array(pc * 3);
    for (var j = 0; j < pc * 3; j++) { pos[j] = (Math.random() - .5) * 40; }
    pg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    var points = new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xffffff, size: .06, transparent: true, opacity: .7 }));
    scene.add(points);

    function resize() {
      var w = window.innerWidth, h = window.innerHeight;
      renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
    }
    resize(); window.addEventListener('resize', resize);

    var mx = 0, my = 0;
    window.addEventListener('mousemove', function (e) { mx = e.clientX / window.innerWidth - .5; my = e.clientY / window.innerHeight - .5; });

    // Clicking sends a burst through the shapes
    window.addEventListener('click', function () {
      shapes.forEach(function (s) { s.userData.vx *= -4; s.userData.vy += .03; });
      setTimeout(function () { shapes.forEach(function (s) { s.userData.vx *= -.25; s.userData.vy *= .3; }); }, 600);
    });

    var clock = new THREE.Clock();
    (function animate() {
      requestAnimationFrame(animate);
      var t = clock.getElapsedTime();
      shapes.forEach(function (s) {
        var d = s.userData;
        s.rotation.x += d.vy; s.rotation.y += d.vx * 1.5; s.rotation.z += d.vz;
        s.position.y = d.base + Math.sin(t * .6 + d.f) * .6;
        s.position.x += d.vx * 3;
        if (s.position.x > 14) { s.position.x = -14; } if (s.position.x < -14) { s.position.x = 14; }
      });
      points.rotation.y = t * .01;
      // parallax camera follows the cursor
      camera.position.x += (mx * 3 - camera.position.x) * .04;
      camera.position.y += (-my * 2 - camera.position.y) * .04;
      camera.lookAt(0, 0, 0);
      renderer.render(scene, camera);
    })();
  });
})();
