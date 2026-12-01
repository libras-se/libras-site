/**
 * Bloco "Novidades" (<!-- LSE:NEWS -->, gerado por tools/seo/novidades.py): inscrição por e-mail.
 *
 * - Envia ao CRM pelo LibrasLead.send (formType "waitlist", serviço "Novidades Libras"), com o
 *   consentimento de e-mail marketing: é o que a campanha de e-mail da api usa para escolher quem recebe.
 * - Quem já se inscreveu (localStorage) vê a confirmação no lugar do formulário.
 * - GA4: sign_up com method "novidades_email" (separado do generate_lead dos orçamentos).
 * - O vídeo do sinal só carrega quando a faixa aparece na tela (e não toca com movimento reduzido).
 */
(function () {
	'use strict';

	var KEY = 'librasse_news';
	var TEXT_VERSION = 'novidades-v1-2026-12';
	var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

	function area() {
		var p = window.location.pathname.split('/')[1] || '';
		if (p === 'blog' || p === 'autor' || p === 'autora') return 'blog';
		return p || 'home';
	}

	function ga(name, params) {
		if (typeof window.gtag === 'function') window.gtag('event', name, params);
	}

	function inscrito() {
		try {
			return window.localStorage.getItem(KEY) === '1';
		} catch (e) {
			return false;
		}
	}

	function marcaInscrito() {
		try {
			window.localStorage.setItem(KEY, '1');
		} catch (e) {
			/* storage bloqueado: só não lembra na próxima página */
		}
	}

	function confirma(sec, msg) {
		var ok = sec.querySelector('.lse-news-ok');
		ok.querySelector('span').textContent = msg;
		ok.hidden = false;
		sec.classList.add('is-ok');
	}

	function video(sec) {
		var v = sec.querySelector('video[data-src]');
		if (!v || !('IntersectionObserver' in window)) return;
		if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
		var o = new IntersectionObserver(
			function (es) {
				es.forEach(function (e) {
					if (e.isIntersecting) {
						if (!v.src) v.src = v.dataset.src;
						var p = v.play();
						if (p && p.catch) p.catch(function () {});
					} else {
						v.pause();
					}
				});
			},
			{ threshold: 0.3 },
		);
		o.observe(v);
	}

	function init(sec) {
		video(sec);
		if (inscrito()) {
			confirma(sec, sec.dataset.ja);
			return;
		}
		var form = sec.querySelector('form');
		var input = form.querySelector('input[type=email]');
		var hp = form.querySelector('input[name=website]');
		var btn = form.querySelector('button');
		var err = sec.querySelector('.lse-news-err');
		var rotulo = btn.textContent;
		var enviando = false;
		var visto = false;

		function erro(msg) {
			err.textContent = msg;
			err.hidden = !msg;
			if (msg) input.setAttribute('aria-invalid', 'true');
			else input.removeAttribute('aria-invalid');
		}

		input.addEventListener('input', function () {
			if (!err.hidden) erro('');
		});
		input.addEventListener('focus', function () {
			if (visto) return;
			visto = true;
			ga('form_start', { form_id: 'novidades-email', area: area() });
		});

		form.addEventListener('submit', function (e) {
			e.preventDefault();
			if (enviando) return;
			var email = input.value.trim();
			if (!EMAIL_RE.test(email)) {
				erro(sec.dataset.invalido);
				input.focus();
				return;
			}
			if (!window.LibrasLead || typeof window.LibrasLead.send !== 'function') {
				erro(sec.dataset.falha);
				return;
			}
			erro('');
			enviando = true;
			btn.disabled = true;
			btn.textContent = sec.dataset.enviando;
			window.LibrasLead.send({
				formId: 'novidades-email',
				formType: 'waitlist',
				website: hp && hp.value ? hp.value : undefined,
				contact: { email: email },
				consent: { privacyPolicyAccepted: true, marketingEmail: true, consentTextVersion: TEXT_VERSION },
				request: { service: 'Novidades Libras', additionalData: { area: area(), origem: 'faixa-novidades' } },
			}).then(function (ok) {
				enviando = false;
				btn.disabled = false;
				btn.textContent = rotulo;
				if (!ok) {
					erro(sec.dataset.falha);
					return;
				}
				marcaInscrito();
				confirma(sec, sec.dataset.ok);
				ga('sign_up', { method: 'novidades_email', area: area() });
			});
		});
	}

	function start() {
		var secs = document.querySelectorAll('.lse-news');
		for (var i = 0; i < secs.length; i++) init(secs[i]);
	}

	if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
	else start();
})();
