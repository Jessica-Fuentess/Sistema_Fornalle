/* =====================================================================
   comum.js · Peças usadas por todas as telas da Central de Pessoas
   - cores das áreas, formatos brasileiros (R$ e números), ícones;
   - a FICHA da pessoa (abre por cima da tela, com linha do tempo);
   - as AÇÕES da ficha que gravam na planilha (promoção e férias).
   Depois de gravar, a ficha chama window.aoGravar(matrícula), se a tela tiver definido:
   assim cada tela decide o que atualizar (a inicial atualiza números e mapa; a de análises, o gráfico).
   ===================================================================== */

// Cor de cada área: os mesmos valores do identidade-visual.md (variáveis do CSS).
const COR_AREA = {
  "Operações": "var(--operacoes)", "Logística": "var(--logistica)", "Comercial": "var(--comercial)",
  "Financeiro": "var(--financeiro)", "Marketing": "var(--marketing)", "TI": "var(--ti)",
  "RH": "var(--rh)", "Qualidade": "var(--qualidade)",
};

// Formatos brasileiros: R$ 1.234,56 e 1.234.
const formatoReal = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const formatoInteiro = new Intl.NumberFormat("pt-BR");

function plural(qtd, singular, pluralTexto) {
  return `${formatoInteiro.format(qtd)} ${qtd === 1 ? singular : pluralTexto}`;
}

