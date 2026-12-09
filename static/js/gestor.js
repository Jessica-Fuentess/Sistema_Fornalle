/* =====================================================================
   gestor.js · Tela "Visão do gestor" (relatório de uma equipe).
   O Python (servicos/gestor.py) manda tudo pronto: a equipe, as férias para programar,
   quem está há 3 anos ou mais sem promoção e o texto da análise. Aqui só desenhamos.
   O botão "Imprimir ou salvar em PDF" usa a impressão do navegador: o CSS de impressão
   (@media print) esconde o menu e os botões e deixa o relatório em folha A4.
   ===================================================================== */

const escolha = document.getElementById("escolha-gestor");

function tabela(colunas, linhas) {
  if (!linhas.length) return "";
  return `<table class="tabela-relatorio">
    <thead><tr>${colunas.map(c => `<th${c.direita ? ' class="direita"' : ""}>${c.titulo}</th>`).join("")}</tr></thead>
    <tbody>${linhas.map(l => `<tr>${colunas.map(c => `<td${c.direita ? ' class="direita"' : ""}>${c.valor(l)}</td>`).join("")}</tr>`).join("")}</tbody>
  </table>`;
}

/** Nome clicável: abre a ficha (só leitura) da pessoa. */
const nomeClicavel = p => `<button type="button" class="link-pessoa" data-matricula="${p.matricula}">${seguro(p.nome)}</button>`;

