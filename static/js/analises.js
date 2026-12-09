/* =====================================================================
   analises.js · Tela de Análises (por que as pessoas saem)
   1. Pede ao servidor a análise da área escolhida (/api/analises?area=...).
   2. Desenha o gráfico de pontos em SVG: tempo de casa (horizontal) × tempo sem promoção (vertical).
   3. Mostra a leitura em texto que o Python escreveu a partir dos dados.
   4. Trocar a área nas pílulas refaz gráfico e texto juntos.
   Nenhum número é calculado aqui: tudo vem de servicos/analises.py.
   ===================================================================== */

// Cor de cada motivo de saída. A cor segue o MOTIVO (nunca a posição no ranking), então
// trocar de área não repinta ninguém. Paleta conferida com o validador de daltonismo
// (diferença suficiente entre vizinhas também para deuteranopia/tritanopia).
const COR_MOTIVO = {
  "Proposta de outra empresa": "#FF7A3D",
  "Meta considerada inalcançável": "#4DA3FF",
  "Desempenho abaixo do esperado": "#F2C14E",
  "Reestruturação": "#B983FF",
  "Mudança de cidade": "#3DDC97",
};
const COR_OUTRO_MOTIVO = "#8C7B6E";
const COR_ATIVO = "#5E5046"; // quem ficou: cinza, para quem saiu se destacar

let areaAtual = null;

/** Número em anos com vírgula: 5.3 -> "5,3". */
const umaCasa = v => v.toFixed(1).replace(".", ",");

/* ---------- Filtro por área ---------- */
function desenharFiltro(areas) {
  const caixa = document.getElementById("filtro-areas");
  const opcoes = [{ valor: null, nome: "Todas as áreas" }, ...areas.map(a => ({ valor: a, nome: a }))];
  caixa.innerHTML = "";
  opcoes.forEach(o => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "pilula" + (o.valor === areaAtual ? " escolhida" : "");
    b.setAttribute("aria-pressed", o.valor === areaAtual);
    b.textContent = o.nome;
    b.addEventListener("click", () => { areaAtual = o.valor; carregar(); });
    caixa.appendChild(b);
  });
}

