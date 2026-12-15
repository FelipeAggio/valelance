"""Depois da disputa — julgamento, resultado e homologação.

Para cada item que o cliente disputou, consulta o PNCP e diz em que pé está: proposta
ainda aberta, em julgamento, homologado (para quem e por quanto) ou cancelado. Monta a
mensagem de WhatsApp do dia. Não envia nada: você abre o link wa.me e manda.

Uso:
    python acompanhamento.py                   # todas as linhas de disputadas.csv
    python acompanhamento.py <link> [item]     # confere uma licitação, sem cadastrar nada
    python acompanhamento.py --teste

disputadas.csv (você mantém, separador ";"), uma linha por item disputado:
    cliente;whatsapp;cnpj;link;item;meu_preco
    Estúdio Pinus;5549999999999;12345678000199;https://pncp.gov.br/app/editais/.../2026/9251;2;23,90

CNPJ em branco: a comparação passa a ser pelo preço, que é indício e não prova de quem venceu.
"""
import csv
import re
import sys
from datetime import date
from urllib.parse import quote

import edital
import robo
import viabilidade

DISPUTADAS = robo.PASTA / "disputadas.csv"
SAIDA = robo.PASTA / "acompanhamento.csv"
ENCERRADO = ("cancelad", "fracassad", "desert", "anulad", "revogad")


def so_digitos(s):
    return re.sub(r"\D", "", str(s or ""))


def resultados(cnpj, ano, seq, n_item):
    """Resultados publicados do item. Item ainda não julgado devolve corpo vazio."""
    url = f"{edital.PNCP.format(cnpj=cnpj, ano=ano, seq=seq)}/itens/{n_item}/resultados"
    lista = robo.get(url, tentativas=3)
    lista = lista if isinstance(lista, list) else []
    return [r for r in lista if not r.get("dataCancelamento")]


def situacao(c, item, res, meu_preco=None, cnpj_cliente=""):
    """Em que pé está o item, em uma frase, e o estado pra decidir o que mandar."""
    nome_sit = (item.get("situacaoCompraItemNome") or "").lower()
    if any(p in nome_sit for p in ENCERRADO):
        return {"estado": "encerrado", "texto": f"Item {nome_sit} pelo órgão — não houve contratação."}
    if not res:
        fim = edital.data(c.get("dataEncerramentoProposta"))
        aberta = (c.get("dataEncerramentoProposta") or "")[:10] >= f"{date.today():%Y-%m-%d}"
        return {"estado": "aberta" if aberta else "julgando",
                "texto": f"Proposta aberta até {fim}." if aberta
                         else f"Disputa encerrada em {fim}, resultado ainda não publicado."}
    r = max(res, key=lambda x: x.get("sequencialResultado") or 0)
    unit, total = r.get("valorUnitarioHomologado"), r.get("valorTotalHomologado")
    vencedor = r.get("nomeRazaoSocialFornecedor") or "fornecedor não identificado"
    nosso = (cnpj_cliente and so_digitos(r.get("niFornecedor")) == so_digitos(cnpj_cliente)) or \
            (not cnpj_cliente and meu_preco is not None and unit is not None and abs(float(unit) - meu_preco) < 0.005)
    texto = (f"Homologado para {vencedor} a {edital.dinheiro(unit)} por unidade "
             f"({edital.dinheiro(total)} no total).")
    if nosso:
        return {"estado": "ganhou", "texto": texto + " É você: aguarde a nota de empenho e conte o prazo de entrega a partir dela."}
    if meu_preco is not None and unit:
        dif = (meu_preco - float(unit)) / float(unit) * 100
        texto += f" Seu preço foi {edital.dinheiro(meu_preco)}, {abs(dif):.0f}% {'acima' if dif > 0 else 'abaixo'}."
    return {"estado": "perdeu" if meu_preco is not None or cnpj_cliente else "resultado", "texto": texto}


def conferir(link, n_item, meu_preco=None, cnpj_cliente=""):
    cnpj, ano, seq = edital.ref(link)
    c = edital.compra(cnpj, ano, seq)
    item = next((i for i in edital.itens(cnpj, ano, seq) if i.get("numeroItem") == n_item), None)
    if not item:
        return {"estado": "erro", "texto": f"Item {n_item} não existe nesta compra.",
                "objeto": c.get("objetoCompra") or "", "link": link}
    s = situacao(c, item, resultados(cnpj, ano, seq, n_item), meu_preco, cnpj_cliente)
    return {**s, "objeto": c.get("objetoCompra") or "", "link": link, "item": n_item}


