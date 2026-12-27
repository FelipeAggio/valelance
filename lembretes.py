"""Mensagens diárias do cliente — operação do piloto.

Pra cada cliente (clientes.csv), monta a mensagem de WhatsApp do dia. Não envia nada:
você abre o link wa.me (já vem com o texto) e manda.

Dois modos:
    python lembretes.py          # ALERTA DO DIA: o que saiu de novo no ramo + disputas de hoje/amanhã
    python lembretes.py 3        # só disputas nas próximas 3 h (o "tá começando")
    python lembretes.py --teste

Clientes em clientes.csv (você mantém, separador ";"), uma linha por cliente:
    nome;whatsapp;setor;cidade;raio
    Lopes Limpeza;5549999999999;limpeza;Pinhalzinho - SC;150

Saída: lembretes.csv (cliente, mensagem, link wa.me) e as mensagens na tela.

A base vem do site publicado pelo robô na nuvem; sem internet, cai no último CSV local.
O alerta só manda o que ainda não foi mandado pra aquele cliente (enviados.csv) — as linhas
são marcadas ao gerar a mensagem, então, se você não mandar, apague a linha correspondente.
"""
import csv
import json
import re
import sys
import urllib.request
from datetime import date, datetime, timedelta
from urllib.parse import quote

import prospeccao
import robo
import viabilidade

CLIENTES = robo.PASTA / "clientes.csv"
ENVIADOS = robo.PASTA / "enviados.csv"  # cliente;link — a base da nuvem não traz a marca "novo"
SITE = "https://felipeaggio.github.io/valelance/dados.js"
CAMPOS = ["setor", "uf", "municipio", "orgao", "objeto", "valor_estimado", "encerramento",
          "link", "me_epp", "lat", "lon", "portal", "link_portal"]  # ordem do dados.js
MAX = 8  # no máximo 8 licitações por mensagem; o resto vira "e mais N"


def base_publicada(url=SITE):
    """Base que o robô publicou na nuvem — evita refazer na máquina a coleta de quase uma hora."""
    txt = urllib.request.urlopen(url, timeout=60).read().decode("utf-8")
    gerado = re.search(r'GERADO_EM = "([^"]+)"', txt).group(1)
    linhas = json.loads(re.search(r"^const DADOS = (.+);$", txt, re.M).group(1))
    return f"dados.js publicado em {gerado}", [dict(zip(CAMPOS, l)) for l in linhas]


def enviados():
    if not ENVIADOS.exists():
        return set()
    return {(l["cliente"], l["link"]) for l in csv.DictReader(open(ENVIADOS, encoding="utf-8-sig"), delimiter=";")}


def marcar(novos):
    """Guarda o que entrou nas mensagens pra não repetir amanhã."""
    estreia = not ENVIADOS.exists()
    with open(ENVIADOS, "a", newline="", encoding="utf-8-sig") as o:
        w = csv.DictWriter(o, fieldnames=["cliente", "link"], delimiter=";")
        if estreia:
            w.writeheader()
        w.writerows({"cliente": c, "link": link} for c, link in novos)


def quando(enc):
    """'2026-10-13 09:30' -> '13/10 às 9h30'."""
    d = datetime.strptime(enc, "%Y-%m-%d %H:%M")
    return f"{d:%d/%m} às {d.hour}h{d:%M}".replace("h00", "h")


def oportunidades(cliente, licitacoes, coords):
    """Licitações do setor/raio do cliente, com o campo km preenchido."""
    cidade, uf = cliente["cidade"].rsplit(" - ", 1)
    base = coords[(uf.strip(), robo.norm(cidade))]
    perto, _ = prospeccao.oportunidades(cliente["setor"], base, licitacoes, coords, raio=float(cliente["raio"]))
    return perto


