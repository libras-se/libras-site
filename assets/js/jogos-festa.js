/* Festa dos joguinhos da LIBRAS.SE: confete no fim de uma partida que deu certo e brilhos nos acertos.
   Uso: JogosFesta.confete()  ·  JogosFesta.estouro(elemento)  ·  JogosFesta.brilhos(elemento, quantos)
   Nada roda com "reduzir movimento" do sistema nem com "pausar animações" da barra de acessibilidade. */
(function () {
	var CORES = ["#4fd1c5", "#81e6d9", "#1aa8b0", "#14767c", "#fbbf24", "#f472b6", "#22c55e", "#ffffff"];
	var CSS =
		".jf-chuva{position:fixed;inset:0;pointer-events:none;z-index:1300;overflow:hidden}" +
		".jf-p{position:absolute;top:-24px;will-change:transform;animation:jfCai var(--t) cubic-bezier(.25,.6,.45,1) var(--d) forwards}" +
		"@keyframes jfCai{0%{transform:translate3d(0,0,0) rotate(0)}100%{transform:translate3d(var(--x),110vh,0) rotate(var(--r))}}" +
		".jf-estouro{position:absolute;pointer-events:none;z-index:5;width:0;height:0}" +
		".jf-e{position:absolute;left:0;top:0;width:12px;height:12px;margin:-6px 0 0 -6px;animation:jfVoa .8s cubic-bezier(.2,.8,.3,1) forwards}" +
		"@keyframes jfVoa{0%{transform:translate(0,0) scale(.2);opacity:1}70%{opacity:1}100%{transform:translate(var(--x),var(--y)) scale(1) rotate(90deg);opacity:0}}" +
		".jf-b{position:absolute;width:var(--s);height:var(--s);pointer-events:none;opacity:0;animation:jfPisca var(--t) ease-in-out var(--d) infinite}" +
		"@keyframes jfPisca{0%,100%{opacity:0;transform:scale(.3) rotate(0)}50%{opacity:1;transform:scale(1) rotate(45deg)}}" +
		"@media (prefers-reduced-motion:reduce){.jf-b{display:none}}" +
		"html.a11y-stop .jf-b,html.a11y-stop .jf-chuva,html.a11y-stop .jf-estouro{display:none}" +
		".jf-dlg{margin:auto;border:none;padding:0;background:transparent;max-width:min(420px,calc(100vw - 32px));width:100%;overflow:visible}" +
		".jf-dlg::backdrop{background:rgba(14,53,56,.55);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px)}" +
		".jf-dlg[open] .jf-cx{animation:jfEntra .55s cubic-bezier(.34,1.56,.64,1)}" +
		"@keyframes jfEntra{from{transform:scale(.6) translateY(30px);opacity:0}to{transform:none;opacity:1}}" +
		".jf-cx{position:relative;background:#fff;border-radius:30px;padding:64px 28px 26px;text-align:center;box-shadow:0 30px 80px rgba(10,34,37,.35);font-family:'M',system-ui,sans-serif}" +
		".jf-ico{position:absolute;left:50%;top:-52px;width:104px;transform:translateX(-50%);filter:drop-shadow(0 14px 26px rgba(20,118,124,.4))}" +
		".jf-cx h2{font-size:2rem;font-weight:900;letter-spacing:-.03em;line-height:1.1;margin:0 0 8px;background:linear-gradient(110deg,#0e3538 20%,#1aa8b0 45%,#0e3538 70%);background-size:250% 100%;-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;animation:jfTit 3s ease-in-out infinite}" +
		"@keyframes jfTit{0%{background-position:100% 0}60%,100%{background-position:0 0}}" +
		".jf-cx p{font-size:.95rem;font-weight:300;color:#3d6063;line-height:1.55;margin:0 0 20px}" +
		".jf-acoes{display:flex;flex-direction:column;gap:10px}" +
		".jf-acoes button,.jf-acoes a{font-family:inherit;font-size:.9rem;font-weight:700;border-radius:999px;padding:13px 20px;cursor:pointer;text-decoration:none;border:none}" +
		".jf-acoes .jf-1{background:linear-gradient(135deg,#0e3538,#2a6069);color:#fff;box-shadow:0 6px 18px rgba(10,34,37,.25)}" +
		".jf-acoes .jf-w{background:#15803d;color:#fff}" +
		".jf-acoes .jf-2{background:transparent;color:#14767c;border:1.5px solid rgba(20,118,124,.25)}" +
		".jf-acoes :focus-visible{outline:3px solid #4fd1c5;outline-offset:2px}";
	var ESTRELA =
		'<svg viewBox="-6 -6 12 12" width="100%" height="100%" aria-hidden="true" focusable="false"><path fill="COR" d="M0-6C.6-1.6 1.6-.6 6 0C1.6.6.6 1.6 0 6C-.6 1.6-1.6.6-6 0C-1.6-.6-.6-1.6 0-6Z"/></svg>';

	function quieto() {
		return (
			(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches) ||
			document.documentElement.classList.contains("a11y-stop")
		);
	}
	function estilo() {
		if (document.getElementById("jf-css")) return;
		var s = document.createElement("style");
		s.id = "jf-css";
		s.textContent = CSS;
		document.head.appendChild(s);
	}
	function sorte(a, b) {
		return a + Math.random() * (b - a);
	}
	function cor() {
		return CORES[Math.floor(Math.random() * CORES.length)];
	}

	function confete(qtd, alvo) {
		if (quieto()) return;
		estilo();
		var chuva = document.createElement("div");
		chuva.className = "jf-chuva";
		chuva.setAttribute("aria-hidden", "true");
		var n = qtd || (innerWidth < 600 ? 90 : 160);
		for (var i = 0; i < n; i++) {
			var p = document.createElement("i");
			p.className = "jf-p";
			var w = sorte(6, 12);
			var forma = Math.random();
			p.style.cssText =
				"left:" + sorte(0, 100) + "%;width:" + w + "px;height:" + (forma < 0.5 ? w * 0.45 : w) + "px;" +
				"background:" + cor() + ";border-radius:" + (forma > 0.8 ? "50%" : "2px") + ";" +
				"--x:" + sorte(-140, 140) + "px;--r:" + sorte(-900, 900) + "deg;--t:" + sorte(2.2, 3.6) + "s;--d:" + sorte(0, 0.7) + "s";
			chuva.appendChild(p);
		}
		(alvo || document.body).appendChild(chuva);
		setTimeout(function () {
			chuva.remove();
		}, 4600);
	}

	function estouro(el, qtd) {
		if (!el || quieto()) return;
		estilo();
		var r = el.getBoundingClientRect();
		var box = document.createElement("div");
		box.className = "jf-estouro";
		box.setAttribute("aria-hidden", "true");
		box.style.left = r.left + scrollX + r.width / 2 + "px";
		box.style.top = r.top + scrollY + r.height / 2 + "px";
		var n = qtd || 12;
		for (var i = 0; i < n; i++) {
			var a = (i / n) * Math.PI * 2 + sorte(-0.2, 0.2);
			var d = sorte(r.width * 0.45, r.width * 0.75 + 20);
			var e = document.createElement("i");
			e.className = "jf-e";
			e.innerHTML = ESTRELA.replace("COR", cor());
			e.style.cssText = "--x:" + Math.cos(a) * d + "px;--y:" + Math.sin(a) * d + "px;animation-delay:" + sorte(0, 0.08) + "s";
			box.appendChild(e);
		}
		document.body.appendChild(box);
		setTimeout(function () {
			box.remove();
		}, 900);
	}

	/* Brilhos que piscam devagar dentro de um elemento (posição relativa ou absoluta). */
	function brilhos(el, qtd, cores) {
		if (!el) return;
		estilo();
		var lista = cores || ["#ffffff", "#b2f5ea", "#81e6d9"];
		for (var i = 0; i < (qtd || 3); i++) {
			var b = document.createElement("i");
			b.className = "jf-b";
			b.setAttribute("aria-hidden", "true");
			b.innerHTML = ESTRELA.replace("COR", lista[i % lista.length]);
			b.style.cssText =
				"left:" + sorte(8, 86) + "%;top:" + sorte(8, 80) + "%;--s:" + sorte(7, 14) + "px;--t:" + sorte(2.4, 4.2) + "s;--d:-" + sorte(0, 4) + "s";
			el.appendChild(b);
		}
	}

	/* Janela de parabéns: JogosFesta.parabens({ titulo, texto, icone (HTML), jogar: fn, whatsapp: url })
	   Usa <dialog>: foco preso na janela, Esc fecha. "Ver meu resultado" fecha e volta para o placar. */
	function parabens(o) {
		estilo();
		var d = document.getElementById("jf-dlg");
		if (!d) {
			d = document.createElement("dialog");
			d.id = "jf-dlg";
			d.className = "jf-dlg";
			d.setAttribute("aria-labelledby", "jf-tit");
			d.addEventListener("click", function (e) {
				if (e.target === d) d.close();
			});
			document.body.appendChild(d);
		}
		d.innerHTML =
			'<div class="jf-cx">' + (o.icone ? '<div class="jf-ico" aria-hidden="true">' + o.icone + "</div>" : "") +
			'<h2 id="jf-tit">' + (o.titulo || "Parabéns!") + "</h2><p>" + (o.texto || "") + "</p>" +
			'<div class="jf-acoes"><button type="button" class="jf-1">Jogar de novo</button>' +
			(o.whatsapp ? '<a class="jf-w" href="' + o.whatsapp + '" target="_blank" rel="noopener noreferrer">Desafiar no WhatsApp</a>' : "") +
			'<button type="button" class="jf-2">Ver meu resultado</button></div></div>';
		d.querySelector(".jf-1").addEventListener("click", function () {
			d.close();
			if (o.jogar) o.jogar();
		});
		d.querySelector(".jf-2").addEventListener("click", function () {
			d.close();
		});
		if (d.showModal) d.showModal();
		else d.setAttribute("open", "");
		confete(null, d);
	}

	window.JogosFesta = { confete: confete, estouro: estouro, brilhos: brilhos, parabens: parabens };
})();
