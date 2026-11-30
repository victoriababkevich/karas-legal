/* Leniwe ładowanie filmów w tle (strona główna)
   - wersja desktop (> 768 px) lub mobile (≤ 768 px), wybierana raz przy wejściu na stronę
   - prefers-reduced-motion / oszczędzanie danych: tylko poster, zero pobrań wideo
   - hero ładuje się od razu, pozostałe filmy dopiero blisko widoku (rootMargin 300px)
   - filmy poza ekranem są pauzowane, po powrocie wznawiane */
(function () {
  'use strict';

  var videos = Array.prototype.slice.call(document.querySelectorAll('video[data-lazy-video]'));
  if (!videos.length) return;

  var isMobile = window.matchMedia('(max-width: 768px)').matches;
  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var conn = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
  var saveData = !!(conn && conn.saveData);
  var hasIO = 'IntersectionObserver' in window;

  /* Poster także jako tło CSS z tym samym kadrowaniem — na wypadek, gdyby
     przeglądarka (np. iOS) nie pokazała atrybutu poster albo film się nie wczytał */
  videos.forEach(function (v) {
    var p = v.getAttribute('poster');
    if (p) {
      v.style.backgroundImage = 'url("' + p + '")';
      v.style.backgroundSize = 'cover';
      v.style.backgroundPosition = 'center';
      v.style.backgroundRepeat = 'no-repeat';
    }
  });

  if (reduceMotion || saveData) return; // zostaje sam poster

  function tryPlay(v) {
    var pr = v.play();
    if (pr && typeof pr.catch === 'function') pr.catch(function () { /* autoplay zablokowany — zostaje poster */ });
  }

  function load(v) {
    if (v.dataset.loaded) return;
    v.dataset.loaded = '1';
    if (!v.hasAttribute('data-eager')) { v.removeAttribute('autoplay'); v.autoplay = false; } // start dopiero, gdy widoczny
    var sources = v.querySelectorAll('source[data-src]');
    Array.prototype.forEach.call(sources, function (s) {
      s.src = (isMobile && s.dataset.srcMobile) ? s.dataset.srcMobile : s.dataset.src;
    });
    v.addEventListener('error', onError, true);
    v.load();
    if (v.dataset.inView === '1' || !hasIO) tryPlay(v);
  }

  function onError() {
    var v = this.tagName === 'VIDEO' ? this : this.closest('video');
    if (v) v.removeAttribute('autoplay'); // tło-poster pozostaje widoczne
  }

  /* Pauza poza ekranem, wznowienie po powrocie */
  var visObserver = hasIO ? new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      var v = e.target;
      v.dataset.inView = e.isIntersecting ? '1' : '0';
      if (!v.dataset.loaded) return;
      if (e.isIntersecting) tryPlay(v); else v.pause();
    });
  }, { threshold: 0 }) : null;

  /* Ładowanie dopiero blisko widoku */
  var nearObserver = hasIO ? new IntersectionObserver(function (entries, obs) {
    entries.forEach(function (e) {
      if (e.isIntersecting) { obs.unobserve(e.target); load(e.target); }
    });
  }, { rootMargin: '300px 0px' }) : null;

  videos.forEach(function (v) {
    if (visObserver) visObserver.observe(v);
    if (v.hasAttribute('data-eager') || !nearObserver) load(v);
    else nearObserver.observe(v);
  });
})();
