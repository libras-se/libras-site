/*
 * Ranking dos Jogos em Libras (site e app "Jogos em Libras" usam a mesma conta e o mesmo placar).
 *
 * A página leva <section class="rk-sec" id="ranking" data-jogo="quiz"> e este script, que monta
 * o quadro (top 10 da semana, do mês ou geral) e o login por e-mail + código.
 *
 * O jogo avisa o ranking assim:
 *   LseRanking.start('quiz', tema)          ao começar a partida (o relógio é o do servidor)
 *   LseRanking.finish({ correct: 8 })       ao terminar; a pontuação é calculada na api
 * Resultado por jogo: sinal-do-dia {won, attempts} · memoria {moves} · quiz e datilologia {correct}.
 *
 * Sem login, start/finish não fazem nada além de convidar a pessoa a entrar no ranking.
 */
(function () {
	'use strict';

	var API = 'https://api.libras.se/v1';
	try {
		// Teste local: localStorage['lse-jogos-api'] = 'http://localhost:7790/v1' (só em localhost).
		var dev = localStorage.getItem('lse-jogos-api');
		if (dev && /^(localhost|127\.0\.0\.1)$/.test(location.hostname)) API = dev;
	} catch (e) {}

	// No app "Jogos em Libras" (Capacitor) a partida é marcada como ios/android; no navegador, site.
	var CLIENTE = window.Capacitor && window.Capacitor.getPlatform ? window.Capacitor.getPlatform() : 'site';
	if (CLIENTE === 'web') CLIENTE = 'site';
	var K_TOKEN = 'lse-jogos-token';
	var K_PLAYER = 'lse-jogos-player';
	var JOGOS = {
		'sinal-do-dia': 'Sinal do dia',
		memoria: 'Jogo da memória',
		quiz: 'Quiz de Libras',
		datilologia: 'Desafio da datilologia',
	};
	var PERIODOS = { semana: 'Semana', mes: 'Mês', geral: 'Geral' };

	function ls(k, v) {
		try {
			if (v === undefined) return localStorage.getItem(k);
			if (v === null) localStorage.removeItem(k);
			else localStorage.setItem(k, v);
		} catch (e) {
			return null;
		}
	}
	function token() {
		return ls(K_TOKEN);
	}
	function player() {
		try {
			return JSON.parse(ls(K_PLAYER) || 'null');
		} catch (e) {
			return null;
		}
	}
	function ga(name, params) {
		if (typeof window.gtag === 'function') window.gtag('event', name, params || {});
	}

	function api(method, path, body) {
		var h = { Accept: 'application/json' };
		if (body) h['Content-Type'] = 'application/json';
		var t = token();
		if (t) h.Authorization = 'Bearer ' + t;
		return fetch(API + path, { method: method, headers: h, body: body ? JSON.stringify(body) : undefined })
			.then(function (r) {
				return r.json().then(
					function (j) {
						if (r.status === 401 && t) sair(true);
						return j;
					},
					function () {
						return { success: false, safeMessage: 'Não foi possível falar com o servidor.' };
					},
				);
			})
			.catch(function () {
				return { success: false, safeMessage: 'Sem conexão. Tente de novo em instantes.' };
			});
	}

	function el(tag, attrs, kids) {
		var n = document.createElement(tag);
		if (attrs)
			Object.keys(attrs).forEach(function (k) {
				if (k === 'text') n.textContent = attrs[k];
				else if (k === 'html') n.innerHTML = attrs[k];
				else if (k.slice(0, 2) === 'on') n.addEventListener(k.slice(2), attrs[k]);
				else n.setAttribute(k, attrs[k]);
			});
		(kids || []).forEach(function (c) {
			if (c) n.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
		});
		return n;
	}
	/** "Maria S." já termina em ponto; "Joab" ganha um. */
	function fimFrase(t) {
		return /[.!?]$/.test(t) ? t : t + '.';
	}
	function pts(n) {
		return n.toLocaleString('pt-BR') + (n === 1 ? ' ponto' : ' pontos');
	}

	var sec, jogo, estado = { escopo: 'jogo', periodo: 'semana' }, partida = null, ultimoJogo = null;
	var lista, meuLugar, conta, aviso;

	/* ---------- Quadro ---------- */

	function seg(rotulo, opcoes, atual, onPick) {
		var id = 'rk-l-' + Math.random().toString(36).slice(2, 7);
		var g = el('div', { class: 'rk-seg', role: 'group', 'aria-labelledby': id });
		opcoes.forEach(function (o) {
			g.appendChild(
				el('button', {
					type: 'button',
					'aria-pressed': o[0] === atual ? 'true' : 'false',
					text: o[1],
					onclick: function () {
						Array.prototype.forEach.call(g.children, function (b) {
							b.setAttribute('aria-pressed', b === this ? 'true' : 'false');
						}, this);
						onPick(o[0]);
					},
				}),
			);
		});
		return el('div', { class: 'rk-filtro' }, [el('span', { class: 'rk-sr', id: id, text: rotulo }), g]);
	}

	function carregar() {
		var g = estado.escopo === 'jogo' && jogo !== 'todos' ? jogo : 'todos';
		lista.setAttribute('aria-busy', 'true');
		api('GET', '/games/leaderboard?game=' + g + '&period=' + estado.periodo).then(function (r) {
			lista.removeAttribute('aria-busy');
			lista.innerHTML = '';
			if (!r.success) {
				lista.appendChild(el('li', { class: 'rk-vazio', text: r.safeMessage || 'Não foi possível carregar o ranking.' }));
				meuLugar.textContent = '';
				return;
			}
			var d = r.data;
			if (!d.entries.length) {
				lista.appendChild(
					el('li', { class: 'rk-vazio', text: 'Ninguém pontuou ainda neste período. Que tal ser o primeiro lugar?' }),
				);
			}
			d.entries.forEach(function (e) {
				var medalha = e.rank <= 3 ? ' rk-m' + e.rank : '';
				lista.appendChild(
					el('li', { class: 'rk-item' + medalha + (e.me ? ' rk-eu' : '') }, [
						el('span', { class: 'rk-pos', text: e.rank + 'º' }),
						el('span', { class: 'rk-nome', text: e.name + (e.me ? ' (você)' : '') }),
						el('span', { class: 'rk-pts', text: pts(e.total) }),
					]),
				);
			});
			if (d.me) meuLugar.textContent = 'Sua posição: ' + d.me.rank + 'º lugar, com ' + pts(d.me.total) + '.';
			else meuLugar.textContent = token() ? 'Você ainda não pontuou neste período.' : '';
		});
	}

	/* ---------- Conta ---------- */

	function msg(alvo, texto, tipo) {
		alvo.textContent = texto || '';
		alvo.className = 'rk-msg' + (tipo ? ' rk-' + tipo : '');
	}

	function telaConta() {
		conta.innerHTML = '';
		var p = player();
		if (p && token()) return telaLogado(p);
		telaEmail();
	}

	function telaEmail(previo) {
		conta.innerHTML = '';
		var m = el('p', { class: 'rk-msg', role: 'status' });
		var nome = el('input', { id: 'rk-nome', name: 'name', type: 'text', autocomplete: 'name', required: '', maxlength: '60', placeholder: 'Seu nome' });
		var email = el('input', { id: 'rk-email', name: 'email', type: 'email', autocomplete: 'email', required: '', maxlength: '254', placeholder: 'voce@email.com', inputmode: 'email' });
		var novidades = el('input', { id: 'rk-nov', type: 'checkbox' });
		var hp = el('input', { type: 'text', name: 'website', tabindex: '-1', autocomplete: 'off', class: 'rk-hp', 'aria-hidden': 'true' });
		var btn = el('button', { type: 'submit', class: 'rk-btn', text: 'Receber código' });
		if (previo) {
			nome.value = previo.name || '';
			email.value = previo.email || '';
		}
		var form = el('form', { class: 'rk-form', novalidate: '' }, [
			el('h3', { class: 'rk-h3', text: 'Entre no ranking' }),
			el('p', { class: 'rk-p', text: 'Seus pontos são registrados depois que você confirma o e-mail com o código que enviamos, e ficam no mural do ranking. Valem no site e no app Jogos em Libras.' }),
			el('label', { for: 'rk-nome', text: 'Nome' }),
			nome,
			el('label', { for: 'rk-email', text: 'E-mail' }),
			email,
			el('label', { class: 'rk-check', for: 'rk-nov' }, [novidades, el('span', { text: 'Quero receber novidades da LIBRAS.SE por e-mail' })]),
			hp,
			btn,
			m,
			el('p', { class: 'rk-mini', html: 'Seu e-mail não aparece no ranking: mostramos só o primeiro nome e a inicial do sobrenome. <a href="https://libras.se/politica/#jogos">Política de privacidade</a>.' }),
		]);
		form.addEventListener('submit', function (e) {
			e.preventDefault();
			var dados = { name: nome.value.trim(), email: email.value.trim(), marketingOptIn: novidades.checked, website: hp.value || undefined };
			if (dados.name.length < 2) return msg(m, 'Digite seu nome.', 'erro'), nome.focus();
			if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(dados.email)) return msg(m, 'Confira o e-mail digitado.', 'erro'), email.focus();
			btn.disabled = true;
			msg(m, 'Enviando o código...');
			api('POST', '/games/auth/code', dados).then(function (r) {
				btn.disabled = false;
				if (!r.success) return msg(m, r.safeMessage || 'Não foi possível enviar o código.', 'erro');
				ga('ranking_code_requested', { jogo: jogo });
				telaCodigo(dados);
			});
		});
		conta.appendChild(form);
	}

	function telaCodigo(dados) {
		conta.innerHTML = '';
		var m = el('p', { class: 'rk-msg', role: 'status' });
		var cod = el('input', { id: 'rk-cod', type: 'text', inputmode: 'numeric', autocomplete: 'one-time-code', maxlength: '6', pattern: '[0-9]{6}', required: '', class: 'rk-cod', placeholder: '000000' });
		var btn = el('button', { type: 'submit', class: 'rk-btn', text: 'Entrar' });
		var form = el('form', { class: 'rk-form', novalidate: '' }, [
			el('h3', { class: 'rk-h3', text: 'Confira seu e-mail' }),
			el('p', { class: 'rk-p' }, ['Enviamos um código de 6 números para ', el('b', { text: dados.email }), '. Ele vale por 10 minutos. Assim que você confirmar, suas próximas partidas passam a ser registradas no mural.']),
			el('label', { for: 'rk-cod', text: 'Código' }),
			cod,
			btn,
			m,
			el('p', { class: 'rk-mini' }, [
				el('button', { type: 'button', class: 'rk-link', text: 'Trocar e-mail', onclick: function () { telaEmail(dados); } }),
				' · ',
				el('button', {
					type: 'button',
					class: 'rk-link',
					text: 'Reenviar código',
					onclick: function () {
						msg(m, 'Reenviando...');
						api('POST', '/games/auth/code', dados).then(function (r) {
							msg(m, r.success ? 'Código reenviado.' : r.safeMessage || 'Não foi possível reenviar.', r.success ? 'ok' : 'erro');
						});
					},
				}),
			]),
		]);
		cod.addEventListener('input', function () {
			cod.value = cod.value.replace(/\D/g, '').slice(0, 6);
		});
		form.addEventListener('submit', function (e) {
			e.preventDefault();
			if (cod.value.length !== 6) return msg(m, 'O código tem 6 números.', 'erro'), cod.focus();
			btn.disabled = true;
			msg(m, 'Conferindo...');
			api('POST', '/games/auth/verify', { email: dados.email, code: cod.value, client: CLIENTE }).then(function (r) {
				btn.disabled = false;
				if (!r.success) return msg(m, r.safeMessage || 'Código inválido.', 'erro');
				ls(K_TOKEN, r.data.token);
				ls(K_PLAYER, JSON.stringify(r.data.player));
				ga('login', { method: 'jogos_ranking_email' });
				telaConta();
				carregar();
				avisar('Pronto! Você entrou no ranking como ' + fimFrase(r.data.player.displayName) + ' As próximas partidas já somam pontos.');
				if (ultimoJogo) ultimoJogo();
			});
		});
		conta.appendChild(form);
		cod.focus();
	}

	function telaLogado(p) {
		conta.innerHTML = '';
		var confirma = el('div', { class: 'rk-confirma', hidden: '' }, [
			el('p', { class: 'rk-p', text: 'Excluir apaga seu perfil e todos os seus pontos do mural, no site e no app. Não dá para desfazer.' }),
			el('button', {
				type: 'button',
				class: 'rk-btn rk-perigo',
				text: 'Excluir minha conta',
				onclick: function () {
					api('DELETE', '/games/me').then(function (r) {
						if (!r.success) return avisar(r.safeMessage || 'Não foi possível excluir agora.');
						sair(true);
						avisar('Sua conta e seus pontos foram excluídos.');
					});
				},
			}),
			el('button', { type: 'button', class: 'rk-link', text: 'Cancelar', onclick: function () { confirma.hidden = true; } }),
		]);
		conta.appendChild(
			el('div', { class: 'rk-logado' }, [
				el('h3', { class: 'rk-h3', text: 'Você está no ranking' }),
				el('p', { class: 'rk-p' }, ['Aparece como ', el('b', { text: p.displayName }), (/\.$/.test(p.displayName) ? '' : '.') + ' Cada partida terminada soma pontos.']),
				el('ul', { class: 'rk-regras' }, [
					el('li', { text: 'Sinal do dia: até 120 pontos, uma vez por dia' }),
					el('li', { text: 'Quiz: 10 por acerto' }),
					el('li', { text: 'Memória: até 10 por par, menos jogadas valem mais' }),
					el('li', { text: 'Datilologia: 10 por acerto, em dobro no difícil' }),
				]),
				el('p', { class: 'rk-mini' }, [
					el('button', { type: 'button', class: 'rk-link', text: 'Sair', onclick: function () { api('POST', '/games/auth/logout').then(function () { sair(true); }); } }),
					' · ',
					el('button', { type: 'button', class: 'rk-link', text: 'Excluir conta', onclick: function () { confirma.hidden = false; } }),
				]),
				confirma,
			]),
		);
	}

	function sair(recarregar) {
		ls(K_TOKEN, null);
		ls(K_PLAYER, null);
		partida = null;
		if (recarregar && conta) {
			telaConta();
			carregar();
		}
	}

	function avisar(texto) {
		if (aviso) aviso.textContent = texto;
	}

	/* ---------- Ganchos dos jogos ---------- */

	function nota(html) {
		var end = document.getElementById('end-p');
		var n = document.getElementById('rk-nota');
		if (!end) {
			// Página sem tela de fim própria (Sinal do dia): o aviso vai para o quadro.
			var tmp = document.createElement('div');
			tmp.innerHTML = html;
			return avisar(tmp.textContent.replace(/\s*Ver ranking\.?$/, '.'));
		}
		if (!n) {
			n = el('p', { id: 'rk-nota', class: 'rk-nota' });
			end.parentNode.insertBefore(n, end.nextSibling);
		}
		n.innerHTML = html;
	}

	function start(game, mode) {
		partida = null;
		var n = document.getElementById('rk-nota');
		if (n) n.remove();
		if (!token()) return Promise.resolve(null);
		partida = api('POST', '/games/plays', { game: game, mode: mode ? String(mode) : undefined, client: CLIENTE }).then(function (r) {
			return r.success ? r.data.playId : null;
		});
		return partida;
	}

	function finish(result) {
		if (token() && !partida) return Promise.resolve(null);
		if (!token()) {
			nota('Esta partida não foi registrada. <a href="#ranking">Entre no ranking</a> e confirme seu e-mail: a partir daí seus pontos ficam no mural.');
			return Promise.resolve(null);
		}
		var p = partida;
		partida = null;
		return p.then(function (id) {
			if (!id) return null;
			return api('POST', '/games/plays/' + id + '/finish', result).then(function (r) {
				if (!r.success) {
					if (r.error === 'ALREADY_PLAYED' || r.error === 'ALREADY_FINISHED') return null;
					nota('Não conseguimos registrar esta partida no ranking.');
					return null;
				}
				var d = r.data;
				var txt = d.score > 0 ? '<b>+' + pts(d.score) + '</b> no ranking' : 'Esta partida não somou pontos';
				if (d.week) txt += '. Você está em <b>' + d.week.rank + 'º lugar</b> na semana. <a href="#ranking">Ver ranking</a>';
				nota(txt + '.');
				ga('ranking_score', { jogo: jogo, pontos: d.score });
				if (lista) carregar();
				return d;
			});
		});
	}

	/** O jogo pode registrar o que fazer quando a pessoa entra no meio da partida (ex.: abrir partida nova). */
	function onLogin(fn) {
		ultimoJogo = fn;
	}

	/* ---------- Montagem ---------- */

	function montar() {
		sec = document.querySelector('.rk-sec[data-jogo]');
		if (!sec) return;
		jogo = sec.getAttribute('data-jogo');
		var corpo = sec.querySelector('.rk-corpo');
		if (!corpo) return;
		lista = el('ol', { class: 'rk-lista', 'aria-label': 'Classificação' });
		meuLugar = el('p', { class: 'rk-eu-linha', role: 'status' });
		aviso = el('p', { class: 'rk-aviso', role: 'status', 'aria-live': 'polite' });
		conta = el('div', { class: 'rk-conta' });
		var quadro = el('div', { class: 'rk-quadro' }, [
			el('div', { class: 'rk-filtros' }, [
				jogo === 'todos' ? null : seg('Jogo', [['jogo', JOGOS[jogo] || 'Este jogo'], ['todos', 'Todos os jogos']], estado.escopo, function (v) {
					estado.escopo = v;
					carregar();
				}),
				seg('Período', Object.keys(PERIODOS).map(function (k) { return [k, PERIODOS[k]]; }), estado.periodo, function (v) {
					estado.periodo = v;
					carregar();
				}),
			]),
			lista,
			meuLugar,
		]);
		corpo.innerHTML = '';
		corpo.appendChild(quadro);
		corpo.appendChild(conta);
		corpo.appendChild(aviso);
		telaConta();
		carregar();
	}

	window.LseRanking = { start: start, finish: finish, onLogin: onLogin, logado: function () { return !!token(); } };
	if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', montar);
	else montar();
})();