function normalizar(texto) {
  return texto.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

/* ---------- Ícones (SVG no próprio código, sem internet) ---------- */
const ICONE = {
  // Triângulo de atenção: férias vencidas.
  vencida: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4 2.8 19.5h18.4z"/><path d="M12 10v4.2M12 17h.01"/></svg>',
  // Relógio: férias vencendo.
  vencendo: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg>',
};
const PALAVRA = { vencida: "Vencida", vencendo: "Vencendo" };

/** Escapa texto antes de colocar dentro de HTML (nomes com caracteres especiais não quebram a tela). */
function seguro(texto) {
  const div = document.createElement("div");
  div.textContent = texto ?? "";
  return div.innerHTML;
}

/** Esconde a dica do mapa, se a tela tiver uma. */
function esconderDica() {
  const dica = document.getElementById("dica");
  if (dica) dica.hidden = true;
}

/* ---------- Ficha da pessoa ---------- */
const ficha = document.getElementById("ficha");
const fundoFicha = document.getElementById("fundo-ficha");
let quemAbriuAFicha = null; // para devolver o foco ao fechar (acessibilidade)

const NOME_EVENTO = {
  admissao: "Admissão", promocao: "Promoção", ferias: "Férias tiradas",
  vencida: "Férias vencidas", vencendo: "Vence em 60 dias", programada: "Programada ou no prazo",
  saida: "Saída",
};

async function abrirFicha(matricula, origem) {
  esconderDica();
  quemAbriuAFicha = origem || null;
  const conteudo = document.getElementById("ficha-conteudo");
  conteudo.innerHTML = '<p class="apoio-escuro">Carregando…</p>';
  ficha.hidden = false;
  fundoFicha.hidden = false;
  document.body.style.overflow = "hidden";
  document.getElementById("fechar-ficha").focus();
  await carregarFicha(matricula);
}

/** Busca a ficha no servidor e desenha. Depois de gravar, é chamada de novo com:
 *  - retorno: a confirmação verde (e um aviso, se houver) para mostrar no topo da ficha;
 *  - destacar: função que diz qual evento da linha do tempo deve piscar (o que acabou de mudar). */
async function carregarFicha(matricula, { retorno = null, destacar = null } = {}) {
  const conteudo = document.getElementById("ficha-conteudo");
  try {
    const resposta = await fetch(`/api/pessoa/${encodeURIComponent(matricula)}`);
    const p = await resposta.json();
    if (!resposta.ok) throw new Error(p.erro || "Não consegui abrir a ficha.");
    conteudo.innerHTML = montarFichaHTML(p, destacar);
    if (retorno) mostrarRetorno(retorno);
    ligarAcoes(p);
  } catch (erro) {
    conteudo.innerHTML = `<p class="aviso erro">${seguro(erro.message)}</p>`;
  }
}

/** "dd/mm/aaaa" -> Date */
function lerData(texto) {
  const [d, m, a] = texto.split("/").map(Number);
  return new Date(a, m - 1, d);
}

// Cores dos marcos (as mesmas do CSS), usadas no desenho SVG.
const COR_MARCO = {
  admissao: "#7C83FF", promocao: "#FF7A3D", ferias: "#3DDC97",
  vencida: "#FF4D6A", vencendo: "#FFB627", programada: "#1C1511", pendente: "#1C1511",
  saida: "#8C7B6E",
};

/** Faixa horizontal em SVG: a carreira inteira de relance, da admissão até o último evento previsto. */
function desenharFaixaTempo(p) {
  const L = 460, A = 74, margem = 14, eixo = 34;
  const datas = p.eventos.map(e => lerData(e.data));
  const ref = lerData(p.data_referencia);
  const inicio = Math.min(...datas, ref);
  const fim = Math.max(...datas, ref);
  const x = d => margem + ((d - inicio) / Math.max(fim - inicio, 1)) * (L - 2 * margem);

  // Marcas de ano (no máximo ~7, para não poluir).
  const anoIni = new Date(inicio).getFullYear(), anoFim = new Date(fim).getFullYear();
  const passo = Math.max(1, Math.ceil((anoFim - anoIni + 1) / 7));
  let anos = "";
  for (let ano = anoIni + 1; ano <= anoFim; ano += passo) {
    const xa = x(new Date(ano, 0, 1));
    anos += `<line x1="${xa}" y1="${eixo - 4}" x2="${xa}" y2="${eixo + 4}" stroke="#5E5046"/>
             <text x="${xa}" y="${eixo + 20}" text-anchor="middle" font-size="11" fill="#B9A897">${ano}</text>`;
  }

  // Promoções e admissão por cima (desenhadas por último), férias por baixo.
  const ordem = ["ferias", "programada", "pendente", "vencendo", "vencida", "promocao", "admissao", "saida"];
  const marcos = [...p.eventos]
    .sort((a, b) => ordem.indexOf(a.tipo) - ordem.indexOf(b.tipo))
    .map(e => {
      const grande = e.tipo === "promocao" || e.tipo === "admissao";
      const vazado = e.tipo === "programada" || e.tipo === "pendente";
      return `<circle cx="${x(lerData(e.data))}" cy="${eixo}" r="${grande ? 7 : 5}"
        fill="${COR_MARCO[e.tipo]}" stroke="${vazado ? "#B9A897" : "#1C1511"}" stroke-width="${vazado ? 2 : 1.5}">
        <title>${e.data} · ${seguro(e.titulo)}</title></circle>`;
    }).join("");

  const xr = x(ref);
  return `
    <svg class="faixa-tempo" viewBox="0 0 ${L} ${A}" role="img"
         aria-label="Carreira de ${seguro(p.nome)} de ${p.admissao} até hoje">
      <line x1="${margem}" y1="${eixo}" x2="${L - margem}" y2="${eixo}" stroke="#3A2D24" stroke-width="3" stroke-linecap="round"/>
      ${anos}
      <line x1="${xr}" y1="8" x2="${xr}" y2="${eixo + 8}" stroke="#FF7A3D" stroke-width="2" stroke-dasharray="3 3"/>
      <text x="${Math.min(xr, L - 30)}" y="9" text-anchor="middle" font-size="10" font-weight="700" fill="#FF7A3D">hoje</text>
      ${marcos}
    </svg>`;
}

function montarFichaHTML(p, destacar = null) {
  const cor = COR_AREA[p.area] || "var(--texto-suave)";
  const alerta = p.alerta ? `
    <div class="ficha-alerta ${p.alerta.tipo}">${ICONE[p.alerta.tipo]}
      <span>${seguro(p.alerta.texto)} · ${formatoReal.format(p.alerta.custo)}
      ${p.alerta.tipo === "vencida" ? "já devido" : "se vencer"}</span>
    </div>` : "";

  const promocoes = p.promocoes
    ? `${p.promocoes} · última em ${p.ultima_promocao}`
    : (p.saiu ? "Nenhuma" : "Nenhuma ainda");

  // Monta a linha do tempo. Os eventos chegam do mais recente para o mais antigo;
  // o marcador "Hoje" entra entre o último evento futuro e o primeiro passado.
  let html = "";
  let hojeColocado = false;
  p.eventos.forEach((e, i) => {
    if (!e.futuro && !hojeColocado) {
      html += `<li class="hoje">Data de referência · ${p.data_referencia}</li>`;
      hojeColocado = true;
    }
    html += `
      <li class="evento ${e.futuro ? "futuro" : ""} ${destacar && destacar(e) ? "novo" : ""}" style="--atraso:${Math.min(i * 40, 600)}ms">
        <span class="marco ${e.tipo}" title="${NOME_EVENTO[e.tipo] || ""}"></span>
        <span class="data">${e.data}${e.futuro ? " · previsto" : ""}</span>
        <strong>${seguro(e.titulo)}</strong>
        <span class="detalhe">${seguro(e.detalhe)}</span>
      </li>`;
  });
  if (!hojeColocado) html += `<li class="hoje">Data de referência · ${p.data_referencia}</li>`;

  // Legenda só com os tipos de evento que aparecem nesta ficha.
  const presentes = new Set(p.eventos.map(e => e.tipo === "pendente" ? "programada" : e.tipo));
  const legenda = Object.entries(NOME_EVENTO)
    .filter(([tipo]) => presentes.has(tipo))
    .map(([tipo, nome]) => `<li><span class="marco ${tipo}"></span>${nome}</li>`).join("");

  return `
    <div class="ficha-topo">
      <span class="grande" style="background:${cor}">${seguro(p.iniciais)}</span>
      <div>
        <h2 id="ficha-nome">${seguro(p.nome)}</h2>
        <p>${seguro(p.cargo)} · ${seguro(p.area)}</p>
      </div>
    </div>
    <div id="ficha-retorno" aria-live="polite"></div>
    ${alerta}
    ${window.fichaSomenteLeitura && !p.saiu ? `
    <p class="aviso-leve">Na simulação a ficha é só para consulta. Para registrar uma promoção de verdade, abra pela tela Início.</p>` : p.saiu ? `
    <div class="ficha-saiu">
      <strong>Saiu da Fornalle${p.saiu.data ? " em " + p.saiu.data : ""}</strong>
      <span>${seguro(p.saiu.tipo)} · motivo informado: ${seguro(p.saiu.motivo)}</span>
    </div>` : `
    <div class="acoes">
      <button type="button" class="botao-primario" data-acao="promocao">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V6M6.5 11.5 12 6l5.5 5.5"/></svg>Registrar promoção</button>
      <button type="button" class="botao-primario contorno" data-acao="ferias" ${p.periodos_em_aberto.length ? "" : "disabled title='Não há férias em aberto'"}>
        <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="5.5" width="16" height="14" rx="2.5"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4"/></svg>Programar férias</button>
    </div>`}
    <div id="ficha-form"></div>
    <dl class="ficha-dados">
      <div><dt>${p.saiu ? "Último salário" : "Salário"}</dt><dd>${formatoReal.format(p.salario)}</dd></div>
      <div><dt>${p.saiu ? "Ficou na empresa" : "Tempo de casa"}</dt><dd>${seguro(p.tempo_de_casa)}</dd></div>
      <div><dt>Admissão</dt><dd>${p.admissao}</dd></div>
      <div><dt>Promoções</dt><dd>${promocoes}</dd></div>
      <div><dt>Gestor</dt><dd>${seguro(p.gestor)}</dd></div>
      <div><dt>Matrícula</dt><dd>${seguro(p.matricula)}</dd></div>
    </dl>
    <h3>Linha do tempo</h3>
    <ul class="legenda-tempo">${legenda}</ul>
    ${desenharFaixaTempo(p)}
    <ol class="linha-tempo">${html}</ol>`;
}

/* ---------- Ações da ficha (gravam na planilha) ---------- */

/** "2026-10-15" -> "15/10/2026" */
function isoParaBr(iso) {
  const [a, m, d] = iso.split("-");
  return `${d}/${m}/${a}`;
}

/** Liga os dois botões de ação da ficha aos seus formulários. */
function ligarAcoes(p) {
  document.querySelectorAll(".acoes [data-acao]").forEach(botao => {
    botao.addEventListener("click", () => {
      document.querySelectorAll(".acoes [data-acao]").forEach(b => b.classList.remove("ativo"));
      botao.classList.add("ativo");
      document.getElementById("ficha-retorno").innerHTML = ""; // a confirmação anterior sai de cena
      if (botao.dataset.acao === "promocao") formularioPromocao(p);
      else formularioFerias(p);
    });
  });
}

/** Formulário: novo cargo, novo salário e data. Mostra o aumento em % enquanto digita. */
function formularioPromocao(p) {
  const area = document.getElementById("ficha-form");
  const sugestoes = p.cargos.map(c => `<option value="${seguro(c)}"></option>`).join("");
  area.innerHTML = `
    <form class="formulario" novalidate>
      <h4>Registrar promoção</h4>
      <label>Novo cargo
        <input name="cargo_novo" list="lista-cargos" required autocomplete="off" placeholder="Escolha da lista ou digite">
        <datalist id="lista-cargos">${sugestoes}</datalist>
      </label>
      <div class="duas-colunas">
        <label>Novo salário (R$)
          <input name="salario_novo" type="number" min="0" step="0.01" required placeholder="maior que o atual">
          <span class="ajuda" id="ajuda-salario">Atual: ${formatoReal.format(p.salario)}</span>
        </label>
        <label>Vale a partir de
          <input name="data" type="date" required value="${p.data_referencia_iso}" min="${p.admissao_iso}">
        </label>
      </div>
      <p class="erro-form" hidden></p>
      <div class="botoes-form">
        <button type="submit" class="botao-primario">Gravar promoção</button>
        <button type="button" class="botao-secundario" data-cancelar>Cancelar</button>
      </div>
    </form>`;
  const form = area.querySelector("form");
  const salario = form.elements.salario_novo;
  salario.addEventListener("input", () => {
    const novo = Number(salario.value);
    const ajuda = document.getElementById("ajuda-salario");
    ajuda.textContent = novo > 0
      ? `Atual: ${formatoReal.format(p.salario)} · ${novo >= p.salario ? "+" : ""}${((novo / p.salario - 1) * 100).toFixed(1).replace(".", ",")}%`
      : `Atual: ${formatoReal.format(p.salario)}`;
  });
  ligarFormulario(form, p, "promocao", dados => ({
    cargo_novo: dados.get("cargo_novo"), salario_novo: dados.get("salario_novo"), data: dados.get("data"),
  }), dados => (e => e.tipo === "promocao" && e.titulo === `Promoção para ${dados.get("cargo_novo").trim()}`));
  form.elements.cargo_novo.focus();
}

/** Formulário: escolher o período em aberto e a data de início (mostra até quando vai). */
function formularioFerias(p) {
  const area = document.getElementById("ficha-form");
  const SITUACAO = { vencida: "vencida", vencendo: "vence em breve", pendente: "pendente", programada: "programada" };
  const opcoes = p.periodos_em_aberto.map(per => `
    <option value="${per.inicio_aquisitivo}">
      ${per.periodo} · prazo ${per.limite} · ${SITUACAO[per.situacao] || per.situacao}${per.programada_para ? " para " + per.programada_para : ""}
    </option>`).join("");
  // Sugere o período mais urgente: o primeiro vencido ou vencendo, senão o mais antigo.
  const urgente = p.periodos_em_aberto.find(per => per.situacao === "vencida" || per.situacao === "vencendo")
    || p.periodos_em_aberto[0];

  area.innerHTML = `
    <form class="formulario" novalidate>
      <h4>Programar férias</h4>
      <label>Período
        <select name="inicio_aquisitivo">${opcoes}</select>
      </label>
      <label>Começa em
        <input name="inicio_gozo" type="date" required>
        <span class="ajuda" id="ajuda-ferias"></span>
      </label>
      <p class="erro-form" hidden></p>
      <div class="botoes-form">
        <button type="submit" class="botao-primario">Gravar férias</button>
        <button type="button" class="botao-secundario" data-cancelar>Cancelar</button>
      </div>
    </form>`;
  const form = area.querySelector("form");
  const periodo = form.elements.inicio_aquisitivo;
  const inicio = form.elements.inicio_gozo;
  periodo.value = urgente.inicio_aquisitivo;

  // Atualiza a data mínima e a frase de ajuda ("30 dias, até dd/mm · dentro do prazo").
  function atualizarAjuda() {
    const per = p.periodos_em_aberto.find(x => x.inicio_aquisitivo === periodo.value);
    const minimo = per.pode_comecar > p.data_referencia_iso ? per.pode_comecar : p.data_referencia_iso;
    inicio.min = minimo;
    if (!inicio.value || inicio.value < minimo) inicio.value = minimo;
    const fim = new Date(inicio.value + "T00:00");
    fim.setDate(fim.getDate() + per.dias - 1);
    const dentro = inicio.value <= per.limite_iso;
    document.getElementById("ajuda-ferias").innerHTML =
      `${per.dias} dias, até ${fim.toLocaleDateString("pt-BR")} · ` +
      (per.situacao === "vencida"
        ? `<span class="txt-vencida">prazo já passou (${per.limite})</span>`
        : dentro ? `<span class="txt-ok">dentro do prazo (${per.limite})</span>`
                 : `<span class="txt-vencida">depois do prazo (${per.limite})</span>`);
  }
  periodo.addEventListener("change", atualizarAjuda);
  inicio.addEventListener("input", atualizarAjuda);
  atualizarAjuda();

  ligarFormulario(form, p, "ferias", dados => ({
    inicio_aquisitivo: dados.get("inicio_aquisitivo"), inicio_gozo: dados.get("inicio_gozo"),
  }), dados => (e => e.data === isoParaBr(dados.get("inicio_gozo")) || e.detalhe.includes(isoParaBr(dados.get("inicio_gozo")))));
}

/** Envio comum aos dois formulários:
 *  1. manda para o servidor; 2. se o Excel estiver aberto, avisa no próprio formulário;
 *  3. se gravou, recarrega a ficha (com o evento novo piscando) e atualiza a tela por trás. */
function ligarFormulario(form, p, acao, montarCorpo, criarDestaque) {
  const erro = form.querySelector(".erro-form");
  form.querySelector("[data-cancelar]").addEventListener("click", () => {
    form.remove();
    document.querySelectorAll(".acoes [data-acao]").forEach(b => b.classList.remove("ativo"));
  });

  form.addEventListener("submit", async evento => {
    evento.preventDefault();
    erro.hidden = true;
    const botao = form.querySelector("[type=submit]");
    botao.disabled = true;
    botao.textContent = "Gravando…";
    const dados = new FormData(form);
    try {
      const resposta = await fetch(`/api/pessoa/${encodeURIComponent(p.matricula)}/${acao}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(montarCorpo(dados)),
      });
      const r = await resposta.json();
      if (!resposta.ok) {
        // 409 = Excel aberto: é um aviso, não um erro do sistema.
        erro.classList.toggle("excel", !!r.excel_aberto);
        erro.innerHTML = (r.excel_aberto ? ICONE.vencendo : "") + seguro(r.erro);
        erro.hidden = false;
        botao.disabled = false;
        botao.textContent = acao === "promocao" ? "Gravar promoção" : "Gravar férias";
        return;
      }
      await carregarFicha(p.matricula, { retorno: r, destacar: criarDestaque(dados) });
      // Cada tela diz o que atualizar por trás da ficha (ver window.aoGravar em inicio.js e analises.js).
      if (window.aoGravar) await window.aoGravar(p.matricula);
    } catch (e) {
      erro.textContent = "Não consegui falar com o sistema. Ele ainda está aberto?";
      erro.hidden = false;
      botao.disabled = false;
    }
  });
}

/** Confirmação verde no topo da ficha (e o aviso extra, se o servidor mandou). */
function mostrarRetorno(r) {
  const caixa = document.getElementById("ficha-retorno");
  caixa.innerHTML = `
    <div class="confirmacao">
      <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="m8 12.5 2.7 2.7L16.5 9.5"/></svg>
      <div><strong>${seguro(r.mensagem)}</strong>
        <span>Gravado na planilha e no Histórico. Cópia de segurança: ${seguro(r.copia)}</span></div>
    </div>
    ${r.aviso ? `<p class="aviso-leve">${seguro(r.aviso)}</p>` : ""}`;
}

function fecharFicha() {
  if (ficha.hidden) return;
  ficha.hidden = true;
  fundoFicha.hidden = true;
  document.body.style.overflow = "";
  quemAbriuAFicha?.focus();
}
document.getElementById("fechar-ficha").addEventListener("click", fecharFicha);
fundoFicha.addEventListener("click", fecharFicha);
document.addEventListener("keydown", e => { if (e.key === "Escape") fecharFicha(); });


/* ---------- Moldura comum das telas (só visual) ----------
   1. Botão "Recolher menu": deixa o menu só com os ícones (identidade visual). A escolha fica
      guardada no navegador (localStorage) e vale para todas as telas.
   2. Quem entrou: o nome do usuário aparece no canto direito da barra do topo. */
(function montarMoldura() {
  const menu = document.querySelector(".menu");
  const sair = document.querySelector(".menu .sair");
  if (menu && sair) {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "recolher";
    botao.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14.5 7 9.5 12l5 5"/><path d="M4.5 4.5v15"/></svg><span>Recolher menu</span>';
    const aplicar = recolhido => {
      document.body.classList.toggle("menu-recolhido", recolhido);
      botao.setAttribute("aria-label", recolhido ? "Abrir menu" : "Recolher menu");
      botao.title = recolhido ? "Abrir menu" : "";
    };
    aplicar(localStorage.getItem("menuRecolhido") === "1");
    botao.addEventListener("click", () => {
      const recolhido = !document.body.classList.contains("menu-recolhido");
      localStorage.setItem("menuRecolhido", recolhido ? "1" : "0");
      aplicar(recolhido);
      // Telas que medem a largura (como o Simulador de promoções) refazem as contas depois da animação do menu.
      setTimeout(() => window.dispatchEvent(new Event("resize")), 280);
    });
    menu.insertBefore(botao, sair);
    // No menu recolhido, o nome de cada tela aparece ao passar o mouse.
    menu.querySelectorAll("nav a, .sair").forEach(a => { if (!a.title) a.title = a.textContent.trim(); });
  }

  const topo = document.querySelector(".topo");
  if (topo) {
    fetch("/api/sessao").then(r => r.ok ? r.json() : null).then(s => {
      if (!s || !s.usuario) return;
      const chip = document.createElement("span");
      chip.className = "usuario";
      chip.title = "Usuário conectado";
      chip.innerHTML = `<i aria-hidden="true">${seguro(s.usuario.slice(0, 1))}</i>${seguro(s.usuario)}`;
      topo.appendChild(chip);
    }).catch(() => {});
  }
})();


/* ---------- "Como calculamos": ícone (i) ao lado do rótulo de cada número grande ----------
   Todo elemento com data-regra="<id>" ganha um (i). Ao passar o mouse (ou focar com o teclado)
   aparece a regra em uma frase; clicar leva para a tela "Sobre os dados", já na regra certa.
   Os textos vêm do Python (/api/regras), gerados das mesmas constantes que as contas usam. */
(function comoCalculamos() {
  const rotulos = document.querySelectorAll("[data-regra]");
  if (!rotulos.length) return;
  const balao = document.createElement("div");
  balao.className = "como-dica";
  balao.setAttribute("role", "tooltip");
  balao.hidden = true;
  document.body.appendChild(balao);

  fetch("/api/regras").then(r => r.ok ? r.json() : []).then(lista => {
    const porId = Object.fromEntries(lista.map(r => [r.id, r]));
    rotulos.forEach(rotulo => {
      const regra = porId[rotulo.dataset.regra];
      if (!regra) return;
      const icone = document.createElement("a");
      icone.className = "como";
      icone.href = `/sobre#regra-${regra.id}`;
      icone.setAttribute("aria-label", `Como calculamos: ${regra.texto}`);
      icone.textContent = "i";
      const mostrar = () => {
        balao.innerHTML = `<strong>Como calculamos</strong>${seguro(regra.texto)}<small>Clique para ver todas as regras</small>`;
        balao.hidden = false;
        const r = icone.getBoundingClientRect();
        const largura = balao.offsetWidth, altura = balao.offsetHeight;
        balao.style.left = `${Math.max(8, Math.min(r.left + r.width / 2 - largura / 2, window.innerWidth - largura - 8))}px`;
        const topo = r.top - altura - 8;
        balao.style.top = `${topo < 8 ? r.bottom + 8 : topo}px`;
      };
      const esconder = () => { balao.hidden = true; };
      icone.addEventListener("mouseenter", mostrar);
      icone.addEventListener("focus", mostrar);
      icone.addEventListener("mouseleave", esconder);
      icone.addEventListener("blur", esconder);
      rotulo.appendChild(icone);
    });
  }).catch(() => {});
})();


/* ---------- Assinatura de portfólio no pé do menu ----------
   Fica no menu (e não no fim da página) para não mudar a altura das telas, como o Simulador,
   que cabe inteiro sem rolar. Some quando o menu está recolhido. */
(function assinatura() {
  const sair = document.querySelector(".menu .recolher") || document.querySelector(".menu .sair");
  if (!sair) return;
  const nota = document.createElement("p");
  nota.className = "assinatura";
  nota.innerHTML = "Projeto de portfólio de Jéssica<br>Python · pandas · Flask<br><span>Dados fictícios</span>";
  sair.parentElement.insertBefore(nota, sair);
})();
