// Publications filter
(function () {
  var input = document.getElementById('pub-filter');
  if (!input) return;
  var groups = document.querySelectorAll('.year-group');
  var empty = document.getElementById('pub-empty');
  input.addEventListener('input', function () {
    var q = input.value.trim().toLowerCase();
    var shown = 0;
    groups.forEach(function (g) {
      var any = false;
      g.querySelectorAll('.pub').forEach(function (li) {
        var hit = !q || li.textContent.toLowerCase().indexOf(q) !== -1;
        li.hidden = !hit;
        if (hit) { any = true; shown++; }
      });
      g.hidden = !any;
    });
    if (empty) empty.hidden = shown !== 0;
  });
})();

// Photo lightbox
(function () {
  var box = document.getElementById('lightbox');
  if (!box || !box.showModal) return;
  var img = box.querySelector('img');
  var cap = box.querySelector('.lightbox-caption');
  document.querySelectorAll('.lightbox-link').forEach(function (a) {
    a.addEventListener('click', function (e) {
      e.preventDefault();
      img.src = a.getAttribute('href');
      img.alt = a.querySelector('img').alt;
      cap.innerHTML = a.dataset.caption || '';
      box.showModal();
    });
  });
  box.addEventListener('click', function (e) {
    if (e.target === box || e.target.classList.contains('lightbox-close')) box.close();
  });
})();

// Photo slideshow (Research page)
(function () {
  var box = document.querySelector('.slideshow');
  if (!box) return;
  var slides = box.querySelectorAll('.slide');
  if (slides.length < 2) { var c = box.querySelector('.slide-controls'); if (c) c.hidden = true; return; }
  var dots = box.querySelector('.slide-dots'), pauseBtn = box.querySelector('.slide-pause');
  var secs = parseFloat(box.dataset.seconds) || 6, i = 0, timer = null;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var playing = !reduce;
  slides.forEach(function (s, k) {
    var d = document.createElement('button');
    d.type = 'button'; d.setAttribute('aria-label', 'Show photo ' + (k + 1));
    d.addEventListener('click', function () { go(k); restart(); });
    dots.appendChild(d);
  });
  function go(n) {
    slides[i].classList.remove('on'); dots.children[i].classList.remove('on');
    i = (n + slides.length) % slides.length;
    slides[i].classList.add('on'); dots.children[i].classList.add('on');
    slides[(i + 1) % slides.length].querySelectorAll('img').forEach(function (im) { im.loading = 'eager'; });
  }
  function restart() { clearInterval(timer); if (playing) timer = setInterval(function () { go(i + 1); }, secs * 1000); }
  function setPlaying(p) {
    playing = p; pauseBtn.textContent = p ? '❚❚' : '►';
    pauseBtn.setAttribute('aria-label', p ? 'Pause slideshow' : 'Play slideshow'); restart();
  }
  box.querySelector('.slide-prev').addEventListener('click', function () { go(i - 1); restart(); });
  box.querySelector('.slide-next').addEventListener('click', function () { go(i + 1); restart(); });
  pauseBtn.addEventListener('click', function () { setPlaying(!playing); });
  box.addEventListener('mouseenter', function () { clearInterval(timer); });
  box.addEventListener('mouseleave', restart);
  dots.children[0].classList.add('on');
  setPlaying(playing);
})();