/* ---------- Gráfico de pontos (SVG feito à mão, sem biblioteca) ---------- */
function desenharGrafico(d) {
  const L = 640, A = 420;                       // tamanho do desenho
  const m = { esq: 52, dir: 16, topo: 16, base: 48 }; // margens para os eixos
  const largura = L - m.esq - m.dir, altura = A - m.topo - m.base;

  // Escalas: de 0 até o maior valor (arredondado para cima), iguais nos dois eixos,
  // para a diagonal "nunca promovido" ficar a 45°.
  const maximo = Math.max(2, Math.ceil(Math.max(...d.pontos.map(p => Math.max(p.casa, p.sem_promocao)))));
  const x = v => m.esq + (v / maximo) * largura;
  const y = v => m.topo + altura - (v / maximo) * altura;
  const passo = maximo > 10 ? 2 : 1;

  let grade = "";
  for (let v = 0; v <= maximo; v += passo) {
    grade += `<line x1="${x(v)}" y1="${m.topo}" x2="${x(v)}" y2="${m.topo + altura}" class="grade"/>
              <text x="${x(v)}" y="${m.topo + altura + 18}" text-anchor="middle" class="eixo-txt">${v}</text>
              <line x1="${m.esq}" y1="${y(v)}" x2="${m.esq + largura}" y2="${y(v)}" class="grade"/>
              <text x="${m.esq - 8}" y="${y(v) + 4}" text-anchor="end" class="eixo-txt">${v}</text>`;
  }

  // Faixa de risco (do padrão principal), sombreada.
  let zona = "";
  if (d.zona) {
    const z = d.zona;
    zona = `<rect x="${x(z.casa_min)}" y="${y(maximo)}" width="${Math.max(x(z.casa_max) - x(z.casa_min), 4)}"
                  height="${y(z.sem_min) - y(maximo)}" class="zona"/>
            <text x="${x(z.casa_min) + 6}" y="${y(maximo) + 16}" class="zona-txt">faixa de risco</text>`;
  }

  // Diagonal: quem está em cima dela nunca foi promovido (tempo sem promoção = tempo de casa).
  const diagonal = `<line x1="${x(0)}" y1="${y(0)}" x2="${x(maximo)}" y2="${y(maximo)}" class="diagonal"/>
    <text x="${x(maximo) - 6}" y="${y(maximo) + 30}" text-anchor="end" class="diagonal-txt"
          transform="rotate(-${Math.atan(altura / largura) * 180 / Math.PI} ${x(maximo) - 6} ${y(maximo) + 30})">nunca promovido</text>`;

  // Pontos: primeiro quem ficou (cinza, embaixo), depois quem saiu (colorido, por cima).
  const ordenados = [...d.pontos].sort((a, b) => a.saiu - b.saiu);
  const pontos = ordenados.map((p, i) => {
    const cor = p.saiu ? (COR_MOTIVO[p.motivo] || COR_OUTRO_MOTIVO) : COR_ATIVO;
    const r = p.saiu ? 7 : 5.5;
    const classe = `ponto ${p.saiu ? "saiu" : "ficou"} ${p.em_risco ? "risco" : ""}`;
    const rotulo = `${p.nome}, ${p.cargo}. ${umaCasa(p.casa)} anos de casa, ${umaCasa(p.sem_promocao)} anos sem promoção.` +
      (p.saiu ? ` Saiu em ${p.data_saida}: ${p.motivo}.` : p.em_risco ? " Na faixa de risco." : "");
    return `<circle cx="${x(p.casa)}" cy="${y(p.sem_promocao)}" r="${r}" fill="${cor}" class="${classe}"
              data-i="${d.pontos.indexOf(p)}" tabindex="0" role="button" aria-label="${seguro(rotulo)}"
              style="--atraso:${Math.min(i * 6, 500)}ms"/>`;
  }).join("");

  document.getElementById("grafico").innerHTML = `
    <svg viewBox="0 0 ${L} ${A}" role="img" aria-label="Gráfico: tempo de casa por tempo sem promoção, ${d.pontos.length} pessoas">
      ${grade}${zona}${diagonal}
      <line x1="${m.esq}" y1="${m.topo + altura}" x2="${m.esq + largura}" y2="${m.topo + altura}" class="eixo"/>
      <line x1="${m.esq}" y1="${m.topo}" x2="${m.esq}" y2="${m.topo + altura}" class="eixo"/>
      <text x="${m.esq + largura / 2}" y="${A - 6}" text-anchor="middle" class="eixo-titulo">Tempo de casa (anos)</text>
      <text x="14" y="${m.topo + altura / 2}" text-anchor="middle" class="eixo-titulo"
            transform="rotate(-90 14 ${m.topo + altura / 2})">Tempo sem promoção (anos)</text>
      ${pontos}
    </svg>`;

  // Dica ao passar o mouse e ficha ao clicar (ou Enter no teclado).
  document.querySelectorAll("#grafico .ponto").forEach(c => {
    const p = d.pontos[Number(c.dataset.i)];
    c.addEventListener("mouseenter", () => mostrarDicaPonto(c, p));
    c.addEventListener("focus", () => mostrarDicaPonto(c, p));
    c.addEventListener("mouseleave", esconderDica);
    c.addEventListener("blur", esconderDica);
    c.addEventListener("click", () => abrirFicha(p.matricula, c));
    c.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); abrirFicha(p.matricula, c); } });
  });
}

