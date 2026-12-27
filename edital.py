"""Resumo de edital — cem páginas numa página.

Pega na API do PNCP o cabeçalho e os itens da licitação, baixa o edital e os anexos e
destaca as cláusulas que decidem participação: prazo e local de entrega, pagamento,
habilitação, amostra, garantia, esclarecimento. Gera uma página HTML e imprime o essencial.

Uso:
    python edital.py https://pncp.gov.br/app/editais/46374500000194/2026/9251
    python edital.py 46374500000194/2026/9251 --sem-pdf   # só o que vem da API (rápido)
    python edital.py --teste

Saída: output/resumo-<cnpj>-<ano>-<seq>.html. Os arquivos ficam em output/editais/ (cache).
É extração automática: o resumo aponta pro edital com a cláusula na mão, não substitui a leitura.
"""
import hashlib
import json
import re
import sys
import urllib.request
from datetime import date
from html import escape
from pathlib import Path

import robo

CONSULTA = "https://pncp.gov.br/api/consulta/v1/orgaos/{cnpj}/compras/{ano}/{seq}"
PNCP = "https://pncp.gov.br/api/pncp/v1/orgaos/{cnpj}/compras/{ano}/{seq}"
EDITAIS = robo.PASTA / "output" / "editais"
PAGINAS = 150  # páginas lidas por arquivo: edital de registro de preços passa de 300 e o resto é tabela

# O que decide participar ou não. A ordem aqui é a ordem no resumo.
ACHADOS = {
    "Prazo de entrega": r"prazo (de|para) (a )?entrega|entregues? (em|no prazo)|remessa [uú]nica|entrega (parcelad|imediat)",
    "Local de entrega": r"local (de|da) entrega|entregues? (no|na) (almoxarifado|sede|endere[cç]o|unidade)|almoxarifado",
    "Pagamento": r"pagamento ser[aá] (efetuado|realizado|feito)|prazo (de|para) (o )?pagamento|liquida[cç][aã]o da despesa",
    "Amostra": r"amostra[s]?\b",
    "Garantia": r"prazo de garantia|garantia (do produto|m[ií]nima|de \d|contra v[ií]cio)",
    "Atestado de capacidade": r"atestado\s*(?:s|\(s\))?\s*(?:de\s+)?capacidade t[eé]cnica",
    "Cadastro e habilitação": r"\bsicaf\b|condi[cç][õo]es de cadastr|regularidade fiscal e trabalhista",
    "Reserva ME/EPP": r"exclusiv[ao][^.]{0,80}(me/epp|microempres|pequeno porte)|cota reservada"
                      r"|lei complementar n?[º°]? ?123",
    "Esclarecimento e impugnação": r"pedidos? de esclarecimento|impugnar? o edital|impugna[cç][aã]o ao edital",
    "Multa e sanção": r"multa (de|moratória|compensatória)|san[cç][õo]es administrativas",
}
MIN, MAX = 60, 900  # trecho curto demais é título de seção; longo demais é a seção inteira


def ref(alvo):
    """Aceita o link do PNCP ou 'cnpj/ano/sequencial'."""
    partes = [p for p in alvo.strip().rstrip("/").split("/") if p]
    cnpj, ano, seq = partes[-3:]
    if not (cnpj.isdigit() and ano.isdigit() and seq.isdigit()):
        sys.exit(f"Não entendi {alvo!r}. Use o link do PNCP ou cnpj/ano/sequencial.")
    return cnpj, ano, str(int(seq))


def compra(cnpj, ano, seq):
    return robo.get(CONSULTA.format(cnpj=cnpj, ano=ano, seq=seq))


def itens(cnpj, ano, seq):
    base, saida, pagina = PNCP.format(cnpj=cnpj, ano=ano, seq=seq), [], 1
    while True:
        lote = robo.get(f"{base}/itens?pagina={pagina}&tamanhoPagina=500", tentativas=3)
        lote = lote if isinstance(lote, list) else []
        saida += lote
        if len(lote) < 500:
            return saida
        pagina += 1


def arquivos(cnpj, ano, seq):
    lista = robo.get(f"{PNCP.format(cnpj=cnpj, ano=ano, seq=seq)}/arquivos?pagina=1&tamanhoPagina=50", tentativas=3)
    return [a for a in (lista if isinstance(lista, list) else []) if a.get("statusAtivo") is not False]


def baixar(url, destino):
    """Guarda o arquivo em disco na primeira vez; depois lê do cache."""
    if not destino.exists() or destino.stat().st_size == 0:
        destino.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=180) as r:
            destino.write_bytes(r.read())
    return destino