function desenhar(d) {
  const g = d.gestor, n = d.numeros;
  document.title = `Fornalle · Equipe de ${g.nome}`;
  document.getElementById("data-ref-rodape").textContent = d.data_referencia;
  document.getElementById("nome-gestor").textContent = g.nome === "Diretoria" ? "Diretoria" : `Equipe de ${g.nome}`;
  document.getElementById("cargo-gestor").textContent = g.nome === "Diretoria"
    ? "Gerentes de área que respondem à Diretoria"
    : `${g.cargo} · ${g.area}`;

  // Números
  const areas = [...new Set(d.pessoas.map(p => p.area))];
  document.getElementById("n-equipe").textContent = formatoInteiro.format(n.equipe);
  // Com até 2 áreas o nome cabe no cartão; com mais (caso da Diretoria) mostra quantas são
  // e a lista inteira aparece ao passar o mouse (antes a lista era cortada no meio).
  const apoioEquipe = document.getElementById("n-equipe-apoio");
  apoioEquipe.textContent = areas.length <= 2
    ? `ativas · ${areas.join(", ")}`
    : `ativas · ${areas.length} áreas`;
  apoioEquipe.title = areas.join(", ");
  document.getElementById("n-ferias").textContent = formatoInteiro.format(n.ferias_programar);
  document.getElementById("n-ferias-apoio").textContent = n.ferias_vencidas
    ? `${plural(n.ferias_vencidas, "vencida", "vencidas")} · ${formatoReal.format(n.custo_vencidas)} já devido`
    : "nenhuma vencida";
  document.getElementById("n-parados").textContent = formatoInteiro.format(n.parados);
  document.getElementById("n-parados-apoio").textContent = `de ${plural(n.equipe, "pessoa", "pessoas")}`;
  document.getElementById("n-risco").textContent = formatoInteiro.format(n.risco);
  document.getElementById("n-risco-apoio").textContent = n.saidas
    ? `${plural(n.saidas, "saída", "saídas")} da equipe na planilha`
    : "nenhuma saída da equipe na planilha";

  // "O que fazer agora": até 3 linhas, só com o que o relatório já calcula (férias vencidas,
  // férias que vencem em 60 dias e pessoas na zona de risco). Nenhuma conta nova.
  const primeiros = (lista, n = 3) => {
    // Uma pessoa pode ter mais de um período: cada nome aparece uma vez (primeiro nome + último sobrenome).
    const unicos = [...new Set(lista.map(x => x.nome))].map(nome => nome.split(" ")[0] + " " + nome.split(" ").slice(-1)[0]);
    return unicos.slice(0, n).join(", ") + (unicos.length > n ? ` e mais ${unicos.length - n}` : "");
  };
  const vencidas = d.ferias.filter(f => f.situacao === "vencida");
  const vencendo = d.ferias.filter(f => f.situacao === "vencendo");
  const emRisco = d.pessoas.filter(p => p.risco);
  const acoes = [];
  if (vencidas.length) acoes.push(["vencida", `Programar ${plural(vencidas.length, "período de férias vencido", "períodos de férias vencidos")} ` +
    `(${formatoReal.format(n.custo_vencidas)} já devido): ${primeiros(vencidas)}.`]);
  if (vencendo.length) acoes.push(["vencendo", `${plural(vencendo.length, "período vence", "períodos vencem")} nos próximos 60 dias: ${primeiros(vencendo)}.`]);
  if (emRisco.length) acoes.push(["risco", `Conversar sobre carreira com ${plural(emRisco.length, "pessoa", "pessoas")} em risco de sair: ${primeiros(emRisco)}.`]);
  document.getElementById("resumo-acoes").innerHTML = acoes.length
    ? acoes.map(([tipo, texto]) => `<li class="${tipo}"><span class="ponto-acao"></span>${seguro(texto)}</li>`).join("")
    : `<li class="ok"><span class="ponto-acao"></span>Nada urgente: nenhuma férias vencida ou vencendo e ninguém em risco.</li>`;

  // Contagens nos botões das tabelas fechadas.
  document.getElementById("qtd-ferias").textContent = `(${d.ferias.length})`;
  document.getElementById("qtd-parados").textContent = `(${d.parados.length})`;
  document.getElementById("qtd-saidas").textContent = `(${d.analise.saidas.length})`;

  // Mapa da equipe: círculo + nome + cargo (no papel o nome precisa aparecer escrito).
  document.getElementById("mapa-equipe").innerHTML = d.pessoas.map((p, i) => `
    <button type="button" class="membro" data-matricula="${p.matricula}" title="${seguro(p.nome)} · ${seguro(p.cargo)} · ${seguro(p.area)}">
      <span class="pessoa" style="background:${COR_AREA[p.area] || "var(--texto-suave)"};--atraso:${i * 25}ms"
        ${p.alerta ? `data-alerta="${p.alerta}"` : ""}>${seguro(p.iniciais)}${p.risco ? '<span class="marca-risco" title="Em risco de sair">!</span>' : ""}</span>
      <span class="membro-texto"><strong>${seguro(p.nome)}</strong>
        <small>${seguro(p.cargo)}${areas.length > 1 ? ` · ${seguro(p.area)}` : ""}</small>
        <small>${seguro(p.tempo_casa)} de casa</small>
        ${p.alerta_texto ? `<small class="selo ${p.alerta}">${ICONE[p.alerta]}${seguro(p.alerta_texto)}</small>` : ""}</span>
    </button>`).join("");

  // Férias para programar
  document.getElementById("ferias-apoio").textContent = d.ferias.length
    ? `Períodos ainda sem data, do prazo mais próximo para o mais distante. ` +
      `Custo de cada período: salário atual × 4/3.` +
      (n.ferias_programadas ? ` Outros ${plural(n.ferias_programadas, "período já está programado", "períodos já estão programados")}.` : "")
    : `Nenhum período sem data.` +
      (n.ferias_programadas ? ` ${plural(n.ferias_programadas, "período já está programado", "períodos já estão programados")}.` : "");
  document.getElementById("tabela-ferias").innerHTML = tabela([
    { titulo: "Pessoa", valor: f => nomeClicavel(f) },
    { titulo: "Período aquisitivo", valor: f => f.periodo },
    { titulo: "Limite para tirar", valor: f => f.limite },
    { titulo: "Situação", valor: f => `<span class="situacao ${f.situacao}">${f.situacao !== "prazo" ? ICONE[f.situacao] : ""}${seguro(f.texto)}</span>` },
    { titulo: "Custo", direita: true, valor: f => formatoReal.format(f.custo) },
  ], d.ferias);

  // 3 anos ou mais sem promoção
  document.getElementById("parados-apoio").textContent = d.parados.length
    ? "Tempo contado da última promoção (ou da admissão) até a data dos dados. Quem está na zona de risco da área aparece marcado."
    : "Ninguém da equipe está há 3 anos ou mais sem promoção.";
  document.getElementById("tabela-parados").innerHTML = tabela([
    { titulo: "Pessoa", valor: p => nomeClicavel(p) },
    { titulo: "Cargo", valor: p => seguro(p.cargo) },
    { titulo: "Sem promoção", valor: p => `<strong>${p.sem_promocao}</strong>` },
    { titulo: "Desde", valor: p => seguro(p.desde) },
    { titulo: "Risco de sair", valor: p => p.risco ? '<span class="situacao vencida">Na zona de risco</span>' : "—" },
  ], d.parados);

  // Análises
  document.getElementById("analise-texto").innerHTML = d.analise.paragrafos.map(t => `<p>${seguro(t)}</p>`).join("");
  document.getElementById("tabela-saidas").innerHTML = d.analise.saidas.length
    ? tabela([
      { titulo: "Pessoa", valor: s => seguro(s.nome) },
      { titulo: "Cargo", valor: s => seguro(s.cargo) },
      { titulo: "Saída", valor: s => s.data },
      { titulo: "Tipo", valor: s => seguro(s.tipo) },
      { titulo: "Motivo informado", valor: s => seguro(s.motivo) },
    ], d.analise.saidas)
    : "";

  // Tabela vazia: o botão "Ver..." não aparece (o texto acima já diz que não há ninguém).
  document.querySelectorAll(".detalhe-tabela").forEach(det => {
    det.hidden = det.querySelector("[id^=tabela-]").innerHTML.trim() === "";
  });

  // Clique em qualquer nome ou círculo abre a ficha (só leitura).
  document.querySelectorAll("[data-matricula]").forEach(el =>
    el.addEventListener("click", () => abrirFicha(el.dataset.matricula, el)));
}

