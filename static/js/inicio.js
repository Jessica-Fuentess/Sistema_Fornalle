/* =====================================================================
   inicio.js · Tela inicial da Central de Pessoas
   1. Pede os dados ao servidor Python (/api/inicio).
   2. Preenche a faixa de números (com os números "subindo" de zero).
   3. Desenha o mapa: um círculo por pessoa ativa, agrupado por área.
   4. Mostra a dica ao passar o mouse e filtra pela busca.
   A ficha e as ações ficam em comum.js (carregado antes deste arquivo).
   Nenhum cálculo de regra acontece aqui: as regras ficam no Python (servicos/dados_rh.py).
   ===================================================================== */

const menosMovimento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Faz o número subir de 0 até o valor final em ~0,6 s. */
function contar(elemento, valorFinal, formatar) {
  if (menosMovimento) { elemento.textContent = formatar(valorFinal); return; }
  const duracao = 600;
  const inicio = performance.now();
  function passo(agora) {
    const t = Math.min((agora - inicio) / duracao, 1);
    const suave = 1 - Math.pow(1 - t, 3); // desacelera no fim
    elemento.textContent = formatar(valorFinal * suave);
    if (t < 1) requestAnimationFrame(passo);
    else elemento.textContent = formatar(valorFinal); // garante o valor exato
  }
  requestAnimationFrame(passo);
}

/** Preenche os três números grandes. */
function preencherNumeros(d) {

  contar(document.getElementById("n-ativos"), d.ativos, v => formatoInteiro.format(Math.round(v)));
  contar(document.getElementById("n-custo"), d.ferias_vencidas.custo, v => formatoReal.format(v));
  contar(document.getElementById("n-vencendo"), d.ferias_vencendo.quantidade, v => formatoInteiro.format(Math.round(v)));

  const fv = d.ferias_vencidas;
  document.getElementById("apoio-custo").textContent =
    `${plural(fv.periodos, "período", "períodos")} de ${plural(fv.pessoas, "pessoa", "pessoas")}, salário × 4/3`;
  document.getElementById("apoio-vencendo").textContent =
    `prazo até ${d.ferias_vencendo.ate}, ainda não tiradas`;
}

/** Desenha um bloco por área, com um círculo por pessoa. */
function desenharMapa(areas) {
  const mapa = document.getElementById("mapa-areas");
  mapa.innerHTML = "";
  let ordem = 0; // usado para os círculos entrarem em sequência

  areas.forEach(area => {
    const cor = COR_AREA[area.nome] || "var(--texto-suave)";
    const grupo = document.createElement("section");
    grupo.className = "grupo";
    grupo.style.setProperty("--cor-grupo", cor); // só visual: filete na cor da área
    grupo.innerHTML = `
      <h3><span class="ponto" style="background:${cor}"></span>${area.nome}
        <span class="qtd">${plural(area.pessoas.length, "pessoa", "pessoas")}</span></h3>
      <div class="circulos"></div>`;
    const circulos = grupo.querySelector(".circulos");

    area.pessoas.forEach(p => {
      const bolinha = document.createElement("button");
      bolinha.type = "button";
      bolinha.className = "pessoa";
      bolinha.textContent = p.iniciais;
      bolinha.style.background = cor;
      bolinha.style.setProperty("--atraso", `${Math.min(ordem++ * 12, 900)}ms`);
      // Texto lido por leitores de tela (acessibilidade).
      bolinha.setAttribute("aria-label",
        `${p.nome}, ${p.cargo}, ${area.nome}${p.alerta ? ". " + p.alerta.texto : ""}`);
      if (p.alerta) bolinha.dataset.alerta = p.alerta.tipo;
      // Texto usado pela busca (sem acentos e em minúsculas).
      bolinha.dataset.busca = normalizar(`${p.nome} ${p.cargo}`);
      bolinha.pessoa = { ...p, area: area.nome };
      bolinha.dataset.matricula = p.matricula;

      bolinha.addEventListener("click", () => abrirFicha(p.matricula, bolinha));
      bolinha.addEventListener("mouseenter", mostrarDica);
      bolinha.addEventListener("focus", mostrarDica);
      bolinha.addEventListener("mouseleave", esconderDica);
      bolinha.addEventListener("blur", esconderDica);
      circulos.appendChild(bolinha);
    });
    mapa.appendChild(grupo);
  });
}

