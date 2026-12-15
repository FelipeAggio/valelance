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
import re
import sys
import urllib.request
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
    "Atestado de capacidade": r"atestado[s]?( de| \(s\) de)? capacidade t[eé]cnica",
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
        if not (a.get("titulo") or "").lower().endswith(".pdf"):
            continue  # zip, doc e planilha ficam de fora: entram no resumo só como link
        arq = baixar(a["url"], EDITAIS / f"{cnpj}-{ano}-{seq}-{a['sequencialDocumento']}.pdf")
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
        "Abertura": data(c.get("dataAberturaProposta")),
        "Disputa": f'{c.get("modoDisputaNome") or "—"} · {robo.portal_de(c)}',
        "Situação": f'{c.get("situacaoCompraNome") or "—"}'
                    + (" · já tem resultado publicado" if c.get("existeResultado") else ""),
        "Valor estimado": "sigiloso" if (c.get("orcamentoSigilosoCodigo") or 0) > 1
                          else dinheiro(c.get("valorTotalEstimado")),
        "Itens": f"{len(lista)} · reserva ME/EPP: {robo.me_epp(lista)}",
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
"""


def pagina(c, dados, lista, achados, arqs, link):
    def tabela(d):
        return "".join(f"<tr><th>{escape(k)}</th><td>{escape(str(v))}</td></tr>" for k, v in d.items())

    itens_html = "".join(
        f'<div class="item"><b>Item {i["n"]}</b> · {escape(i["qtd"])} · unitário {escape(i["unitario"])}'
        f'<span class="selo">{escape(i["selo"])}</span><br>{escape(i["descricao"])}'
        + (f'<br><span class="fonte">{escape(i["complemento"])}</span>' if i["complemento"] else "")
        + "</div>" for i in lista)
    cl_html = "".join(f"<h3>{escape(r)}</h3>" + "".join(f'<div class="cl">{escape(t)}</div>' for t in ts)
                      for r, ts in achados.items()) or '<p class="fonte">Sem texto extraído dos anexos.</p>'
    arq_html = "".join(f'<li><a href="{escape(a["url"])}">{escape(a.get("titulo") or "arquivo")}</a></li>'
                       for a in arqs)
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Resumo · {escape(c.get("objetoCompra") or "edital")[:60]}</title><style>{ESTILO}</style></head><body><div class="wrap">
<h1>{escape(c.get("objetoCompra") or "Edital")}</h1>
<p class="fonte">Resumo automático · <a href="{escape(link)}">ver no PNCP</a></p>
<h2>A ficha</h2><table>{tabela(dados)}</table>
<h2>Os itens</h2>{itens_html}
<h2>O que o edital diz</h2>{cl_html}
<h2>Arquivos</h2><ul>{arq_html}</ul>
<div class="aviso">Resumo gerado por leitura automática do edital publicado no PNCP. Confira a cláusula no documento
antes de decidir: trecho fora de contexto, anexo digitalizado como imagem e versão retificada não aparecem aqui.</div>
</div></body></html>"""


def main(alvo, pdf=True):
    cnpj, ano, seq = ref(alvo)
    link = f"https://pncp.gov.br/app/editais/{cnpj}/{ano}/{seq}"
    print(f"Lendo {link}", file=sys.stderr)
    c = compra(cnpj, ano, seq)
    lista, arqs = itens(cnpj, ano, seq), arquivos(cnpj, ano, seq)
    achados = clausulas(texto(cnpj, ano, seq, arqs)) if pdf else {}
    dados = ficha(c, lista, arqs)
    destino = robo.PASTA / "output" / f"resumo-{cnpj}-{ano}-{seq}.html"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(pagina(c, dados, [linha_item(i) for i in lista], achados, arqs, link), encoding="utf-8")
    for k, v in dados.items():
        print(f"{k:>16}: {v}")
    print(f"{'Cláusulas':>16}: {', '.join(achados) or 'nenhuma (sem texto extraído)'}")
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
    assert "almoxarifado" in c["Local de entrega"][0]
    assert c["Pagamento"][0].startswith("7.17.")
    assert "Amostra" not in c and "Garantia" not in c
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