def novas(cliente, licitacoes, coords, agora, ja=()):
    """O que ainda está aberto e ainda não foi mandado pra esse cliente, da disputa mais próxima pra mais longe."""
    ini = f"{agora:%Y-%m-%d %H:%M}"
    perto = oportunidades(cliente, licitacoes, coords)
    return sorted((l for l in perto if l["encerramento"] >= ini and (cliente["nome"], l["link"]) not in ja),
                  key=lambda l: l["encerramento"])


def disputas(cliente, licitacoes, coords, agora, horas):
    """Disputas que abrem entre agora e agora+horas, da mais próxima no tempo."""
    ini, fim = f"{agora:%Y-%m-%d %H:%M}", f"{agora + timedelta(hours=horas):%Y-%m-%d %H:%M}"
    perto = oportunidades(cliente, licitacoes, coords)
    return sorted((l for l in perto if ini <= l["encerramento"] <= fim), key=lambda l: l["encerramento"])


def curto(encerramento, hoje=None):
    """Cadastro em portal costuma levar dias úteis: menos de 3 é aviso, não detalhe."""
    hoje = hoje or datetime.now().date()
    fim = datetime.strptime(encerramento, "%Y-%m-%d %H:%M").date()
    return 0 <= viabilidade.dias_uteis_entre(hoje, fim) <= 3


def item(i, l):
    """Uma licitação formatada pra lista da mensagem."""
    obj = l["objeto"] if len(l["objeto"]) <= 90 else l["objeto"][:87].rsplit(" ", 1)[0] + "…"
    selo = " · só ME/EPP" if l.get("me_epp") in ("exclusiva", "parcial") else ""
    selo += " · PRAZO CURTO: só participa quem já tem cadastro no portal" if curto(l["encerramento"]) else ""
    return (f"\n{i}) {quando(l['encerramento'])} · {l.get('portal') or 'portal no edital'}{selo}\n"
            f"{obj} ({l['municipio']}/{l['uf']}, {round(l['km'])} km)\n"
            f"Edital: {l.get('link_portal') or l['link']}")


def corpo(lista):
    linhas = [item(i, l) for i, l in enumerate(lista[:MAX], 1)]
    if len(lista) > MAX:
        linhas.append(f"\n…e mais {len(lista) - MAX}. Quer a lista completa?")
    return "".join(linhas)


def msg_alerta(cliente, lista):
    return (f"Bom dia, {cliente['nome']}! {len(lista)} licitação(ões) nova(s) no seu ramo hoje:"
            + corpo(lista) + "\n\nQuer o resumo do edital de alguma? Responde com o número.")


def msg_disputa(cliente, lista):
    return (f"Olá, {cliente['nome']}! Disputas chegando perto de você:" + corpo(lista)
            + "\n\nEntre na sala uns minutos antes, com o certificado digital em dia. Boa disputa!")


def main(horas):
    if not CLIENTES.exists():
        sys.exit(f"Crie {CLIENTES.name} com: nome;whatsapp;setor;cidade;raio")
    ultimo, licitacoes, coords, _ = prospeccao.contexto()
    fonte = ultimo.name
    try:
        fonte, licitacoes = base_publicada()
    except Exception as e:  # sem internet ou site fora: segue com o último CSV local
        print(f"Base publicada indisponível ({e}); usando {fonte}", file=sys.stderr)
    clientes = list(csv.DictReader(open(CLIENTES, encoding="utf-8-sig"), delimiter=";"))
    agora = datetime.now()
    ja = enviados()
    saida, marcados = [], []
    for c in clientes:
        try:
            lista = disputas(c, licitacoes, coords, agora, horas) if horas else novas(c, licitacoes, coords, agora, ja)
        except KeyError:
            print(f"Cidade não encontrada para {c['nome']}: use 'Cidade - UF' (ex.: Curitiba - PR)", file=sys.stderr)
            continue
        if not lista:
            continue
        msg = msg_disputa(c, lista) if horas else msg_alerta(c, lista)
        if not horas:
            marcados += [(c["nome"], l["link"]) for l in lista]
        saida.append({"cliente": c["nome"], "qtd": len(lista),
                      "whatsapp": f"https://wa.me/{c['whatsapp']}?text={quote(msg)}", "mensagem": msg})
        print(f"\n===== {c['nome']} ({len(lista)}) =====\n{msg}")
    with open(robo.PASTA / "lembretes.csv", "w", newline="", encoding="utf-8-sig") as o:
        w = csv.DictWriter(o, fieldnames=["cliente", "qtd", "whatsapp", "mensagem"], delimiter=";")
        w.writeheader()
        w.writerows(saida)
    if marcados:
        marcar(marcados)
    assunto = f"disputas nas próximas {horas:g} h" if horas else "licitações novas"
    print(f"\n{len(saida)} de {len(clientes)} clientes com {assunto} (dados de {fonte}) -> lembretes.csv",
          file=sys.stderr)