/* ---------- Dica ao passar o mouse ---------- */
const dica = document.getElementById("dica");

function mostrarDica(evento) {
  const alvo = evento.currentTarget;
  const p = alvo.pessoa;
  dica.innerHTML = `<strong></strong><span class="cargo"></span><br><span class="area"></span>`;
  dica.querySelector("strong").textContent = p.nome;
  dica.querySelector(".cargo").textContent = p.cargo;
  dica.querySelector(".area").textContent = p.area;
  if (p.alerta) {
    const a = document.createElement("div");
    a.className = `alerta ${p.alerta.tipo}`;
    a.textContent = p.alerta.texto;
    dica.appendChild(a);
  }
  dica.hidden = false;

  // Posiciona a dica acima do círculo, sem sair da tela.
  const r = alvo.getBoundingClientRect();
  const largura = dica.offsetWidth, altura = dica.offsetHeight;
  let x = r.left + r.width / 2 - largura / 2;
  x = Math.max(8, Math.min(x, window.innerWidth - largura - 8));
  let y = r.top - altura - 10;
  if (y < 8) y = r.bottom + 10;
  dica.style.left = `${x}px`;
  dica.style.top = `${y}px`;
}

/* ---------- Busca ---------- */
document.getElementById("busca").addEventListener("input", evento => {
  const termo = normalizar(evento.target.value.trim());
  let achados = 0;
  document.querySelectorAll(".pessoa").forEach(b => {
    const bate = !termo || b.dataset.busca.includes(termo);
    b.classList.toggle("apagada", !bate);
    if (bate) achados++;
  });
  document.getElementById("sem-resultado").hidden = achados > 0;
});

/* ---------- Precisa de você ---------- */
const LINHAS_INICIAIS = 6; // listas longas mostram as primeiras linhas e um botão "Mostrar todas"

/** Complemento do selo: "· 2 períodos" (vencida) ou "· em 17 dias" (vencendo). */
function detalheSelo(item) {
  if (item.tipo === "vencida") return item.periodos > 1 ? ` · ${item.periodos} períodos` : "";
  return item.dias === 0 ? " · hoje" : ` · em ${item.dias} dias`;
}

