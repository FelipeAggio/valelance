"""Dá pra participar, e vale a pena? — habilitação e preço.

Posso: confere no cabeçalho e no edital o que trava a participação — prazo de proposta,
reserva ME/EPP, data-limite do cadastro, atestado de capacidade, amostra e visita técnica.
Vale a pena: a partir do custo da peça, do frete e dos impostos, calcula o preço mínimo
(abaixo dele é prejuízo), o preço com a margem desejada e compara com o valor estimado.

Uso:
    python viabilidade.py <link>                                   # só a parte de habilitação
    python viabilidade.py <link> --item 2 --custo 18,50 --frete 240 --imposto 6 --margem 25
    python viabilidade.py <link> --item 2 --cliente "Lopes Limpeza" --custo 18,50   # resto vem do cadastro
    python viabilidade.py <link> --item 2 --custo 18,50 --horas 14 --valor-hora 35
    python viabilidade.py --teste

--cliente lê imposto, margem, frete e valor-hora de clientes.csv (colunas opcionais): o que muda
por edital é só o custo da peça. Valor passado na linha de comando vence o cadastro.

Imposto e margem em % (padrão: 6% do Simples e margem 20%). O custo é por peça; o frete,
do lote inteiro. --horas e --valor-hora dizem se o trabalho se paga melhor que a hora do estúdio.
Nada aqui é parecer de habilitação: é leitura automática pra saber o que conferir no edital.
"""
import csv
import re
import sys
from datetime import date, datetime, timedelta

import edital
import robo
import robo

IMPOSTO, MARGEM = 6.0, 20.0  # Simples Nacional na faixa inicial de comércio e margem de partida
# documentos que o pregão eletrônico cobra de praxe; o edital manda, esta lista só evita esquecimento
DOCUMENTOS = ["Cadastro no Sicaf e no Compras.gov.br (ou no portal do edital)", "Certidão federal (RFB/PGFN)",
              "Certidão FGTS (CRF)", "Certidão trabalhista (CNDT)", "Certidões estadual e municipal",
              "Contrato social / CNPJ e declaração de ME/EPP", "Certificado digital válido para a sala de disputa"]
NUMERO = {"primeiro": 1, "segundo": 2, "terceiro": 3, "quarto": 4, "quinto": 5,
          "sexto": 6, "setimo": 7, "sétimo": 7, "oitavo": 8, "nono": 9, "decimo": 10, "décimo": 10}
PRAZO_CADASTRO = r"(?:(\d{1,2})[º°]?\s*\(?\s*([a-zà-ú]+)?\s*\)?|\b([a-zà-ú]+))\s*dias?\s+[uú]te?(?:il|is)\s+anterior"
CONTEXTO = r"cadastr|sicaf"  # "último dia útil anterior" também aparece em impugnação: ali o prazo é outro
TRAVAS = ("Atestado de capacidade", "Amostra")  # o que costuma barrar fornecedor novo