def teste():
    assert quando("2026-10-13 09:00") == "13/10 às 9h" and quando("2026-10-13 14:30") == "13/10 às 14h30"
    coords = {("PR", "curitiba"): (-25.43, -49.27), ("PR", "pinhais"): (-25.44, -49.19), ("SP", "campinas"): (-22.91, -47.06)}

    def lic(mun, uf, enc, setor="limpeza", novo="NOVO"):
        return {"setor": setor, "uf": uf, "municipio": mun, "encerramento": enc, "objeto": "Material de limpeza",
                "valor_estimado": "100,00", "link": "L", "portal": "BLL", "link_portal": "S", "me_epp": "exclusiva",
                "novo": novo}

    licitacoes = [lic("Pinhais", "PR", "2026-10-13 09:00"), lic("Pinhais", "PR", "2026-10-20 09:00", novo=""),
                  lic("Campinas", "SP", "2026-10-13 10:00"), lic("Curitiba", "PR", "2026-10-13 11:00", "saude")]
    cliente = {"nome": "Teste", "setor": "limpeza", "cidade": "Curitiba - PR", "raio": "150"}
    agora = datetime(2026, 10, 12, 8, 0)

    # disputa: janela de tempo (fora do prazo, longe e outro setor ficam de fora)
    r = disputas(cliente, licitacoes, coords, agora, 30)
    assert [l["municipio"] for l in r] == ["Pinhais"], r
    assert "13/10 às 9h · BLL · só ME/EPP" in msg_disputa(cliente, r) and "Edital: S" in msg_disputa(cliente, r)
    # prazo curto: 20/11/2026 é feriado e 21-22 fim de semana, então 23/11 está a 3 dias úteis de 18/11
    assert curto("2026-11-23 09:00", hoje=date(2026, 11, 18)) and not curto("2026-11-23 09:00", hoje=date(2026, 11, 10))

    # alerta: só o que está aberto, perto e no setor (o longe e o outro setor ficam de fora)
    a = novas(cliente, licitacoes, coords, agora)
    assert [l["municipio"] for l in a] == ["Pinhais", "Pinhais"], a
    assert "2 licitação(ões) nova(s)" in msg_alerta(cliente, a)
    # licitação já encerrada não entra no alerta
    assert novas(cliente, [lic("Pinhais", "PR", "2026-10-10 09:00")], coords, agora) == []
    # o que já foi mandado pra esse cliente não volta
    assert novas(cliente, licitacoes, coords, agora, {("Teste", "L")}) == []
    # a base publicada vira linha com as mesmas chaves que a mensagem usa
    linha = dict(zip(CAMPOS, ["madeira", "PR", "Curitiba", "ORG", "Caixas de MDF", "1000,00",
                              "2026-12-30 09:00", "https://pncp.gov.br/app/editais/1/2026/1", "exclusiva",
                              -25.43, -49.27, "BLL", "S"]))
    assert item(1, {**linha, "km": 10}).startswith("\n1) 30/12 às 9h · BLL · só ME/EPP")
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--teste"]:
        teste()
    else:
        main(float(sys.argv[1]) if sys.argv[1:] else 0)