function mostrarDicaPonto(alvo, p) {
  const dica = document.getElementById("dica");
  const situacao = p.saiu
    ? `<div class="alerta saida"><span class="bolinha" style="background:${COR_MOTIVO[p.motivo] || COR_OUTRO_MOTIVO}"></span>Saiu em ${p.data_saida} · ${seguro(p.motivo)}</div>`
    : p.em_risco ? `<div class="alerta risco">Na faixa de risco</div>` : "";
  dica.innerHTML = `<strong>${seguro(p.nome)}</strong>${seguro(p.cargo)} · ${seguro(p.area)}<br>
    <span class="area">${umaCasa(p.casa)} anos de casa · ${umaCasa(p.sem_promocao)} sem promoção</span>${situacao}`;
  dica.hidden = false;
  const r = alvo.getBoundingClientRect();
  const largura = dica.offsetWidth, altura = dica.offsetHeight;
  dica.style.left = `${Math.max(8, Math.min(r.left + r.width / 2 - largura / 2, window.innerWidth - largura - 8))}px`;
  const topo = r.top - altura - 10;
  dica.style.top = `${topo < 8 ? r.bottom + 10 : topo}px`;
}

/* ---------- Resumo acima do gráfico: por que saíram e quem ficou ----------
   Substitui a legenda em linha (pedido da Jéssica, 08/12/2026: os números tinham a mesma fonte e cor
   do texto e confundiam). Agora cada grupo é um cartãozinho: número grande em cima, nome pequeno embaixo.
   Os números são só contagens do que veio do Python (d.motivos, d.total_ativos, leitura.pessoas_risco).
   Passar o mouse (ou clicar, para fixar) num cartão acende só esses pontos no gráfico. */
function desenharLegenda(d) {
  const totalSaidas = d.motivos.reduce((soma, m) => soma + m.quantidade, 0);
  const naFaixa = d.leitura.pessoas_risco.length;
  const cor = m => COR_MOTIVO[m] || COR_OUTRO_MOTIVO;

  // Barra empilhada: cada pedaço tem a largura da quantidade de saídas daquele motivo.
  const barra = d.motivos.map(m => `
    <span class="pedaco" data-foco="motivo" data-valor="${seguro(m.motivo)}" style="flex:${m.quantidade};background:${cor(m.motivo)}"
          title="${seguro(m.motivo)}: ${m.quantidade} de ${totalSaidas}"></span>`).join("");

  const cartao = (foco, valor, numero, nome, enfeite, apoio) => `
    <button type="button" class="chip" data-foco="${foco}" data-valor="${seguro(valor)}" aria-pressed="false" title="${seguro(nome)}">
      <span class="chip-topo">${enfeite}<strong class="chip-num">${formatoInteiro.format(numero)}</strong>${apoio ? `<small>${apoio}</small>` : ""}</span>
      <span class="chip-nome">${seguro(nome)}</span>
    </button>`;

  const motivos = d.motivos.map(m => cartao("motivo", m.motivo, m.quantidade, m.motivo,
    `<span class="bolinha" style="background:${cor(m.motivo)}"></span>`, `de ${totalSaidas}`)).join("");

  document.getElementById("legenda").innerHTML = `
    <div class="resumo-bloco">
      <div class="resumo-cab"><span>Por que saíram · passe o mouse para ver no gráfico</span></div>
      ${totalSaidas ? `<div class="barra-motivos" aria-hidden="true">${barra}</div>
      <div class="chips">${motivos}</div>` : `<p class="apoio-escuro">Ninguém saiu desta área.</p>`}
    </div>
    <div class="resumo-bloco ficaram">
      <div class="resumo-cab"><span>Quem ficou</span></div>
      <div class="chips">
        ${cartao("ficou", "", d.total_ativos, "Ativos hoje", `<span class="bolinha" style="background:${COR_ATIVO}"></span>`, "")}
        ${cartao("risco", "", naFaixa, "Na faixa de risco", `<span class="bolinha anelada"></span>`, naFaixa ? "" : "ninguém")}
      </div>
    </div>`;

  // Destaque no gráfico: "foco" temporário ao passar o mouse; clique fixa (e clicar de novo solta).
  const caixa = document.getElementById("legenda");
  let fixo = null;
  const aplicar = alvo => {
    const svg = document.querySelector("#grafico svg");
    if (!svg) return;
    svg.classList.toggle("focando", !!alvo);
    svg.querySelectorAll(".ponto").forEach(c => {
      const p = d.pontos[Number(c.dataset.i)];
      const acende = alvo && (
        (alvo.dataset.foco === "motivo" && p.saiu && p.motivo === alvo.dataset.valor) ||
        (alvo.dataset.foco === "ficou" && !p.saiu) ||
        (alvo.dataset.foco === "risco" && !p.saiu && p.em_risco));
      c.classList.toggle("em-foco", !!acende);
    });
    caixa.querySelectorAll("[data-foco]").forEach(el => {
      const mesmo = alvo && el.dataset.foco === alvo.dataset.foco && el.dataset.valor === alvo.dataset.valor;
      el.classList.toggle("ativo", !!mesmo);
      if (el.matches(".chip")) el.setAttribute("aria-pressed", String(!!(fixo && mesmo)));
    });
  };
  caixa.querySelectorAll("[data-foco]").forEach(el => {
    el.addEventListener("mouseenter", () => aplicar(el));
    el.addEventListener("focus", () => aplicar(el));
    el.addEventListener("mouseleave", () => aplicar(fixo));
    el.addEventListener("blur", () => aplicar(fixo));
    el.addEventListener("click", () => {
      const mesmo = fixo && fixo.dataset.foco === el.dataset.foco && fixo.dataset.valor === el.dataset.valor;
      fixo = mesmo ? null : el;
      aplicar(fixo || el);
    });
  });
}