def texto(cnpj, ano, seq, arqs):
    """Texto de todos os PDFs da licitação. Sem pypdf instalado, devolve vazio e o resumo segue só com a API."""
    try:
        from pypdf import PdfReader
    except ImportError:
        print("  sem pypdf: resumo só com os dados da API (pip install pypdf)", file=sys.stderr)
        return ""
    partes = []
    for a in arqs:
        arq = baixar(a["url"], EDITAIS / f"{cnpj}-{ano}-{seq}-{a['sequencialDocumento']}.pdf")
        with arq.open("rb") as f:
            if b"%PDF-" not in f.read(1024):
                continue  # o título do PNCP pode ser só "EDITAL"; quem decide é o conteúdo
        try:
            paginas = PdfReader(str(arq)).pages
            partes.append("\n".join(p.extract_text() or "" for p in paginas[:PAGINAS]))
        except Exception as e:  # PDF protegido ou só imagem: não derruba o resumo
            print(f"  não consegui ler {a['titulo']}: {e}", file=sys.stderr)
    return "\n".join(partes)


def paragrafos(txt):
    """Quebra o texto nas cláusulas numeradas ("5.1.", "8.9.1"), que é como o edital é escrito."""
    txt = re.sub(r"[ \t]+", " ", txt)
    partes = re.split(r"\n(?=\s*\d+(?:\.\d+)*\s*[.)\-–]?\s*[A-Za-zÀ-ÿ])", txt)
    return [re.sub(r"\s+", " ", p).strip() for p in partes if p.strip()]


def clausulas(txt, quantos=2):
    """Para cada assunto, os primeiros trechos do edital que falam dele."""
    paras = paragrafos(txt)
    saida = {}
    for rotulo, rx in ACHADOS.items():
        vistos = []
        for p in paras:
            if len(p) < MIN or not re.search(rx, p, re.I):
                continue
            p = p if len(p) <= MAX else p[:MAX].rsplit(" ", 1)[0] + "…"
            if p not in vistos:
                vistos.append(p)
            if len(vistos) == quantos:
                break
        if vistos:
            saida[rotulo] = vistos
    return saida


def dinheiro(v):
    try:
        return f"R$ {float(v):,.2f}".replace(",", "@").replace(".", ",").replace("@", ".")
    except (TypeError, ValueError):
        return "—"


def data(s):
    """'2026-11-23T09:00:00' -> '23/11/2026 às 9h'."""
    if not s:
        return "—"
    d, _, h = str(s).partition("T")
    ano, mes, dia = d.split("-")
    hora = f" às {int(h[:2])}h{h[3:5]}".replace("h00", "h") if len(h) >= 5 else ""
    return f"{dia}/{mes}/{ano}{hora}"


def trecho(rotulo, texto, tamanho=220):
    """O pedaço em volta do que casou: começo de parágrafo costuma falar de outra coisa."""
    m = re.search(ACHADOS[rotulo], texto, re.I)
    ini = max(0, m.start() - 60) if m else 0
    return ("…" if ini else "") + texto[ini:ini + tamanho] + ("…" if ini + tamanho < len(texto) else "")


def travas(c, lista, achados):
    """O que barra quem está começando. Sai da API e dos trechos já extraídos; vai no topo do resumo."""
    pontos = []
    fim = (c.get("dataEncerramentoProposta") or "")[:10]
    if fim:
        faltam = (date(*map(int, fim.split("-"))) - date.today()).days
        pontos.append(("Prazo de proposta", data(c.get("dataEncerramentoProposta"))
                       + (f" · faltam {faltam} dia(s)" if faltam >= 0 else f" · encerrou há {-faltam} dia(s)")))
    benef = sorted({(i.get("tipoBeneficioNome") or "").strip() for i in lista} - {"", "Sem benefício"})
    pontos.append(("Reserva ME/EPP", "; ".join(benef) or "nenhuma informada: concorrência ampla"))
    for rotulo in ("Cadastro e habilitação", "Atestado de capacidade", "Amostra", "Garantia"):
        if rotulo in achados:
            pontos.append((rotulo, trecho(rotulo, achados[rotulo][0])))
    if not achados:
        pontos.append(("Exigências do edital", "não foi possível extrair o texto: conferir no PDF"))
    return dict(pontos)


