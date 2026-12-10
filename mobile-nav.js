/* Wspólna obsługa menu (wszystkie strony):
   1) menu mobilne: hamburger, blokada przewijania, zamykanie po kliknięciu linku i klawiszem Escape,
      rozwijane grupy, podświetlenie bieżącej strony, ukrywanie dolnego paska (body.mn-open);
   2) menu rozwijane na desktopie (.dropdown): Escape zamyka podmenu bez blokowania go na stałe
      (otwieranie z klawiatury: .dropdown:focus-within w mobile-nav.css). */
(function(){
  var nav=document.getElementById('mobileNav');
  var burger=document.getElementById('hamburger');

  if(nav){
    function setOpen(open){
      nav.classList.toggle('open',open);
      if(burger) burger.classList.toggle('open',open);
      document.body.style.overflow=open?'hidden':'';
    }

    if(burger) burger.addEventListener('click',function(){ setOpen(!nav.classList.contains('open')); });

    nav.querySelectorAll('a[href]').forEach(function(a){
      a.addEventListener('click',function(){ setOpen(false); });
    });

    document.addEventListener('keydown',function(e){
      if(e.key==='Escape' && nav.classList.contains('open')){ setOpen(false); if(burger) burger.focus(); }
    });

    var here=(location.pathname.split('/').pop()||'index.html');
    nav.querySelectorAll('.mn-group').forEach(function(g){
      var btn=g.querySelector('.mn-toggle');
      btn.addEventListener('click',function(){
        var open=!g.classList.contains('open');
        nav.querySelectorAll('.mn-group.open').forEach(function(o){o.classList.remove('open');o.querySelector('.mn-toggle').setAttribute('aria-expanded','false');});
        if(open){g.classList.add('open');btn.setAttribute('aria-expanded','true');}
      });
    });
    nav.querySelectorAll('a[href]').forEach(function(a){
      var href=a.getAttribute('href');
      if(href.split('#')[0]===here && here!=='kontakt.html'){
        if(href.indexOf('#')<0) a.classList.add('mn-current');
        var g=a.closest('.mn-group'); if(g && !nav.querySelector('.mn-group.open')){g.classList.add('open');g.querySelector('.mn-toggle').setAttribute('aria-expanded','true');}
      }
    });

    new MutationObserver(function(){
      var isOpen=nav.classList.contains('open');
      document.body.classList.toggle('mn-open',isOpen);
      if(burger) burger.setAttribute('aria-expanded',isOpen?'true':'false');
    }).observe(nav,{attributes:true,attributeFilter:['class']});
  }

  /* Desktop: Escape zamyka podmenu; ponowne otwarcie po wyjściu fokusu lub myszy */
  document.querySelectorAll('header nav .dropdown').forEach(function(dd){
    var top=dd.querySelector(':scope > a');
    dd.addEventListener('keydown',function(e){
      if(e.key==='Escape'){ dd.classList.add('dd-closed'); if(top) top.focus(); }
    });
    dd.addEventListener('focusout',function(e){ if(!dd.contains(e.relatedTarget)) dd.classList.remove('dd-closed'); });
    dd.addEventListener('mouseleave',function(){ dd.classList.remove('dd-closed'); });
    /* kliknięcie myszą w pozycję lub link podmenu: zdejmij fokus, żeby podmenu nie zostało otwarte po odjechaniu myszą */
    dd.addEventListener('click',function(e){ if(e.detail>0 && document.activeElement && dd.contains(document.activeElement)) document.activeElement.blur(); });
  });
})();