def pascoa(ano):
    """Domingo de Páscoa (algoritmo gregoriano): dele saem carnaval, sexta santa e Corpus Christi."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes, dia = divmod(h + l - 7 * m + 114, 31)
    return date(ano, mes, dia + 1)


def feriados(ano):
    """Nacionais + carnaval e Corpus Christi, que não são feriado por lei mas param o expediente público.
    Feriado estadual e municipal não entra: confira o calendário do órgão antes de contar com a data."""
    p = pascoa(ano)
    fixos = [(1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15), (11, 20), (12, 25)]
    return {date(ano, m, d) for m, d in fixos} | {p - timedelta(48), p - timedelta(47), p - timedelta(2),
                                                  p + timedelta(60)}


def util(d):
    return d.weekday() < 5 and d not in feriados(d.year)


def dias_uteis_antes(d, n):
    """Data que fica n dias úteis antes de d (o próprio d não conta)."""
    while n > 0:
        d -= timedelta(days=1)
        if util(d):
            n -= 1
    return d


def dias_uteis_entre(a, b):
    """Dias úteis de a (exclusive) até b (inclusive); negativo se b já passou."""
    sinal, ini, fim = (1, a, b) if b >= a else (-1, b, a)
    n, d = 0, ini
    while d < fim:
        d += timedelta(days=1)
        n += util(d)
    return sinal * n


def numero(txt):
    """Dias úteis que o edital exige de antecedência no cadastro: '3º (terceiro) dia útil anterior' -> 3.
    Só vale a ocorrência que fala de cadastro — o PDF vem com quebra de linha no meio da frase."""
    txt = re.sub(r"\s+", " ", txt or "")
    for m in re.finditer(PRAZO_CADASTRO, txt, re.I):
        if not re.search(CONTEXTO, txt[max(0, m.start() - 250):m.start()], re.I):
            continue
        return int(m.group(1)) if m.group(1) else NUMERO.get((m.group(2) or m.group(3) or "").lower())
    return None


def numero_br(s):
    """'18,50' ou '18.50' -> 18.5."""
    return float(str(s).replace(".", "").replace(",", ".") if "," in str(s) else s)


def preco(custo_unit, qtd, frete=0.0, imposto=IMPOSTO, margem=MARGEM):
    """Piso (sem lucro) e preço com margem, embutindo imposto e frete rateado no lote."""
    if qtd <= 0:
        raise ValueError("quantidade do item tem de ser maior que zero")
    i, m = imposto / 100, margem / 100
    if i + m >= 1:
        raise ValueError("imposto + margem passam de 100%: não existe preço possível")
    unit = custo_unit + frete / qtd
    piso, alvo = unit / (1 - i), unit / (1 - i - m)
    return {"custo_unitario": unit, "piso": piso, "preco": alvo, "receita": alvo * qtd,
            "imposto_total": alvo * qtd * i, "custo_total": custo_unit * qtd + frete,
            "lucro": alvo * qtd * (1 - i) - (custo_unit * qtd + frete)}


def habilitacao(c, item, txt, hoje=None):
    """O que trava a participação, na ordem em que trava."""
    hoje = hoje or date.today()
    fim = (c.get("dataEncerramentoProposta") or "")[:10]
    fim_d = datetime.strptime(fim, "%Y-%m-%d").date() if fim else None
    pontos = []
    if fim_d:
        faltam = (fim_d - hoje).days
        pontos.append(("Prazo de proposta", f"{fim_d:%d/%m/%Y}" + (f" · faltam {faltam} dia(s)" if faltam >= 0
                                                                  else f" · encerrou há {-faltam} dia(s)")))
    benef = (item.get("tipoBeneficioNome") or "") if item else ""
    pontos.append(("Reserva ME/EPP", benef or "não informado"))
    n = numero(txt)
    if n and fim_d:
        limite = dias_uteis_antes(fim_d, n)
        passou = dias_uteis_entre(hoje, limite) < 0
        pontos.append((f"Cadastro até o {n}º dia útil anterior",
                       f"{limite:%d/%m/%Y}" + (" · JÁ PASSOU: cadastro novo não entra nesta compra" if passou
                                               else " · conferir o expediente do órgão")))
    return pontos


def exigencias(achados):
    """Dos trechos do edital, o que costuma barrar quem está começando."""
    return [(t, achados[t][0][:200] + ("…" if len(achados[t][0]) > 200 else "")) for t in TRAVAS if t in achados]


def main(alvo, n_item=None, custo=None, frete=0.0, imposto=IMPOSTO, margem=MARGEM, horas=None, valor_hora=None):
    cnpj, ano, seq = edital.ref(alvo)
    c = edital.compra(cnpj, ano, seq)
    lista = edital.itens(cnpj, ano, seq)
    item = next((i for i in lista if i.get("numeroItem") == n_item), None) if n_item else (lista[0] if lista else None)
    if n_item and not item:
        sys.exit(f"Item {n_item} não existe: a compra tem {len(lista)} item(ns).")
    txt = edital.texto(cnpj, ano, seq, edital.arquivos(cnpj, ano, seq))
    achados = edital.clausulas(txt)

    print(f"\n{c.get('objetoCompra') or alvo}")
    print(f"{c.get('modalidadeNome', '')} {c.get('numeroCompra', '')}/{c.get('anoCompra', '')} · "
          f"{(c.get('unidadeOrgao') or {}).get('municipioNome', '')}/{(c.get('unidadeOrgao') or {}).get('ufSigla', '')}")
    print("\n== Posso participar ==")
    for rotulo, valor in habilitacao(c, item, txt):
        print(f"  {rotulo}: {valor}")
    for rotulo, trecho in exigencias(achados):
        print(f"  {rotulo}: o edital fala disso — {trecho}")
    print("  Documentos de praxe:")
    for d in DOCUMENTOS:
        print(f"    [ ] {d}")

    if custo is None:
        print("\n(sem --custo: a parte de preço não roda)")
        return None
    qtd = float(item.get("quantidade") or 0)
    p = preco(custo, qtd, frete, imposto, margem)
    est = 0 if item.get("orcamentoSigiloso") else float(item.get("valorUnitarioEstimado") or 0)
    print(f"\n== Vale a pena · item {item.get('numeroItem')} ({qtd:g} {item.get('unidadeMedida') or ''}) ==")
    print(f"  Custo por peça com frete rateado: {edital.dinheiro(p['custo_unitario'])}")
    print(f"  Piso (nem lucro nem prejuízo):    {edital.dinheiro(p['piso'])}")
    print(f"  Preço com margem de {margem:g}%:        {edital.dinheiro(p['preco'])}")
    print(f"  Receita {edital.dinheiro(p['receita'])} · impostos {edital.dinheiro(p['imposto_total'])} · "
          f"lucro {edital.dinheiro(p['lucro'])}")
    if est > 0:
        folga = (est - p["preco"]) / est * 100
        print(f"  Estimado do órgão: {edital.dinheiro(est)} · seu preço fica {abs(folga):.0f}% "
              f"{'abaixo' if folga >= 0 else 'ACIMA (dificilmente ganha)'}")
    else:
        print("  Estimado: sigiloso ou não publicado — o piso é a sua única âncora na hora do lance")
    if horas:
        print(f"  {horas:g} h de trabalho: {edital.dinheiro(p['lucro'] / horas)}/h"
              + (f" (a hora do estúdio é {edital.dinheiro(valor_hora)})" if valor_hora else ""))
        if valor_hora and p["lucro"] / horas < valor_hora:
            print("  ATENÇÃO: paga menos que a hora do estúdio. Reveja preço, lote ou deixe passar.")
    return p


def perfil(nome):
    """Dados estáveis do cliente: imposto, margem, frete médio e valor-hora. O custo da peça muda a cada edital."""
    arq = robo.PASTA / "clientes.csv"
    if not arq.exists():
        sys.exit(f"Crie {arq.name} com: nome;whatsapp;setor;cidade;raio (e, opcional, imposto;margem;frete;valor_hora)")
    for l in csv.DictReader(open(arq, encoding="utf-8-sig"), delimiter=";"):
        if robo.norm(l.get("nome") or "") == robo.norm(nome):
            return {k: numero_br(l[k]) for k in ("imposto", "margem", "frete", "valor_hora") if (l.get(k) or "").strip()}
    sys.exit(f"Cliente {nome!r} não está em clientes.csv")


def opcao(args, nome, conv=numero_br, padrao=None):
    if nome not in args:
        return padrao
    i = args.index(nome)
    if i + 1 >= len(args):
        sys.exit(f"{nome} precisa de um valor")
    return conv(args[i + 1])


def teste():
    assert pascoa(2026) == date(2026, 4, 5) and pascoa(2027) == date(2027, 3, 28)
    assert date(2026, 11, 20) in feriados(2026) and date(2026, 2, 17) in feriados(2026)  # consciência negra, carnaval
    assert not util(date(2026, 11, 20)) and not util(date(2026, 11, 21)) and util(date(2026, 11, 19))
    # o caso de novembro: 3 dias úteis antes de 23/11 cai em 17/11, porque 20/11 é feriado e 21-22 é fim de semana
    assert dias_uteis_antes(date(2026, 11, 23), 3) == date(2026, 11, 17)
    assert dias_uteis_entre(date(2026, 11, 16), date(2026, 11, 19)) == 3
    assert dias_uteis_entre(date(2026, 11, 19), date(2026, 11, 16)) == -3
    # como está no edital de verdade, com a quebra de linha que o PDF deixa no meio da frase
    assert numero("3.1.1. Os interessados deverão atender às condições exigidas no cadastramento no Sicaf até o\n"
                  "3º (terceiro) dia útil anterior à data prevista para recebimento das propostas.") == 3
    assert numero("o cadastro deve estar concluído até o terceiro dia útil anterior à abertura") == 3
    # prazo de impugnação fala igual e não é prazo de cadastro: sem o contexto, não conta
    assert numero("13.4. A impugnação será respondida no prazo de até 3 (três) dias úteis, limitado ao "
                  "último dia útil anterior à data da abertura do certame.") is None
    assert numero("não fala de cadastro") is None and numero("") is None
    p = preco(10.0, 100, frete=200.0, imposto=6.0, margem=20.0)
    assert round(p["custo_unitario"], 2) == 12.0
    assert round(p["piso"], 2) == 12.77 and round(p["preco"], 2) == 16.22
    assert round(p["receita"] - p["imposto_total"] - p["custo_total"] - p["lucro"], 6) == 0
    assert round(preco(10.0, 100)["preco"], 2) == 13.51  # sem frete, padrões
    try:
        preco(10.0, 100, margem=95.0)
    except ValueError:
        pass
    else:
        raise AssertionError("imposto + margem >= 100% tem de estourar")
    assert numero_br("18,50") == 18.5 and numero_br("1.250,00") == 1250.0 and numero_br("7") == 7
    # o cadastro do cliente só preenche o que a linha de comando não mandou
    pf = {"imposto": 4.0, "margem": 30.0}
    assert opcao(["--margem", "15"], "--margem", padrao=pf.get("margem", MARGEM)) == 15.0
    assert opcao([], "--margem", padrao=pf.get("margem", MARGEM)) == 30.0
    assert opcao([], "--imposto", padrao={}.get("imposto", IMPOSTO)) == IMPOSTO
    c = {"dataEncerramentoProposta": "2026-11-23T09:00:00"}
    h = dict(habilitacao(c, {"tipoBeneficioNome": "Participação exclusiva para ME/EPP"},
                         "cadastramento no Sicaf até o 3º dia útil anterior", hoje=date(2026, 11, 19)))
    assert "faltam 4" in h["Prazo de proposta"] and "JÁ PASSOU" in h["Cadastro até o 3º dia útil anterior"]
    print("ok")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--teste"]:
        teste()
    elif not args or args[0].startswith("-"):
        sys.exit(__doc__.split("Uso:")[1].strip())
    else:
        pf = perfil(opcao(args, "--cliente", str)) if "--cliente" in args else {}
        main(args[0], n_item=opcao(args, "--item", int), custo=opcao(args, "--custo"),
             frete=opcao(args, "--frete", padrao=pf.get("frete", 0.0)),
             imposto=opcao(args, "--imposto", padrao=pf.get("imposto", IMPOSTO)),
             margem=opcao(args, "--margem", padrao=pf.get("margem", MARGEM)),
             horas=opcao(args, "--horas"), valor_hora=opcao(args, "--valor-hora", padrao=pf.get("valor_hora")))
