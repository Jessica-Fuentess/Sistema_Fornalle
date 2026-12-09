/* =====================================================================
   sobre.js · Tela "Sobre os dados"
   Pede ao servidor (/api/sobre) as abas lidas, as regras de cálculo e as conferências
   da planilha, e só mostra. Nenhuma conta é feita aqui: tudo vem de servicos/sobre.py.
   ===================================================================== */

const ICONE_OK = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>`;
const ICONE_AVISO = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4 21 19.5H3zM12 10v4.5M12 17.2v.3"/></svg>`;

async function carregarSobre() {
  try {
    const resposta = await fetch("/api/sobre");
    const d = await resposta.json();
    if (!resposta.ok) throw new Error(d.erro || "Não consegui ler a planilha.");

    // 1. Fonte: arquivo, data de referência e abas.
    document.getElementById("arquivo").textContent = d.arquivo;
    document.getElementById("fluxo-arquivo").textContent = d.arquivo;
    document.getElementById("referencia").textContent = d.data_referencia;
    document.getElementById("abas").innerHTML = d.abas.map(a => `
      <tr><td><strong>${seguro(a.aba)}</strong></td><td>${a.linhas === null ? "—" : formatoInteiro.format(a.linhas)}</td><td>${seguro(a.uso)}</td></tr>`).join("");

    // 2. Conferências: ok (verde) ou aviso (âmbar), com até 5 exemplos.
    const avisos = d.conferencias.filter(c => c.situacao === "aviso").length;
    document.getElementById("resumo-conferencias").textContent =
      `${d.conferencias.length} conferências a cada vez que a planilha é lida: ` +
      (avisos ? `${d.conferencias.length - avisos} sem problema e ${avisos} com aviso.` : "nenhum problema encontrado.");
    document.getElementById("conferencias").innerHTML = d.conferencias.map(c => `
      <li class="conferencia ${c.situacao}">
        <span class="conferencia-icone">${c.situacao === "ok" ? ICONE_OK : ICONE_AVISO}</span>
        <div>
          <strong>${seguro(c.nome)}</strong>
          <p>${seguro(c.texto)}</p>
          ${c.exemplos.length ? `<p class="exemplos">${c.exemplos.map(seguro).join(" · ")}</p>` : ""}
        </div>
        <span class="conferencia-qtd">${c.situacao === "ok" ? "ok" : `${c.quantidade} ${c.quantidade === 1 ? "caso" : "casos"}`}</span>
      </li>`).join("");

    // 3. Regras de cálculo.
    document.getElementById("regras").innerHTML = d.regras.map(r => `
      <article class="regra-cartao" id="regra-${r.id}">
        <h3>${seguro(r.nome)}</h3>
        <p>${seguro(r.texto)}</p>
      </article>`).join("");

    // Se o endereço veio com #regra-..., rola até ela e acende (links do ícone "Como calculamos").
    const alvo = location.hash && document.querySelector(location.hash);
    if (alvo) { alvo.scrollIntoView({ block: "center" }); alvo.classList.add("piscar"); }
  } catch (erro) {
    const aviso = document.getElementById("aviso-erro");
    aviso.textContent = erro.message;
    aviso.hidden = false;
  }
}

carregarSobre();
