/* =====================================================================
   simulador.js · Tela "Simulador de promoções" (antes chamada "E se?"). NADA aqui grava na planilha.
   O Python (servicos/simulacao.py) já manda a fila pronta: quem está em risco, na ordem de
   prioridade, com o custo de cada promoção (15%) e o custo ACUMULADO na fila.
   Aqui só comparamos o orçamento da barra com esse acumulado:
     acumulado <= orçamento  →  promovido na simulação (sai da zona de risco).
   Por isso a tela responde na hora enquanto a barra é arrastada.
   ===================================================================== */

let dados = null;
let promovidosAntes = new Set(); // para saber quem mudou e fazer só essas bolinhas piscarem

const formatoRealInteiro = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });

/* ---------- Mapa (desenhado uma vez; depois só trocamos classes) ---------- */

/** Divide a largura do mapa entre as 4 colunas (grade 4 × 2, área i na coluna i % 4).
    Regras, nesta ordem:
    1. O cabeçalho de cada área ("Financeiro ... 2 em risco") cabe inteiro numa linha só.
    2. Procura o MENOR número de linhas de bolinhas em que todas as áreas cabem lado a lado.
    3. Nada passa da borda: a soma das larguras mínimas nunca é maior que o espaço livre.
    Se nem o cabeçalho couber (janela muito estreita), a letra do cabeçalho diminui ("apertado").
    Refeito sempre que a janela muda de tamanho. */
function distribuirColunas() {
  const mapa = document.getElementById("mapa-sim");
  const bola = parseFloat(getComputedStyle(document.body).getPropertyValue("--bola")) || 34;
  const passo = bola + 6;                                   // bolinha + espaço entre bolinhas
  const grupo = mapa.querySelector(".grupo");
  const estiloGrupo = getComputedStyle(grupo);
  const borda = parseFloat(estiloGrupo.paddingLeft) + parseFloat(estiloGrupo.paddingRight) + 4;
  const livre = mapa.clientWidth - 3 * parseFloat(getComputedStyle(mapa).columnGap || 10);
  const areas = [...mapa.querySelectorAll(".grupo")];

  // Largura de que cada cabeçalho precisa para ficar numa linha só (medida com o texto solto).
  const medirCabecalhos = () => {
    mapa.classList.add("medindo");
    const larguras = areas.map(g => {
      const h3 = g.querySelector("h3");
      return h3.querySelector(".nome-area").getBoundingClientRect().width
        + h3.querySelector(".qtd").getBoundingClientRect().width
        + parseFloat(getComputedStyle(h3).columnGap || 6) + borda + 2;
    });
    mapa.classList.remove("medindo");
    return [0, 1, 2, 3].map(c => Math.max(...larguras.filter((_, i) => i % 4 === c)));
  };

  mapa.classList.remove("apertado");
  let minimoCabecalho = medirCabecalhos();
  if (minimoCabecalho.reduce((a, b) => a + b, 0) > livre) {
    mapa.classList.add("apertado");
    minimoCabecalho = medirCabecalhos();
  }

  const daColuna = c => dados.areas.filter((_, i) => i % 4 === c).map(a => a.pessoas.length);
  let precisa = [];
  for (let linhas = 1; linhas <= 12; linhas++) {
    precisa = [0, 1, 2, 3].map(c =>
      Math.max(minimoCabecalho[c], Math.max(...daColuna(c).map(n => Math.ceil(n / linhas))) * passo + borda));
    if (precisa.reduce((a, b) => a + b, 0) <= livre) break;
  }
  const cabe = precisa.reduce((a, b) => a + b, 0) <= livre;
  mapa.style.gridTemplateColumns = precisa
    .map(w => `minmax(${cabe ? Math.floor(w) : 0}px, ${Math.round(w)}fr)`).join(" ");
}
function desenharMapa() {
  const mapa = document.getElementById("mapa-sim");
  const posicao = Object.fromEntries(dados.candidatos.map(c => [c.matricula, c]));
  // 4 colunas: a área i fica na coluna i % 4. Cada coluna é tão larga quanto pede a maior área dela.
  mapa.innerHTML = dados.areas.map(area => `
    <section class="grupo" style="--cor-grupo:${COR_AREA[area.nome] || "#6B5B4F"}">
      <h3><span class="nome-area" title="${seguro(area.nome)}"><span class="ponto" style="background:${COR_AREA[area.nome] || "var(--texto-suave)"}"></span><span class="texto">${seguro(area.nome)}</span></span>
        <span class="qtd">${area.pessoas.filter(p => p.risco).length} em risco</span></h3>
      <div class="circulos">
        ${area.pessoas.map(p => `
          <button type="button" class="bola ${p.risco ? "risco" : "fora"}" data-matricula="${p.matricula}"
            style="--cor-area:${COR_AREA[area.nome] || "#6B5B4F"}"
            aria-label="${seguro(p.nome)}, ${seguro(p.cargo)}${p.risco ? `, ${posicao[p.matricula].posicao}º da fila` : ""}">${seguro(p.iniciais)}</button>`).join("")}
      </div>
    </section>`).join("");
  distribuirColunas();

  // Dica e ficha.
  const pessoas = {};
  dados.areas.forEach(a => a.pessoas.forEach(p => (pessoas[p.matricula] = { ...p, area: a.nome })));
  mapa.querySelectorAll(".bola").forEach(b => {
    const p = pessoas[b.dataset.matricula];
    const c = posicao[p.matricula];
    b.addEventListener("mouseenter", () => mostrarDicaSim(b, p, c));
    b.addEventListener("focus", () => mostrarDicaSim(b, p, c));
    b.addEventListener("mouseleave", esconderDica);
    b.addEventListener("blur", esconderDica);
    b.addEventListener("click", () => abrirFicha(p.matricula, b));
  });
}