function desenharPrecisa(d) {
  const lista = document.getElementById("lista-precisa");
  const itens = d.precisa_de_voce;
  const nVencidas = itens.filter(i => i.tipo === "vencida").length;
  const nVencendo = itens.length - nVencidas;
  document.getElementById("resumo-precisa").textContent =
    `${plural(nVencidas, "pessoa com férias vencidas", "pessoas com férias vencidas")} e ` +
    `${plural(nVencendo, "com férias vencendo", "com férias vencendo")} até ${d.ferias_vencendo.ate}. ` +
    `Do maior custo para o menor.`;

  lista.innerHTML = "";
  itens.forEach((item, indice) => {
    const li = document.createElement("li");
    li.hidden = indice >= LINHAS_INICIAIS;
    const custoTexto = item.tipo === "vencida" ? "já devido" : "se vencer";
    li.innerHTML = `
      <button type="button" class="item-precisa ${item.tipo}">
        <span class="faixa-cor"></span>
        <span class="mini" style="background:${COR_AREA[item.area] || "var(--texto-suave)"}">${seguro(item.iniciais)}</span>
        <span class="quem">
          <strong title="${seguro(item.nome)}">${seguro(item.nome)}</strong>
          <span class="linha" title="${seguro(item.cargo)} · ${seguro(item.area)}">${seguro(item.cargo)} · ${seguro(item.area)}</span>
          <span class="selo ${item.tipo}">${ICONE[item.tipo]}${PALAVRA[item.tipo]}${detalheSelo(item)}</span>
        </span>
        <span class="quanto">
          <strong>${formatoReal.format(item.custo)}</strong>
          <span class="quanto-apoio">${custoTexto}</span>
        </span>
      </button>`;
    const botao = li.querySelector("button");
    botao.addEventListener("click", () => abrirFicha(item.matricula, botao));
    // Passar o mouse na linha destaca o círculo da pessoa no mapa.
    const circulo = () => document.querySelector(`.pessoa[data-matricula="${item.matricula}"]`);
    botao.addEventListener("mouseenter", () => circulo()?.classList.add("destaque"));
    botao.addEventListener("mouseleave", () => circulo()?.classList.remove("destaque"));
    lista.appendChild(li);
  });

  const mostrar = document.getElementById("mostrar-todas");
  mostrar.hidden = itens.length <= LINHAS_INICIAIS;
  mostrar.textContent = `Mostrar todas (${itens.length})`;
  mostrar.onclick = () => {
    lista.querySelectorAll("li").forEach(li => (li.hidden = false));
    mostrar.hidden = true;
  };
}

/** Depois de gravar: busca os números de novo e atualiza a tela por trás da ficha,
 *  sem redesenhar tudo. O círculo de quem mudou troca de cor e pisca uma vez. */
async function atualizarTela(matriculaAlterada) {
  const resposta = await fetch("/api/inicio");
  const d = await resposta.json();
  if (!resposta.ok) return;

  document.getElementById("n-ativos").textContent = formatoInteiro.format(d.ativos);
  document.getElementById("n-custo").textContent = formatoReal.format(d.ferias_vencidas.custo);
  document.getElementById("n-vencendo").textContent = formatoInteiro.format(d.ferias_vencendo.quantidade);
  const fv = d.ferias_vencidas;
  document.getElementById("apoio-custo").textContent =
    `${plural(fv.periodos, "período", "períodos")} de ${plural(fv.pessoas, "pessoa", "pessoas")}, salário × 4/3`;
  desenharPrecisa(d);

  d.areas.forEach(area => area.pessoas.forEach(p => {
    const bolinha = document.querySelector(`.pessoa[data-matricula="${p.matricula}"]`);
    if (!bolinha) return;
    if (p.alerta) bolinha.dataset.alerta = p.alerta.tipo;
    else delete bolinha.dataset.alerta;
    bolinha.pessoa = { ...p, area: area.nome };
    bolinha.dataset.busca = normalizar(`${p.nome} ${p.cargo}`);
    bolinha.setAttribute("aria-label",
      `${p.nome}, ${p.cargo}, ${area.nome}${p.alerta ? ". " + p.alerta.texto : ""}`);
    if (p.matricula === matriculaAlterada) {
      bolinha.classList.remove("mudou");
      void bolinha.offsetWidth; // reinicia a animação
      bolinha.classList.add("mudou");
    }
  }));
}

/* ---------- Início ---------- */
async function carregar() {
  try {
    const resposta = await fetch("/api/inicio");
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.erro || "Não consegui ler a planilha.");

    preencherNumeros(dados);
    desenharPrecisa(dados);
    desenharMapa(dados.areas);

    const lista = document.getElementById("avisos");
    dados.avisos.forEach(texto => {
      const li = document.createElement("li");
      li.textContent = texto;
      lista.appendChild(li);
    });
  } catch (erro) {
    const aviso = document.getElementById("aviso-erro");
    aviso.textContent = erro.message;
    aviso.hidden = false;
  }
}

window.aoGravar = atualizarTela; // chamado pela ficha depois de gravar
carregar();