def ficha(c, lista, arqs):
    """Os dados que a API garante: o que o cliente precisa saber antes de abrir o PDF."""
    org = c.get("orgaoEntidade") or {}
    uni = c.get("unidadeOrgao") or {}
    return {
        "Órgão": f'{org.get("razaoSocial", "—")} · {uni.get("nomeUnidade", "")}'.strip(" ·"),
        "Onde": f'{uni.get("municipioNome", "—")}/{uni.get("ufSigla", "")}'.strip("/"),
        "Compra": f'{c.get("modalidadeNome", "")} {c.get("numeroCompra", "")}/{c.get("anoCompra", "")}'
                  f' · processo {c.get("processo", "—")}',
        "Objeto": c.get("objetoCompra") or "—",
        "Propostas até": data(c.get("dataEncerramentoProposta")),
        "Recebimento desde": data(c.get("dataAberturaProposta")),
        "Modo de disputa": c.get("modoDisputaNome") or "—",
        "Portal na API": c.get("linkSistemaOrigem") or "não informado; confira o edital",
        "Situação": f'{c.get("situacaoCompraNome") or "—"}'
                    + (" · já tem resultado publicado" if c.get("existeResultado") else ""),
        "Valor estimado": "sigiloso" if (c.get("orcamentoSigilosoCodigo") or 0) > 1
                          else dinheiro(c.get("valorTotalEstimado")),
        "Itens": str(len(lista)),
        "Arquivos": f"{len(arqs)} publicados no PNCP",
    }


def linha_item(i):
    benef = (i.get("tipoBeneficioNome") or "").lower()
    selo = " · só ME/EPP" if "exclusiva" in benef else " · cota reservada" if "cota" in benef else ""
    qtd = f'{i.get("quantidade") or 0:g} {i.get("unidadeMedida") or ""}'.strip()
    unit = "sigiloso" if i.get("orcamentoSigiloso") else dinheiro(i.get("valorUnitarioEstimado"))
    return {"n": i.get("numeroItem"), "descricao": i.get("descricao") or "",
            "complemento": i.get("informacaoComplementar") or "", "qtd": qtd,
            "unitario": unit, "total": dinheiro(i.get("valorTotal")), "selo": selo,
            "julgamento": i.get("criterioJulgamentoNome") or ""}


ESTILO = """
:root { --azul:#0042D5; --laranja:#FF670F; --tinta:#0A1433; --tinta-2:#4A5168; --papel:#F6F4EF; --linha:#D9D4C8; }
* { box-sizing:border-box } body { margin:0; background:var(--papel); color:var(--tinta);
  font:16px/1.5 system-ui,"Segoe UI",Roboto,sans-serif; }
.wrap { max-width:860px; margin:0 auto; padding:32px 24px 64px }
h1 { font-size:28px; line-height:1.15; margin:0 0 4px } h2 { font-size:19px; margin:32px 0 10px }
.fonte { color:var(--tinta-2); font-size:14px } a { color:var(--azul) }
table { border-collapse:collapse; width:100%; font-size:15px } td,th { border-bottom:1px solid var(--linha);
  padding:8px 6px; text-align:left; vertical-align:top } th { color:var(--tinta-2); font-weight:600; width:150px }
.item { border:1px solid var(--linha); border-radius:6px; padding:12px; margin:10px 0; background:#fff }
.item b { color:var(--azul) } .selo { color:var(--laranja); font-weight:600 }
.cl { background:#fff; border-left:3px solid var(--azul); padding:10px 12px; margin:8px 0; font-size:15px }
.aviso { background:#FFF3E8; border-left:3px solid var(--laranja); padding:12px; margin:24px 0; font-size:14px }
.guia li { margin:14px 0 } .guia li p { margin:4px 0 } .guia input { width:18px; height:18px; vertical-align:middle }
.guia ul { padding-left:0; list-style:none } .guia ol { padding-left:24px } .btn { display:inline-block;
  background:var(--azul); color:#fff; padding:12px 16px; border-radius:6px; text-decoration:none; margin:4px 8px 4px 0 }
summary { cursor:pointer; font-weight:600; padding:12px 0 } a { overflow-wrap:anywhere }
@media print { .acoes, input { display:none } .wrap { max-width:none; padding:0 } .item, .guia li { break-inside:avoid } }
"""