function mostrarDicaSim(alvo, p, c) {
  const dica = document.getElementById("dica");
  let extra = "";
  if (c) {
    const promovido = alvo.classList.contains("promovido");
    extra = `<div class="alerta ${promovido ? "ok" : "vencida"}">${promovido ? "Promovido na simulação" : "Em risco de sair"} · ${c.posicao}º da fila</div>
      <span class="area">+${formatoReal.format(c.aumento)} no salário · +${formatoReal.format(c.custo)}/mês para a empresa</span>
      <span class="area">${String(c.sem_promocao).replace(".", ",")} anos sem promoção</span>`;
  }
  dica.innerHTML = `<strong>${seguro(p.nome)}</strong>${seguro(p.cargo)}<br><span class="area">${seguro(p.area)}</span>${extra}`;
  dica.hidden = false;
  const r = alvo.getBoundingClientRect();
  const w = dica.offsetWidth, h = dica.offsetHeight;
  dica.style.left = `${Math.max(8, Math.min(r.left + r.width / 2 - w / 2, window.innerWidth - w - 8))}px`;
  dica.style.top = `${r.top - h - 10 < 8 ? r.bottom + 10 : r.top - h - 10}px`;
}

/* ---------- Fila (lista ao lado do mapa) ---------- */
/** Na fila estreita, o nome aparece como primeiro nome + último sobrenome (o nome inteiro fica no "title"). */
const nomeCurto = nome => { const p = nome.split(" "); return p.length > 2 ? `${p[0]} ${p[p.length - 1]}` : nome; };

function desenharFila() {
  document.getElementById("fila").innerHTML = dados.candidatos.map(c => `
    <li data-matricula="${c.matricula}" class="${c.nivel}">
      <button type="button">
        <span class="pos">${c.posicao}</span>
        <span class="quem" title="${seguro(c.nome)} · ${seguro(c.cargo)} · ${seguro(c.area)}"><strong>${seguro(nomeCurto(c.nome))}</strong>
          <small>${seguro(c.cargo)} · ${seguro(c.area)}</small>
          <small class="porque">${seguro(c.por_que)}</small></span>
        <span class="custo"><strong>+${formatoReal.format(c.custo)}</strong><small>${formatoReal.format(c.aumento)} salário</small><small class="estado"></small></span>
      </button>
    </li>`).join("");

  document.querySelectorAll("#fila li").forEach(li => {
    const bola = () => document.querySelector(`.bola[data-matricula="${li.dataset.matricula}"]`);
    li.querySelector("button").addEventListener("click", e => abrirFicha(li.dataset.matricula, e.currentTarget));
    li.addEventListener("mouseenter", () => bola()?.classList.add("apontada"));
    li.addEventListener("mouseleave", () => bola()?.classList.remove("apontada"));
  });
}

