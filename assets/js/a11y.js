/* LIBRAS.SE, recursos de acessibilidade.
 *
 * Colocado em todas as páginas por tools/seo/acessibilidade.py (bloco LSE:A11Y no <head>).
 *  - Barra de acessibilidade (botão com o símbolo internacional, canto inferior esquerdo):
 *    alto contraste, tamanho do texto, destacar links, espaçamento, pausar animações e
 *    descrição dos símbolos. As escolhas ficam salvas no navegador (localStorage "lse-a11y")
 *    e um trecho inline no <head> aplica as classes antes da página aparecer.
 *  - VLibras (governo federal, LGPL-3.0): tradução automática dos TEXTOS do site para Libras.
 *    Vídeos e eventos ao vivo continuam com intérpretes humanos, é o nosso posicionamento.
 *    O carregador do VLibras é leve; o avatar só é baixado quando a pessoa abre o tradutor.
 *  - Descrição dos símbolos: ícones sem nome viram decorativos para o leitor de tela,
 *    símbolos de texto (setas, separadores, emojis) ganham descrição, e o modo "descrição dos
 *    símbolos" mostra essa descrição (e o texto alternativo das imagens) ao passar o mouse ou o foco.
 */
(function () {
  'use strict';
  if (window.__lseA11y) return;
  window.__lseA11y = true;

  var KEY = 'lse-a11y';
  var root = document.documentElement;
  var MODOS = ['hc', 'links', 'esp', 'stop', 'desc'];
  var estado = {};
  try { estado = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { estado = {}; }

  function salva() { try { localStorage.setItem(KEY, JSON.stringify(estado)); } catch (e) {} }
  /* Alto contraste: o CSS deixa tudo com fundo transparente e só pinta de preto o que tinha fundo na página
     original. Aqui marcamos esses elementos (data-a11y-bg), medindo com o modo desligado. Assim camadas
     sobrepostas sem fundo (pinos do mapa, véus de imagem) não viram blocos pretos por cima de imagens. */
  var fundosMarcados = false;
  function marcaFundos(raizes) {
    if (!document.body) return;
    var ligado = root.classList.contains('a11y-hc');
    // Sem transições durante a medição: tirar e repor a classe não pode disparar animação de cor.
    root.classList.add('a11y-medindo');
    if (ligado) root.classList.remove('a11y-hc');
    var els = [];
    (raizes || [document.body]).forEach(function (r) {
      if (r.nodeType !== 1) return;
      els.push(r);
      Array.prototype.push.apply(els, r.querySelectorAll('*'));
    });
    var marcar = [], apagar = [];
    els.forEach(function (el) {
      if (el === document.body || el.tagName === 'MARK' || el.closest('.a11y-root,.a11y-tip,[id^="vlibras"],svg')) return;
      var cs = getComputedStyle(el);
      var m = /rgba?\(([^)]+)\)/.exec(cs.backgroundColor);
      var alfa = m ? (m[1].split(',')[3] === undefined ? 1 : parseFloat(m[1].split(',')[3])) : 0;
      // Barras fixas (menu que ganha fundo ao rolar) precisam de fundo sempre, ou o texto passa por cima do conteúdo.
      var fixo = (cs.position === 'fixed' || cs.position === 'sticky') && cs.pointerEvents !== 'none' &&
        el.getAttribute('aria-hidden') !== 'true' && el.textContent.trim();
      // Elemento com texto próprio leva fundo preto: o texto continua legível quando está sobre uma imagem.
      var texto = false;
      for (var k = 0; k < el.childNodes.length; k++) {
        var cn = el.childNodes[k];
        if (cn.nodeType === 3 && cn.nodeValue.trim()) { texto = true; break; }
      }
      if (texto || fixo || alfa >= 0.5 || (cs.backgroundImage !== 'none' && !/text/.test(cs.webkitBackgroundClip || cs.backgroundClip))) marcar.push(el);
      // Texto decorativo quase invisível no original (marca d'água): no alto contraste viraria branco por cima de tudo.
      var c = /rgba\(([^)]+)\)/.exec(cs.color);
      if (c && parseFloat(c[1].split(',')[3]) < 0.2) apagar.push(el);
    });
    marcar.forEach(function (el) { el.setAttribute('data-a11y-bg', ''); });
    apagar.forEach(function (el) { el.setAttribute('data-a11y-marca', ''); });
    if (ligado) root.classList.add('a11y-hc');
    getComputedStyle(document.body).color; // aplica o estilo final ainda sem transição
    els.forEach(function (el) { getComputedStyle(el).color; });
    root.classList.remove('a11y-medindo');
    fundosMarcados = true;
  }

  function aplica() {
    if (estado.hc && !fundosMarcados) marcaFundos();
    MODOS.forEach(function (m) { root.classList.toggle('a11y-' + m, !!estado[m]); });
    for (var i = 1; i <= 3; i++) root.classList.toggle('a11y-fs' + i, estado.fs === i);
  }
  aplica();

  /* ------------------------------------------------------------ VLibras */
  // O VLibras fica DENTRO da barra de acessibilidade: o botão azul próprio dele é escondido (a11y.css) e o
  // carregador só é baixado quando a pessoa pede a tradução, ou se ela deixou o tradutor aberto antes.
  function carregaVLibras(depois) {
    window.VLibrasWidget = Object.assign({ position: 'R' }, window.VLibrasWidget);
    var pronto = function () { return window.VLibrasWidget && typeof window.VLibrasWidget.open === 'function'; };
    if (!document.getElementById('vlibras-loader')) {
      vigiaTraducao();
      var s = document.createElement('script');
      s.id = 'vlibras-loader';
      s.src = 'https://vlibras.gov.br/app/vlibras-plugin.js';
      s.async = true;
      document.body.appendChild(s);
    }
    if (!depois) return;
    var tentativas = 0;
    (function espera() {
      if (pronto()) return depois(true);
      if (++tentativas > 100) return depois(false);
      setTimeout(espera, 100);
    })();
  }
  // O VLibras traduz no servidor do governo (traducao2.vlibras.gov.br). Quando ele falha, o avatar só fica
  // parado, sem aviso. Observamos a resposta e avisamos a pessoa.
  var avisoEm = 0;
  function avisoVLibras() {
    if (Date.now() - avisoEm < 4000) return;
    avisoEm = Date.now();
    var el = document.querySelector('.a11y-toast');
    if (!el) {
      el = document.createElement('div');
      el.className = 'a11y-toast';
      el.setAttribute('role', 'status');
      document.body.appendChild(el);
    }
    el.textContent = 'O servidor de tradução do VLibras, do governo federal, falhou neste trecho. O avatar pode ficar parado ou sinalizar palavra por palavra. Tente de novo em instantes.';
    el.classList.add('on');
    clearTimeout(el._t);
    el._t = setTimeout(function () { el.classList.remove('on'); }, 8000);
  }
  function vigiaTraducao() {
    if (!window.fetch || window.fetch.__lse) return;
    var original = window.fetch;
    var vigiado = function (entrada) {
      var url = typeof entrada === 'string' ? entrada : (entrada && entrada.url) || '';
      var p = original.apply(this, arguments);
      if (url.indexOf('vlibras.gov.br/translate') >= 0) {
        p.then(function (r) { if (!r.ok) avisoVLibras(); }, avisoVLibras);
      }
      return p;
    };
    vigiado.__lse = true;
    window.fetch = vigiado;
  }

  function abreVLibras(cb) {
    carregaVLibras(function (ok) { if (ok) window.VLibrasWidget.open(); cb(ok); });
  }
  function vlibrasEstavaAberto() {
    try { return (localStorage.getItem('@vlibras-widget') || '').indexOf('"isOpen":true') >= 0; } catch (e) { return false; }
  }

  /* ------------------------------------------------------------ descrição dos símbolos */
  // Símbolos de texto do site: descrição e se são só enfeite (aria-hidden) ou têm sentido próprio.
  var SIMBOLOS = {
    '→': ['Seta para a direita', true], '←': ['Seta para a esquerda', true],
    '↑': ['Seta para cima', true], '↓': ['Seta para baixo', true],
    '↗': ['Seta para fora: abre outro endereço', true],
    '·': ['Separador', true], '•': ['Marcador', true], '●': ['Marcador', true],
    '▼': ['Seta: abre ou fecha o conteúdo', true], '▾': ['Seta: abre ou fecha o conteúdo', true],
    '▲': ['Seta: abre ou fecha o conteúdo', true], '✦': ['Estrela decorativa', true],
    '✕': ['Fechar', false], '✖': ['Fechar', false], '×': ['Fechar', false],
    '✓': ['Concluído', false], '✔': ['Concluído', false], '★': ['Estrela', false],
    '🎉': ['Festa', false], '👋': ['Mão acenando', false],
    '👏': ['Palmas', false], '🤟': ['Mão com o sinal de eu te amo', false]
  };
  var RE_SIMB = new RegExp('(' + Object.keys(SIMBOLOS).map(function (k) {
    return k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }).join('|') + ')');
  var PULA = /^(SCRIPT|STYLE|NOSCRIPT|TEXTAREA|INPUT|SELECT|OPTION|CODE|PRE|TITLE|SVG)$/i;

  function nomeVisivel(el) {
    return (el.getAttribute('aria-label') || el.getAttribute('aria-labelledby') || el.getAttribute('title') || '').trim();
  }

  function descreveSimbolos(raiz) {
    // 1) SVG: com <title> vira imagem com nome; sem nome vira decorativo.
    raiz.querySelectorAll('svg').forEach(function (svg) {
      if (svg.hasAttribute('aria-hidden') || svg.getAttribute('role') === 'img' || svg.hasAttribute('aria-label')) return;
      var t = svg.querySelector(':scope > title');
      if (t && t.textContent.trim()) {
        svg.setAttribute('role', 'img');
        svg.setAttribute('aria-label', t.textContent.trim());
      } else {
        svg.setAttribute('aria-hidden', 'true');
        svg.setAttribute('focusable', 'false');
      }
    });
    // 2) Símbolos de texto: setas e separadores ficam fora do leitor de tela; emojis e marcas ganham nome.
    var walker = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        if (!RE_SIMB.test(n.nodeValue)) return NodeFilter.FILTER_REJECT;
        for (var p = n.parentNode; p && p !== raiz.parentNode; p = p.parentNode) {
          if (p.nodeType !== 1) continue;
          if (PULA.test(p.nodeName) || p.hasAttribute('data-a11y-sym') || p.getAttribute('aria-hidden') === 'true' ||
              p.classList.contains('a11y-panel')) return NodeFilter.FILTER_REJECT;
        }
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    var nos = [];
    while (walker.nextNode()) nos.push(walker.currentNode);
    nos.forEach(function (n) {
      var pai = n.parentNode;
      // Botão ou link que já tem nome (ex.: "✕" com aria-label "Fechar menu"): o símbolo é só visual.
      var rotulado = pai.closest && pai.closest('a[aria-label],button[aria-label],[role="button"][aria-label],a[aria-labelledby],button[aria-labelledby]');
      var partes = n.nodeValue.split(RE_SIMB);
      if (partes.length < 3) return;
      var frag = document.createDocumentFragment();
      partes.forEach(function (parte, i) {
        if (i % 2 === 0) { if (parte) frag.appendChild(document.createTextNode(parte)); return; }
        var info = SIMBOLOS[parte];
        var span = document.createElement('span');
        span.textContent = parte;
        span.setAttribute('data-a11y-sym', info[0]);
        if (info[1] || rotulado) {
          span.setAttribute('aria-hidden', 'true');
        } else {
          span.setAttribute('role', 'img');
          span.setAttribute('aria-label', info[0]);
        }
        frag.appendChild(span);
      });
      pai.replaceChild(frag, n);
    });
  }

  /* Dica visível (modo "descrição dos símbolos"): símbolos, ícones com nome e imagens. */
  var tip;
  function alvoDescricao(el) {
    if (!el || !el.closest) return null;
    var sym = el.closest('[data-a11y-sym]');
    if (sym) return sym.getAttribute('data-a11y-sym');
    var img = el.closest('img[alt]');
    if (img && img.alt.trim()) return 'Imagem: ' + img.alt.trim();
    var vid = el.closest('video[aria-label],[role="img"][aria-label]');
    if (vid) return vid.getAttribute('aria-label');
    var icone = el.closest('a,button,[role="button"]');
    if (icone && !icone.closest('.a11y-panel')) {
      var texto = (icone.innerText || '').trim();
      var nome = nomeVisivel(icone);
      // Só quando o nome não aparece escrito: ícones de redes, botão do WhatsApp em tela pequena etc.
      if (nome && (!texto || texto.length <= 2 || nome.toLowerCase().indexOf(texto.toLowerCase()) < 0 && icone.querySelector('svg,img'))) return nome;
    }
    return null;
  }
  function mostraTip(el, x, y) {
    if (!estado.desc) return escondeTip();
    var txt = alvoDescricao(el);
    if (!txt) return escondeTip();
    if (!tip) {
      tip = document.createElement('div');
      tip.className = 'a11y-tip';
      tip.setAttribute('role', 'tooltip');
      tip.setAttribute('aria-hidden', 'true');
      document.body.appendChild(tip);
    }
    tip.textContent = txt;
    tip.classList.add('on');
    var r = tip.getBoundingClientRect();
    var left = Math.min(Math.max(8, x + 14), innerWidth - r.width - 8);
    var top = y + 18 + r.height > innerHeight ? y - r.height - 12 : y + 18;
    tip.style.left = left + 'px';
    tip.style.top = Math.max(8, top) + 'px';
  }
  function escondeTip() { if (tip) tip.classList.remove('on'); }

  /* ------------------------------------------------------------ ordem dos títulos */
  // Títulos que pulam nível (um h4 logo depois de um h2) confundem quem navega por títulos no leitor de
  // tela. Sem mudar a aparência, o nível anunciado passa a ser o próximo da sequência (aria-level).
  function ordenaTitulos() {
    var anterior = 0;
    document.querySelectorAll('h1,h2,h3,h4,h5,h6,[role="heading"]').forEach(function (h) {
      if (h.closest('.a11y-panel,[aria-hidden="true"]') || !(h.offsetWidth || h.offsetHeight || h.getClientRects().length)) return;
      var nivel = +(h.getAttribute('aria-level') || (/^H[1-6]$/.test(h.nodeName) ? h.nodeName[1] : 2));
      if (anterior && nivel > anterior + 1) {
        nivel = anterior + 1;
        h.setAttribute('aria-level', String(nivel));
      }
      anterior = nivel;
    });
  }

  /* ------------------------------------------------------------ pausar animações */
  var pausados = [];
  function pausaMidia(parar) {
    if (parar) {
      document.querySelectorAll('video').forEach(function (v) {
        if (!v.paused && (v.loop || v.autoplay || v.muted)) { v.pause(); pausados.push(v); }
      });
    } else {
      pausados.forEach(function (v) { try { v.play(); } catch (e) {} });
      pausados = [];
    }
  }

  /* ------------------------------------------------------------ painel */
  // Logotipo de acessibilidade da ONU (2015): figura de braços abertos num círculo, para toda forma de
  // acessibilidade (informação, comunicação e espaço físico), não só a cadeira de rodas.
  var ICONE = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="10.4" fill="none" stroke="currentColor" stroke-width="1.6"/><circle cx="12" cy="6.1" r="1.85" fill="currentColor"/><path d="M3.9 9.3c2.6.7 5.3 1 8.1 1s5.5-.3 8.1-1" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/><path d="M12 10.3v3.5M12 13.8l-3.1 6.6M12 13.8l3.1 6.6" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  var OPCOES = [
    ['hc', 'Alto contraste', '<circle cx="12" cy="12" r="9"/><path d="M12 3v18" /><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/>'],
    ['links', 'Destacar links', '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>'],
    ['esp', 'Espaçar o texto', '<path d="M4 6h16M4 12h16M4 18h16"/><path d="M2 9l2-3 2 3M2 15l2 3 2-3"/>'],
    ['stop', 'Pausar animações', '<rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/>'],
    ['desc', 'Descrição dos símbolos', '<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><path d="M12 7.5v.01"/>']
  ];

  function monta() {
    descreveSimbolos(document.body);
    ordenaTitulos();

    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'a11y-btn';
    btn.id = 'a11y-btn';
    btn.setAttribute('aria-label', 'Recursos de acessibilidade');
    btn.setAttribute('aria-expanded', 'false');
    btn.setAttribute('aria-controls', 'a11y-panel');
    btn.setAttribute('data-a11y-sym', 'Recursos de acessibilidade: contraste, texto, Libras');
    btn.innerHTML = ICONE;

    var painel = document.createElement('div');
    painel.className = 'a11y-panel';
    painel.id = 'a11y-panel';
    painel.setAttribute('role', 'dialog');
    painel.setAttribute('aria-modal', 'false');
    painel.setAttribute('aria-labelledby', 'a11y-titulo');
    var h = '<div class="a11y-head"><h2 id="a11y-titulo">Acessibilidade</h2>' +
      '<button type="button" class="a11y-close" aria-label="Fechar recursos de acessibilidade">✕</button></div>' +
      '<div class="a11y-grid">';
    h += '<button type="button" class="a11y-opt a11y-libras-btn" data-acao="libras" aria-describedby="a11y-libras-txt">' +
      '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M8 13V5.5a1.5 1.5 0 0 1 3 0V12"/><path d="M11 11.5v-7a1.5 1.5 0 0 1 3 0V12"/><path d="M14 6.5a1.5 1.5 0 0 1 3 0V13"/><path d="M17 9a1.5 1.5 0 0 1 3 0v5a7 7 0 0 1-7 7h-1.5a6 6 0 0 1-4.6-2.2L4 15a1.6 1.6 0 0 1 2.4-2.1L8 14.5"/></svg>' +
      '<span><b>Traduzir textos para Libras</b><small>VLibras, do governo federal</small></span></button>';
    OPCOES.forEach(function (o) {
      h += '<button type="button" class="a11y-opt" data-modo="' + o[0] + '" aria-pressed="false">' +
        '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">' + o[2] + '</svg>' + o[1] + '</button>';
    });
    h += '<div class="a11y-fs" role="group" aria-label="Tamanho do texto"><span aria-hidden="true">Tamanho do texto</span><div>' +
      '<button type="button" data-fs="0" aria-label="Texto normal">A</button>' +
      '<button type="button" data-fs="1" aria-label="Texto grande">A+</button>' +
      '<button type="button" data-fs="2" aria-label="Texto maior">A++</button>' +
      '<button type="button" data-fs="3" aria-label="Texto muito grande">A+++</button></div></div>';
    h += '</div>' +
      '<p class="a11y-libras" id="a11y-libras-txt"><strong>Libras nos textos e nas pessoas</strong>' +
      'O VLibras, do governo federal, traduz os textos do site para Libras com um avatar: abra o tradutor e clique em um texto. ' +
      'Nos vídeos e nos eventos ao vivo, a tradução é sempre feita por intérpretes de Libras. ' +
      '<a href="/acessibilidade/">Saiba por quê</a></p>' +
      '<div class="a11y-foot"><a href="/acessibilidade/">Declaração de acessibilidade</a>' +
      '<button type="button" class="a11y-reset">Restaurar padrão</button></div>' +
      '<p class="a11y-sr" aria-live="polite" id="a11y-status"></p>';
    painel.innerHTML = h;

    // Dentro de um <aside> com nome: todo conteúdo da página fica numa área marcada (landmark).
    var raiz = document.createElement('aside');
    raiz.className = 'a11y-root';
    raiz.setAttribute('aria-label', 'Recursos de acessibilidade');
    raiz.appendChild(btn);
    raiz.appendChild(painel);
    // Logo depois do "Pular para o conteúdo": quem usa teclado chega à barra no segundo Tab.
    var pular = document.querySelector('.skip-link');
    if (pular && pular.parentNode === document.body) document.body.insertBefore(raiz, pular.nextSibling);
    else document.body.insertBefore(raiz, document.body.firstChild);

    var status = painel.querySelector('#a11y-status');
    function sincroniza() {
      painel.querySelectorAll('[data-modo]').forEach(function (b) {
        b.setAttribute('aria-pressed', estado[b.getAttribute('data-modo')] ? 'true' : 'false');
      });
      painel.querySelectorAll('[data-fs]').forEach(function (b) {
        b.setAttribute('aria-pressed', String(+b.getAttribute('data-fs') === (estado.fs || 0)));
      });
    }
    function anuncia(t) { status.textContent = ''; setTimeout(function () { status.textContent = t; }, 30); }

    function abre() {
      painel.classList.add('open');
      btn.setAttribute('aria-expanded', 'true');
      painel.querySelector('.a11y-opt').focus();
    }
    function fecha(devolveFoco) {
      painel.classList.remove('open');
      btn.setAttribute('aria-expanded', 'false');
      if (devolveFoco) btn.focus();
    }
    btn.addEventListener('click', function () { painel.classList.contains('open') ? fecha(false) : abre(); });
    painel.querySelector('.a11y-close').addEventListener('click', function () { fecha(true); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && painel.classList.contains('open')) fecha(true);
    });
    document.addEventListener('click', function (e) {
      if (painel.classList.contains('open') && !painel.contains(e.target) && !btn.contains(e.target)) fecha(false);
    });

    painel.addEventListener('click', function (e) {
      var b = e.target.closest('button');
      if (!b) return;
      var modo = b.getAttribute('data-modo');
      if (modo) {
        estado[modo] = !estado[modo];
        if (modo === 'stop') pausaMidia(estado.stop);
        if (modo === 'desc' && !estado.desc) escondeTip();
        anuncia(b.textContent.trim() + (estado[modo] ? ' ativado' : ' desativado'));
      } else if (b.hasAttribute('data-fs')) {
        estado.fs = +b.getAttribute('data-fs');
        anuncia(b.getAttribute('aria-label'));
      } else if (b.getAttribute('data-acao') === 'libras') {
        anuncia('Abrindo o tradutor de Libras');
        abreVLibras(function (ok) {
          if (ok) { fecha(false); anuncia('Tradutor de Libras aberto. Clique em um texto da página para ver a tradução.'); }
          else anuncia('Não foi possível abrir o tradutor de Libras agora. Tente de novo em instantes.');
        });
        return;
      } else if (b.classList.contains('a11y-reset')) {
        if (estado.stop) pausaMidia(false);
        estado = {};
        anuncia('Configurações de acessibilidade restauradas');
      } else return;
      salva();
      aplica();
      sincroniza();
    });
    sincroniza();
    if (estado.stop) pausaMidia(true);

    // Dica do modo "descrição dos símbolos"
    document.addEventListener('mouseover', function (e) { mostraTip(e.target, e.clientX, e.clientY); }, { passive: true });
    document.addEventListener('mouseout', function (e) { if (!e.relatedTarget) escondeTip(); }, { passive: true });
    document.addEventListener('focusin', function (e) {
      var r = e.target.getBoundingClientRect ? e.target.getBoundingClientRect() : { left: 0, bottom: 0 };
      mostraTip(e.target, r.left, r.bottom);
    });
    document.addEventListener('focusout', escondeTip);
    addEventListener('scroll', escondeTip, { passive: true });

    // Conteúdo que entra depois (cards de busca, filtros, modais): descreve os símbolos novos também.
    if ('MutationObserver' in window) {
      var fila = [];
      var agendado = false;
      new MutationObserver(function (lista) {
        lista.forEach(function (m) {
          m.addedNodes.forEach(function (n) {
            if (n.nodeType === 1 && !n.closest('.a11y-panel,[id^="vlibras"],[vw]')) fila.push(n);
          });
        });
        if (fila.length && !agendado) {
          agendado = true;
          setTimeout(function () {
            var novos = fila.splice(0).filter(function (n) { return n.isConnected; });
            novos.forEach(descreveSimbolos);
            if (estado.hc && novos.length) marcaFundos(novos);
            agendado = false;
            if (estado.stop) pausaMidia(true);
          }, 120);
        }
      }).observe(document.body, { childList: true, subtree: true });
    }

    if (vlibrasEstavaAberto()) carregaVLibras();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', monta);
  else monta();
})();