def guia_participacao(guia, arqs):
    """Orientação conferida para esta compra, com fonte por instrução; sem lista genérica de exigências."""
    if not guia:
        return '<div class="aviso">Guia de participação ainda não conferido para esta compra. Os trechos abaixo são extração automática.</div>'
    documento = next(a for a in arqs if a["sequencialDocumento"] == guia["documento"])
    blocos = []
    for secao in guia["secoes"]:
        tag = "ol" if secao.get("passos") else "ul"
        linhas = []
        for ponto in secao["pontos"]:
            fonte = documento["url"] + f'#page={int(ponto["pagina"])}'
            titulo = escape(ponto["titulo"])
            cab = f'<label><input type="checkbox"> <strong>{titulo}</strong></label>' if secao.get("checklist") else f'<strong>{titulo}</strong>'
            linhas.append(f'<li>{cab}<p>{escape(ponto["texto"])}</p>'
                          f'<a class="fonte" href="{escape(fonte)}" target="_blank" rel="noopener">'
                          f'Edital, p. {int(ponto["pagina"])} · {escape(ponto["clausula"])}</a></li>')
        blocos.append(f'<section><h2>{escape(secao["titulo"])}</h2><{tag}>{"".join(linhas)}</{tag}></section>')
    portal = guia["portal"]
    return (f'<div class="guia"><p class="fonte">Orientação conferida em {escape(guia["conferido_em"])} nas cláusulas citadas. '
            'Confira retificações e a situação atual no portal antes de participar. Marcar a lista ajuda a organizar; não confirma habilitação.</p>'
            f'<div class="acoes"><a class="btn" href="{escape(portal)}" target="_blank" rel="noopener">Abrir portal da disputa</a>'
            '<button type="button" onclick="window.print()">Imprimir ou salvar em PDF</button></div>'
            + "".join(blocos) + '</div>')