def msg(cliente, linhas):
    titulo = {"ganhou": "Boa notícia!", "perdeu": "Saiu o resultado.", "encerrado": "Atualização.",
              "julgando": "Acompanhamento do dia.", "aberta": "Acompanhamento do dia.",
              "resultado": "Saiu o resultado."}
    chave = next((e for e in ("ganhou", "perdeu", "resultado", "encerrado", "julgando", "aberta")
                  if any(l["estado"] == e for l in linhas)), "aberta")
    corpo = "".join(f"\n\n{i}) {l['objeto'][:90]}\nItem {l['item']}: {l['texto']}\n{l['link']}"
                    for i, l in enumerate(linhas, 1))
    return f"Olá, {cliente}! {titulo[chave]}{corpo}"


def main():
    if not DISPUTADAS.exists():
        sys.exit(f"Crie {DISPUTADAS.name} com: cliente;whatsapp;cnpj;link;item;meu_preco")
    linhas = list(csv.DictReader(open(DISPUTADAS, encoding="utf-8-sig"), delimiter=";"))
    por_cliente, fones = {}, {}
    for l in linhas:
        preco = viabilidade.numero_br(l["meu_preco"]) if (l.get("meu_preco") or "").strip() else None
        r = conferir(l["link"], int(l["item"]), preco, l.get("cnpj", ""))
        por_cliente.setdefault(l["cliente"], []).append(r)
        fones[l["cliente"]] = l.get("whatsapp", "")
        print(f"  {l['cliente']} · item {l['item']}: {r['texto']}", file=sys.stderr)
    saida = []
    for cliente, rs in por_cliente.items():
        texto = msg(cliente, rs)
        saida.append({"cliente": cliente, "itens": len(rs), "estados": ",".join(sorted({r["estado"] for r in rs})),
                      "whatsapp": f"https://wa.me/{fones[cliente]}?text={quote(texto)}", "mensagem": texto})
        print(f"\n===== {cliente} =====\n{texto}")
    with open(SAIDA, "w", newline="", encoding="utf-8-sig") as o:
        w = csv.DictWriter(o, fieldnames=["cliente", "itens", "estados", "whatsapp", "mensagem"], delimiter=";")
        w.writeheader()
        w.writerows(saida)
    print(f"\n{len(linhas)} disputa(s) de {len(saida)} cliente(s) -> {SAIDA.name}", file=sys.stderr)


def teste():
    aberto = {"dataEncerramentoProposta": "2099-01-01T09:00:00"}
    fechado = {"dataEncerramentoProposta": "2026-11-23T09:00:00"}
    andamento = {"situacaoCompraItemNome": "Em Andamento"}
    assert situacao(aberto, andamento, [])["estado"] == "aberta"
    assert situacao(fechado, andamento, [])["estado"] == "julgando"
    assert situacao(fechado, {"situacaoCompraItemNome": "Cancelado"}, [])["estado"] == "encerrado"
    r = [{"sequencialResultado": 1, "niFornecedor": "12.345.678/0001-99", "nomeRazaoSocialFornecedor": "ESTUDIO PINUS",
          "valorUnitarioHomologado": 23.9, "valorTotalHomologado": 1912.0}]
    assert situacao(fechado, andamento, r, 23.9, "12345678000199")["estado"] == "ganhou"
    assert situacao(fechado, andamento, r, 23.90)["estado"] == "ganhou"  # sem CNPJ, o preço idêntico indica
    perdeu = situacao(fechado, andamento, r, 26.29, "99999999000199")
    assert perdeu["estado"] == "perdeu" and "10% acima" in perdeu["texto"]
    assert "ESTUDIO PINUS" in situacao(fechado, andamento, r)["texto"]
    m = msg("Estúdio Pinus", [{"estado": "ganhou", "objeto": "Caixas em MDF", "item": 2,
                               "texto": "Homologado.", "link": "x"}])
    assert m.startswith("Olá, Estúdio Pinus! Boa notícia!") and "Item 2" in m
    assert so_digitos("12.345.678/0001-99") == "12345678000199"
    print("ok")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--teste"]:
        teste()
    elif args and not args[0].startswith("-"):
        r = conferir(args[0], int(args[1]) if len(args) > 1 else 1)
        print(f"{r['objeto']}\nItem {r.get('item', '?')}: {r['texto']}")
    elif args:
        sys.exit(__doc__.split("Uso:")[1].strip())
    else:
        main()