/* ---------- Três números do topo ----------
   Só contagens do que o Python mandou (nenhuma regra nova):
   - Saíram: total_saidas, separado por tipo de saída (coluna Tipo da aba Desligamentos).
   - Motivo mais citado: o primeiro da lista de motivos (o Python já manda do maior para o menor).
   - Ativos em risco hoje: tamanho da lista "pessoas_risco" (a mesma faixa sombreada do gráfico). */
function desenharNumeros(d) {
  const l = d.leitura;
  const saidas = d.pontos.filter(p => p.saiu);
  const pediram = saidas.filter(p => p.tipo_saida.startsWith("Pedido")).length;
  const dispensadas = saidas.filter(p => p.tipo_saida.startsWith("Dispensa")).length;
  document.getElementById("kpi-saidas").textContent = formatoInteiro.format(d.total_saidas);
  document.getElementById("kpi-saidas-apoio").textContent = d.total_saidas
    ? `${pediram} ${pediram === 1 ? "pediu" : "pediram"} demissão · ${dispensadas} ${dispensadas === 1 ? "dispensada" : "dispensadas"}`
    : "ninguém saiu desta área";

  const [primeiro, segundo] = d.motivos;
  const motivo = document.getElementById("kpi-motivo"), motivoApoio = document.getElementById("kpi-motivo-apoio");
  if (!primeiro) {
    motivo.textContent = "—"; motivoApoio.textContent = "sem saídas para comparar"; motivo.title = "";
  } else if (segundo && segundo.quantidade === primeiro.quantidade) {
    // Empate: não existe "o" motivo principal, então a tela diz isso em vez de escolher um.
    const empatados = d.motivos.filter(m => m.quantidade === primeiro.quantidade);
    motivo.textContent = `${primeiro.quantidade} de ${d.total_saidas}`;
    motivoApoio.textContent = `empate entre ${empatados.length} motivos`;
    motivoApoio.title = empatados.map(m => m.motivo).join(", ");
  } else {
    motivo.textContent = `${primeiro.quantidade} de ${d.total_saidas}`;
    motivoApoio.textContent = primeiro.motivo;
    motivoApoio.title = primeiro.motivo;
  }

  const naFaixa = l.pessoas_risco.length;
  document.getElementById("kpi-risco").textContent = formatoInteiro.format(naFaixa);
  // Frase curta no cartão; a frase inteira do Python aparece ao passar o mouse.
  const apoioRisco = document.getElementById("kpi-risco-apoio");
  apoioRisco.textContent = d.zona ? "no perfil de quem saiu (área sombreada)"
    : naFaixa === l.numero ? l.numero_rotulo.replace(/^pessoas ativas /, "")
    : "ativos na faixa de risco";
  apoioRisco.title = naFaixa === l.numero ? l.numero_rotulo : "";
}