def pagina(c, dados, lista, achados, arqs, link, guia=None, barreiras=None):
    def tabela(d):
        return "".join(f"<tr><th>{escape(k)}</th><td>{escape(str(v))}</td></tr>" for k, v in d.items())

    itens_html = "".join(
        f'<div class="item"><b>Item {i["n"]}</b> · {escape(i["qtd"])} · unitário {escape(i["unitario"])}'
        f'<span class="selo">{escape(i["selo"])}</span><p>{escape(i["descricao"][:150])}{"…" if len(i["descricao"]) > 150 else ""}</p>'
        + '<details><summary>Conferir especificação completa</summary>' + escape(i["descricao"])
        + (f'<p>{escape(i["complemento"])}</p>' if i["complemento"] else "") + '</details>'
        + "</div>" for i in lista)
    cl_html = "".join(f"<h3>{escape(r)}</h3>" + "".join(f'<div class="cl">{escape(t)}</div>' for t in ts)
                      for r, ts in achados.items()) or '<p class="fonte">Sem texto extraído dos anexos.</p>'
    arq_html = "".join(f'<li><a href="{escape(a["url"])}">{escape(a.get("titulo") or "arquivo")}</a></li>'
                       for a in arqs)
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Resumo · {escape(c.get("objetoCompra") or "edital")[:60]}</title><style>{ESTILO}</style></head><body><div class="wrap">
<p><a href="../index.html#teste">Vale Lance · voltar à busca</a></p>
<h1>O que precisa e como participar</h1>
<p>{escape(c.get("objetoCompra") or "Edital")}</p>
<p class="fonte"><a href="{escape(link)}" target="_blank" rel="noopener">Conferir compra e arquivos no PNCP</a></p>
{guia_participacao(guia, arqs)}
<h2>O que pode te barrar</h2><table>{tabela(barreiras or {})}</table>
<p class="fonte">Confira cada item no edital: a extração é automática e pode omitir exigência de anexo digitalizado.</p>
<h2>Ficha da oportunidade · dados do PNCP</h2><table>{tabela(dados)}</table>
<h2>Itens e quantidades</h2>{itens_html}
<details><summary>Trechos encontrados automaticamente no edital</summary>{cl_html}</details>
<h2>Arquivos</h2><ul>{arq_html}</ul>
<div class="aviso">Este resumo orienta a leitura e a preparação. Não envia proposta nem faz cadastro.
Exigências e horários devem ser confirmados no edital e no portal da disputa. A extração automática pode omitir texto ou anexos digitalizados.</div>
</div></body></html>"""


def main(alvo, pdf=True):
    cnpj, ano, seq = ref(alvo)
    link = f"https://pncp.gov.br/app/editais/{cnpj}/{ano}/{seq}"
    print(f"Lendo {link}", file=sys.stderr)
    c = compra(cnpj, ano, seq)
    lista, arqs = itens(cnpj, ano, seq), arquivos(cnpj, ano, seq)
    achados = clausulas(texto(cnpj, ano, seq, arqs)) if pdf else {}
    dados = ficha(c, lista, arqs)
    guia = None
    caminho = robo.PASTA / "resumos" / f"{cnpj}-{ano}-{seq}.json"
    if pdf and caminho.exists():
        guia = json.loads(caminho.read_text(encoding="utf-8"))
        documento = next((a for a in arqs if a["sequencialDocumento"] == guia["documento"]), None)
        fonte = EDITAIS / f"{cnpj}-{ano}-{seq}-{guia['documento']}.pdf"
        if not documento or not fonte.exists() or hashlib.sha256(fonte.read_bytes()).hexdigest() != guia["sha256"]:
            raise ValueError("O documento mudou ou não está ativo: conferir o guia antes de gerar o resumo.")
        dados["Portal da disputa (edital)"] = guia["portal"]
    destino = robo.PASTA / "output" / f"resumo-{cnpj}-{ano}-{seq}.html"
    destino.parent.mkdir(parents=True, exist_ok=True)
    barreiras = travas(c, lista, achados)
    destino.write_text(pagina(c, dados, [linha_item(i) for i in lista], achados, arqs, link, guia, barreiras),
                       encoding="utf-8")
    for k, v in dados.items():
        print(f"{k:>16}: {v}")
    print(f"{'Cláusulas':>16}: {', '.join(achados) or 'nenhuma (sem texto extraído)'}")
    print("\n== O que pode te barrar ==")
    for k, v in barreiras.items():
        print(f"  {k}: {v[:120]}")
    print(f"\n{destino}", file=sys.stderr)
    return destino


def teste():
    assert ref("https://pncp.gov.br/app/editais/46374500000194/2026/9251") == ("46374500000194", "2026", "9251")
    assert ref("46374500000194/2026/09251/") == ("46374500000194", "2026", "9251")
    assert data("2026-11-23T09:00:00") == "23/11/2026 às 9h"
    assert data("2026-11-23T14:30:00") == "23/11/2026 às 14h30"
    assert data(None) == "—"
    assert dinheiro(1234.5) == "R$ 1.234,50" and dinheiro(None) == "—"
    txt = ("1. DO OBJETO\n"
           "5.1. O prazo de entrega dos bens é de 15 (quinze) dias corridos, contados do recebimento da nota de "
           "empenho, em remessa única.\n"
           "5.2. Os bens deverão ser entregues no almoxarifado da unidade, na Rua X, Pirituba, São Paulo/SP.\n"
           "7.17. O pagamento será efetuado no prazo de 30 dias, contados da liquidação da despesa.\n")
    c = clausulas(txt)
    assert "15 (quinze) dias corridos" in c["Prazo de entrega"][0]
    # travas: prazo, reserva e exigências que barram quem está começando
    t = travas({"dataEncerramentoProposta": f"{date.today():%Y-%m-%d}T09:00:00"},
               [{"tipoBeneficioNome": "Participação exclusiva para ME/EPP"}, {"tipoBeneficioNome": "Sem benefício"}],
               {"Atestado de capacidade": ["exige atestado de capacidade técnica compatível"]})
    assert "faltam 0 dia" in t["Prazo de proposta"] and t["Reserva ME/EPP"].startswith("Participação exclusiva")
    assert "atestado" in t["Atestado de capacidade"]
    # o trecho começa perto do que casou, não no "7.6." que abre o parágrafo
    longo = "7.6. " + "x " * 80 + "exige atestado de capacidade técnica compatível com o objeto"
    assert trecho("Atestado de capacidade", longo).startswith("…") and "atestado de capacidade" in trecho("Atestado de capacidade", longo)
    assert travas({}, [], {})["Reserva ME/EPP"].startswith("nenhuma informada")
    assert "almoxarifado" in c["Local de entrega"][0]
    assert c["Pagamento"][0].startswith("7.17.")
    assert "Amostra" not in c and "Garantia" not in c
    assert "Atestado de capacidade" in clausulas("9.6. Atestado(s) de capacidade técnica emitido por pessoa jurídica de direito público ou privado.")
    assert "ainda não conferido" in guia_participacao(None, [])
    guia = {"conferido_em": "15/12/2026", "documento": 1, "portal": "https://bllcompras.com",
            "secoes": [{"titulo": "Documentos", "checklist": True, "pontos": [
                {"titulo": "Empresa <teste>", "texto": "Regra & condição", "pagina": 3, "clausula": "4.1"}]}]}
    html = guia_participacao(guia, [{"sequencialDocumento": 1, "url": "https://pncp.gov.br/documento"}])
    assert "#page=3" in html and "checkbox" in html
    assert "Empresa &lt;teste&gt;" in html and "Regra &amp; condição" in html
    # trecho curto é título de seção, não cláusula
    assert clausulas("3. DA AMOSTRA\n") == {}
    assert len(paragrafos("1.1 um\n1.2 dois\n2. três\n")) == 3
    print("ok")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    if args == ["--teste"]:
        teste()
    elif not args or args[0].startswith("-"):
        sys.exit(__doc__.split("Uso:")[1].strip())
    else:
        main(args[0], pdf="--sem-pdf" not in args)