async function carregar(nome) {
  try {
    const resposta = await fetch(`/api/gestor${nome ? `?nome=${encodeURIComponent(nome)}` : ""}`);
    const d = await resposta.json();
    if (!resposta.ok) throw new Error(d.erro || "Não consegui ler a planilha.");
    if (!escolha.options.length) {
      escolha.innerHTML = d.gestores.map(g =>
        `<option value="${seguro(g.nome)}">${seguro(g.nome)}${g.nome === "Diretoria" ? "" : ` · ${seguro(g.area)}`} (${g.equipe})</option>`).join("");
    }
    escolha.value = d.gestor.nome;
    // O endereço guarda o gestor escolhido: F5 ou um link abrem a mesma equipe.
    history.replaceState(null, "", `/gestor?nome=${encodeURIComponent(d.gestor.nome)}`);
    desenhar(d);
  } catch (erro) {
    const aviso = document.getElementById("aviso-erro");
    aviso.textContent = erro.message;
    aviso.hidden = false;
  }
}

escolha.addEventListener("change", () => carregar(escolha.value));
document.getElementById("imprimir").addEventListener("click", () => window.print());
// No papel/PDF, as tabelas saem abertas (o relatório impresso tem que ter tudo); depois voltam como estavam.
let abertasAntes = [];
window.addEventListener("beforeprint", () => {
  abertasAntes = [...document.querySelectorAll("details")].map(det => det.open);
  document.querySelectorAll("details").forEach(det => { det.open = true; });
});
window.addEventListener("afterprint", () => {
  document.querySelectorAll("details").forEach((det, i) => { det.open = abertasAntes[i] ?? false; });
});
carregar(new URLSearchParams(location.search).get("nome"));