/* ---------- Conclusão ao lado do gráfico (texto escrito pelo Python) ---------- */
function desenharLeitura(d) {
  const l = d.leitura;
  document.getElementById("titulo-analise").textContent = l.titulo;
  document.getElementById("paragrafos").innerHTML = l.paragrafos.map(t => `<p>${seguro(t)}</p>`).join("");
  document.getElementById("acao").textContent = l.acao;

  // Tabela de quem está na faixa: cada linha abre a ficha.
  document.getElementById("qtd-risco").textContent = `(${l.pessoas_risco.length})`;
  const lista = document.getElementById("lista-risco");
  lista.innerHTML = l.pessoas_risco.length ? `
    <table>
      <thead><tr><th>Nome</th><th>Cargo</th><th>Sem promoção</th></tr></thead>
      <tbody>${l.pessoas_risco.map(p => `
        <tr class="clicavel" data-matricula="${p.matricula}" tabindex="0" title="Abrir a ficha">
          <td>${seguro(p.nome)}</td><td>${seguro(p.cargo)}</td><td>${p.sem_promocao}</td></tr>`).join("")}</tbody>
    </table>` : "<p class='apoio-escuro'>Ninguém está na faixa de risco nesta área.</p>";
  lista.querySelectorAll("[data-matricula]").forEach(tr => {
    tr.addEventListener("click", () => abrirFicha(tr.dataset.matricula, tr));
    tr.addEventListener("keydown", e => { if (e.key === "Enter") abrirFicha(tr.dataset.matricula, tr); });
  });
}

/* ---------- Tabela de quem saiu (para quem prefere ler os dados, ou não distingue as cores) ---------- */
function desenharTabela(d) {
  const saidas = d.pontos.filter(p => p.saiu).sort((a, b) => a.motivo.localeCompare(b.motivo));
  document.getElementById("qtd-saidas").textContent = `(${saidas.length})`;
  document.getElementById("tabela").innerHTML = saidas.length ? `
    <table>
      <thead><tr><th>Nome</th><th>Cargo</th><th>Saída</th><th>Motivo</th><th>Tempo de casa</th><th>Sem promoção</th></tr></thead>
      <tbody>${saidas.map(p => `<tr class="clicavel" data-matricula="${p.matricula}" tabindex="0" title="Abrir a ficha"><td>${seguro(p.nome)}</td><td>${seguro(p.cargo)}</td><td>${p.data_saida}</td>
        <td><span class="bolinha" style="background:${COR_MOTIVO[p.motivo] || COR_OUTRO_MOTIVO}"></span> ${seguro(p.motivo)}</td><td>${umaCasa(p.casa)} anos</td><td>${umaCasa(p.sem_promocao)} anos</td></tr>`).join("")}</tbody>
    </table>` : "<p class='apoio-escuro'>Ninguém saiu nesta área.</p>";
  document.querySelectorAll("#tabela [data-matricula]").forEach(tr => {
    tr.addEventListener("click", () => abrirFicha(tr.dataset.matricula, tr));
    tr.addEventListener("keydown", e => { if (e.key === "Enter") abrirFicha(tr.dataset.matricula, tr); });
  });
}

/* ---------- Carregar ---------- */
async function carregar() {
  const corpo = document.querySelector("main");
  corpo.classList.add("trocando");
  try {
    const url = "/api/analises" + (areaAtual ? `?area=${encodeURIComponent(areaAtual)}` : "");
    const resposta = await fetch(url);
    const d = await resposta.json();
    if (!resposta.ok) throw new Error(d.erro || "Não consegui ler a planilha.");
    desenharFiltro(d.areas);
    desenharNumeros(d);
    desenharGrafico(d);
    desenharLegenda(d);
    desenharLeitura(d);
    desenharTabela(d);
  } catch (erro) {
    const aviso = document.getElementById("aviso-erro");
    aviso.textContent = erro.message;
    aviso.hidden = false;
  } finally {
    corpo.classList.remove("trocando");
  }
}

// Se alguém gravar uma promoção pela ficha aberta aqui, o gráfico se refaz na hora.
window.aoGravar = () => carregar();
carregar();
