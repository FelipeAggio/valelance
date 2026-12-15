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
"""
import csv
import sys
from datetime import datetime, timedelta
from urllib.parse import quote

import prospeccao
import robo

CLIENTES = robo.PASTA / "clientes.csv"
MAX = 8  # no máximo 8 licitações por mensagem; o resto vira "e mais N"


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


def novas(cliente, licitacoes, coords, agora):
    """O que apareceu na última rodada (novo) e ainda está aberto, da disputa mais próxima pra mais longe."""
    ini = f"{agora:%Y-%m-%d %H:%M}"
    perto = oportunidades(cliente, licitacoes, coords)
    return sorted((l for l in perto if l.get("novo") == "NOVO" and l["encerramento"] >= ini),
                  key=lambda l: l["encerramento"])


def disputas(cliente, licitacoes, coords, agora, horas):
    """Disputas que abrem entre agora e agora+horas, da mais próxima no tempo."""
    ini, fim = f"{agora:%Y-%m-%d %H:%M}", f"{agora + timedelta(hours=horas):%Y-%m-%d %H:%M}"
    perto = oportunidades(cliente, licitacoes, coords)
    return sorted((l for l in perto if ini <= l["encerramento"] <= fim), key=lambda l: l["encerramento"])


def item(i, l):
    """Uma licitação formatada pra lista da mensagem."""
    obj = l["objeto"] if len(l["objeto"]) <= 90 else l["objeto"][:87].rsplit(" ", 1)[0] + "…"
    selo = " · só ME/EPP" if l.get("me_epp") in ("exclusiva", "parcial") else ""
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
    clientes = list(csv.DictReader(open(CLIENTES, encoding="utf-8-sig"), delimiter=";"))
    agora = datetime.now()
    saida = []
    for c in clientes:
        try:
            lista = disputas(c, licitacoes, coords, agora, horas) if horas else novas(c, licitacoes, coords, agora)
        except KeyError:
            print(f"Cidade não encontrada para {c['nome']}: use 'Cidade - UF' (ex.: Curitiba - PR)", file=sys.stderr)
            continue
        if not lista:
            continue
        msg = msg_disputa(c, lista) if horas else msg_alerta(c, lista)
        saida.append({"cliente": c["nome"], "qtd": len(lista),
                      "whatsapp": f"https://wa.me/{c['whatsapp']}?text={quote(msg)}", "mensagem": msg})
        print(f"\n===== {c['nome']} ({len(lista)}) =====\n{msg}")
    with open(robo.PASTA / "lembretes.csv", "w", newline="", encoding="utf-8-sig") as o:
        w = csv.DictWriter(o, fieldnames=["cliente", "qtd", "whatsapp", "mensagem"], delimiter=";")
        w.writeheader()
        w.writerows(saida)
    assunto = f"disputas nas próximas {horas:g} h" if horas else "licitações novas"
    print(f"\n{len(saida)} de {len(clientes)} clientes com {assunto} (dados de {ultimo.name}) -> lembretes.csv",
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

    # alerta: só os NOVO ainda abertos (o de 20/10 não é novo; o longe e o outro setor ficam de fora)
    a = novas(cliente, licitacoes, coords, agora)
    assert [l["municipio"] for l in a] == ["Pinhais"], a
    assert "1 licitação(ões) nova(s)" in msg_alerta(cliente, a)
    # licitação já encerrada não entra no alerta
    assert novas(cliente, [lic("Pinhais", "PR", "2026-10-10 09:00")], coords, agora) == []
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--teste"]:
        teste()
    else:
        main(float(sys.argv[1]) if sys.argv[1:] else 0)