/* ---------- Simular: roda a cada movimento da barra ---------- */
function simular() {
  const orcamento = Number(document.getElementById("orcamento").value);
  document.getElementById("valor-orcamento").textContent = formatoRealInteiro.format(orcamento);

  // A regra: entra quem tem custo acumulado (na ordem da fila) dentro do orçamento.
  const promovidos = dados.candidatos.filter(c => c.acumulado <= orcamento);
  const ids = new Set(promovidos.map(c => c.matricula));
  const custo = promovidos.length ? promovidos[promovidos.length - 1].acumulado : 0;
  const aumento = promovidos.reduce((soma, c) => soma + c.aumento, 0); // só o que vai para o salário
  const proximo = dados.candidatos[promovidos.length];

  // Cartões
  document.getElementById("c-custo").textContent = formatoReal.format(custo);
  document.getElementById("c-custo-apoio").textContent = custo
    ? `por mês · ${formatoReal.format(aumento)} de aumento + encargos`
    : "por mês, com encargos";
  document.getElementById("c-saem").textContent = `${promovidos.length} de ${dados.total_risco}`;
  document.getElementById("c-saem-apoio").textContent = proximo
    ? `próximo: ${proximo.nome.split(" ")[0]}, +${formatoReal.format(proximo.custo)} (falta ${formatoReal.format(proximo.acumulado - orcamento)})`
    : "todo mundo em risco foi promovido";

  // Mapa: só as bolinhas que mudaram de estado piscam.
  document.querySelectorAll(".bola.risco, .bola.promovido").forEach(b => {
    const id = b.dataset.matricula;
    const agora = ids.has(id);
    b.classList.toggle("promovido", agora);
    b.classList.toggle("risco", !agora);
    if (agora !== promovidosAntes.has(id)) {
      b.classList.remove("mudou");
      void b.offsetWidth; // reinicia a animação
      b.classList.add("mudou");
    }
  });
  promovidosAntes = ids;

  // Fila: marca quem entra e onde o dinheiro acaba.
  document.querySelectorAll("#fila li").forEach(li => {
    const dentro = ids.has(li.dataset.matricula);
    li.classList.toggle("dentro", dentro);
    li.classList.toggle("corte", proximo && li.dataset.matricula === proximo.matricula);
    // A cor da borda já diz quem está fora (vermelho); a palavra só marca quem entra.
    li.querySelector(".estado").textContent = dentro ? "promover" : "";
  });
}

/* ---------- Rolagem: uma tela só quando cabe; senão, a página rola ----------
   Testamos no modo "tela cheia" se alguma área corta bolinhas. Se cortar, ligamos a rolagem. */
function ajustarRolagem() {
  document.body.classList.remove("rolar");
  distribuirColunas();
  const corta = [...document.querySelectorAll(".mapa-sim .grupo")].some(g => g.scrollHeight > g.clientHeight + 1)
    || document.querySelector(".area-principal").scrollHeight > window.innerHeight + 1;
  document.body.classList.toggle("rolar", corta);
}

/* ---------- Início ---------- */
async function carregar() {
  try {
    const resposta = await fetch("/api/simulacao");
    dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.erro || "Não consegui ler a planilha.");

    // A barra vai de R$ 0 até o custo de promover todos (arredondado para cima, de 500 em 500).
    const barra = document.getElementById("orcamento");
    barra.max = Math.ceil(dados.custo_total / 500) * 500;
    barra.value = 0;
    document.getElementById("escala-max").textContent = formatoRealInteiro.format(Number(barra.max));
    document.getElementById("c-total").textContent = formatoReal.format(dados.custo_total);
    document.getElementById("c-total-apoio").textContent =
      `por mês · ${dados.total_risco} pessoas · +${(dados.aumento_total / dados.folha_atual * 100).toFixed(1).replace(".", ",")}% nos salários`;

    // Nota com os encargos usados: vem da tabela do Python, então a tela sempre mostra o que foi calculado.
    const e = dados.encargos;
    const pct = t => `${(t * 100).toFixed(1).replace(".", ",").replace(",0", "")}%`;
    document.getElementById("nota-encargos").innerHTML =
      `<strong>Custo para a empresa</strong> = aumento × ${e.fator.toFixed(2).replace(".", ",")}. ` +
      `Entram 13º e férias + 1/3 (${pct(e.taxa_provisoes)}) e encargos de ${pct(e.taxa_encargos)}: ` +
      e.itens.map(i => `${i.nome} ${pct(i.taxa)}`).join(", ") + ".";
    const altos = dados.candidatos.filter(c => c.nivel === "alto").length;
    document.getElementById("fila-apoio").textContent =
      `${dados.total_risco} pessoas em risco. As ${altos} primeiras estão no perfil de quem já saiu da área delas; ` +
      `depois vêm as de áreas sem padrão de saída, paradas há 3 anos ou mais.`;

    desenharMapa();
    desenharFila();
    simular();
    barra.addEventListener("input", simular);
    ajustarRolagem();
    window.addEventListener("resize", ajustarRolagem);
  } catch (erro) {
    const aviso = document.getElementById("aviso-erro");
    aviso.textContent = erro.message;
    aviso.hidden = false;
  }
}

carregar();
