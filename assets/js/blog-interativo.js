/* Blocos interativos dos posts do blog (gerados por interativos.py):
   - .pi-ck: checklist em que as caixas se marcam uma a uma quando a lista entra na tela; a pessoa também
     pode marcar e desmarcar e tocar em "Por quê?" para ver a explicação de cada item;
   - .pi-faq: perguntas em <details> (funcionam sem JavaScript; aqui só entra o estilo).
   O CSS vem junto, para não depender do bloco LSE:CSS. Respeita prefers-reduced-motion. */
(function () {
  'use strict';
  if (!document.querySelector('.pi-ck, .pi-faq')) return;
  var css =
    '.pa-body .pi-ck-cont{display:inline-block;font-weight:700;font-size:.85rem;line-height:1.2;color:var(--teal-dd,#1a9ca4);background:var(--bg,#f0fafa);border:1px solid var(--border,#cdeeee);border-radius:999px;padding:7px 14px;margin:0 0 12px;transition:background .4s,color .4s}' +
    '.pa-body .pi-ck-cont.fim{background:var(--teal-dd,#1a9ca4);color:#fff}' +
    '.pa-body .pi-ck{list-style:none;margin:0 0 28px;padding:6px 20px;background:var(--card-s,#fff);border:1px solid var(--border,#cdeeee);border-radius:var(--rmd,16px);box-shadow:var(--sh,none)}' +
    '.pa-body .pi-ck li{display:flex;gap:14px;align-items:flex-start;margin:0;padding:14px 0;border-bottom:1px solid var(--border,#cdeeee)}' +
    '.pa-body .pi-ck li:last-child{border-bottom:0}' +
    '.pi-ck-box{flex:0 0 26px;width:26px;height:26px;margin-top:4px;padding:0;border-radius:8px;border:2px solid var(--tl,#81e6d9);background:#fff;cursor:pointer;position:relative;transition:background .3s,border-color .3s}' +
    '.pi-ck-box::after{content:"";position:absolute;left:7px;top:2px;width:6px;height:12px;border:solid #fff;border-width:0 3px 3px 0;transform:rotate(45deg) scale(0);transition:transform .35s cubic-bezier(.3,1.7,.5,1)}' +
    '.pi-ck li.on .pi-ck-box{background:var(--teal-dd,#1a9ca4);border-color:var(--teal-dd,#1a9ca4);animation:lsePop .35s ease}' +
    '.pi-ck li.on .pi-ck-box::after{transform:rotate(45deg) scale(1)}' +
    '.pi-ck-txt{flex:1;min-width:0}' +
    '.pi-ck-pq{display:inline-block;margin-left:8px;font:inherit;font-weight:700;font-size:.78rem;line-height:1;color:var(--teal-dd,#1a9ca4);background:var(--bg,#f0fafa);border:1px solid var(--border,#cdeeee);border-radius:999px;padding:6px 11px;cursor:pointer;vertical-align:2px}' +
    '.pi-ck-pq[aria-expanded="true"]{background:var(--teal-dd,#1a9ca4);color:#fff}' +
    '.pa-body .pi-ck-why{margin:10px 0 0;padding:10px 14px;background:var(--bg,#f0fafa);border-left:3px solid var(--teal,#4fd1c5);border-radius:8px;font-size:.95rem;line-height:1.6;animation:lseIn .3s ease}' +
    '.pi-ck-why[hidden]{display:none}' +
    '.pa-body .pi-faq-intro{font-size:.95rem;color:var(--txs,#3d6063);margin-bottom:12px}' +
    '.pi-faq{margin:0 0 28px}' +
    '.pi-faq-i{border:1px solid var(--border,#cdeeee);border-radius:var(--rmd,16px);background:var(--card-s,#fff);margin:0 0 10px;box-shadow:var(--sh,none)}' +
    '.pi-faq-i summary{padding:16px 20px;font-weight:700;color:var(--p1,#12393d);cursor:pointer;list-style:none;display:flex;justify-content:space-between;gap:16px;align-items:center;line-height:1.45}' +
    '.pi-faq-i summary::-webkit-details-marker{display:none}' +
    '.pi-faq-i summary::after{content:"+";flex:none;font-size:1.6rem;font-weight:400;color:var(--teal-d,#2eb8c0);transition:transform .3s;line-height:1}' +
    '.pi-faq-i[open] summary::after{transform:rotate(45deg)}' +
    '.pi-faq-a{padding:0 20px 6px}' +
    '.pi-faq-i[open] .pi-faq-a{animation:lseIn .3s ease}' +
    '.pa-body .pi-faq-a p{margin-bottom:14px}' +
    '@keyframes lseIn{from{opacity:0;transform:translateY(-6px)}}' +
    '@keyframes lsePop{50%{transform:scale(1.18)}}' +
    '@media(prefers-reduced-motion:reduce){.pi-ck-box,.pi-ck-box::after,.pi-ck-cont{transition:none}.pi-ck li.on .pi-ck-box,.pi-ck-why,.pi-faq-i[open] .pi-faq-a{animation:none}}' +
    '@media print{.pi-ck-pq{display:none}.pi-ck-why[hidden]{display:block}}';
  var st = document.createElement('style');
  st.textContent = css;
  document.head.appendChild(st);

  var calmo = matchMedia('(prefers-reduced-motion: reduce)').matches || !('IntersectionObserver' in window);

  Array.prototype.forEach.call(document.querySelectorAll('.pi-ck'), function (ol) {
    var itens = Array.prototype.slice.call(ol.children);
    var cont = ol.parentNode.querySelector('.pi-ck-cont');
    var fim = ol.getAttribute('data-fim');
    function atualizar() {
      var n = ol.querySelectorAll('li.on').length;
      var tudo = n === itens.length;
      cont.textContent = tudo && fim ? fim : n + ' de ' + itens.length + ' itens';
      cont.classList.toggle('fim', tudo);
    }
    function marcar(li, on) {
      li.classList.toggle('on', on);
      li.querySelector('.pi-ck-box').setAttribute('aria-pressed', on ? 'true' : 'false');
    }
    itens.forEach(function (li, i) {
      var box = li.querySelector('.pi-ck-box');
      box.addEventListener('click', function () { marcar(li, !li.classList.contains('on')); atualizar(); });
      var pq = li.querySelector('.pi-ck-pq'), why = li.querySelector('.pi-ck-why');
      if (pq && why) {
        why.id = why.id || 'pi-why-' + Math.random().toString(36).slice(2, 8);
        pq.setAttribute('aria-controls', why.id);
        why.hidden = true;
        pq.addEventListener('click', function () {
          var abrir = pq.getAttribute('aria-expanded') !== 'true';
          pq.setAttribute('aria-expanded', abrir ? 'true' : 'false');
          pq.textContent = abrir ? 'Fechar' : 'Por quê?';
          why.hidden = !abrir;
        });
      }
    });
    atualizar();
    if (calmo) { itens.forEach(function (li) { marcar(li, true); }); atualizar(); return; }
    var io = new IntersectionObserver(function (es) {
      if (!es[0].isIntersecting) return;
      io.disconnect();
      itens.forEach(function (li, i) {
        setTimeout(function () { marcar(li, true); atualizar(); }, 400 + i * 550);
      });
    }, { rootMargin: '0px 0px -25% 0px', threshold: 0.2 });
    io.observe(ol);
  });
})();
