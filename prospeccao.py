"""Prospecção — semana 2.

Acha empresas que JÁ ganham licitação nos setores (contratos publicados no PNCP nos
últimos 60 dias), confere porte e contato no cadastro público de CNPJ (BrasilAPI) e
monta uma mensagem com os números de licitações abertas perto de cada uma.

Uso:
    python prospeccao.py            # lê 20 páginas de 500 contratos (~10 mil)
    python prospeccao.py 40         # mais páginas = mais candidatos
    python prospeccao.py --refazer  # remonta a lista atual (ajuste de mensagem) sem rebaixar contratos
    python prospeccao.py --teste

Saída: prospects.csv (abre no Excel). Não envia nada: o envio é manual, um a um.
"""
import csv
import json
import re
import sys
import time
import urllib.request
from urllib.parse import quote
from collections import Counter, defaultdict
from datetime import date, timedelta
from math import asin, cos, radians, sin, sqrt

import robo

CONTRATOS = "https://pncp.gov.br/api/consulta/v1/contratos"
QUANTOS = {"saude": 10, "limpeza": 10, "madeira": 10, "audio": 10}  # setores do teste; os demais entram aqui se quiser
RAIO = 150  # km
PORTES = ("MICRO EMPRESA", "EMPRESA DE PEQUENO PORTE")
MENSAGEM = (
    "Olá! Sou o Felipe, da Vale Lance. Hoje tem {n} licitações de {setor_txt} abertas a até {raio} km de {cidade} "
    "({n_me} só para ME/EPP), somando {valor}. Estou testando um alerta diário no WhatsApp com essas oportunidades "
    "e o edital resumido. Posso mandar grátis por 4 semanas pra {empresa}? Se não quiser, é só responder \"sair\"."
)
SETOR_TXT = {"saude": "produtos de saúde", "limpeza": "produtos de limpeza", "alimentacao": "alimentos",
             "eletronica": "instalação de equipamentos eletrônicos", "consultoria": "consultoria e assessoria",
             "madeira": "peças de madeira e MDF", "audio": "áudio, vídeo e automação",
             "uniformes": "uniformes e confecção", "grafica": "serviços gráficos e comunicação visual",
             "papelaria": "papelaria e material escolar", "epi": "EPI e segurança do trabalho"}


def setores_do_contrato(objeto):
    """Título ou vocabulário de item: contrato costuma descrever o próprio item ("DIPIRONA 500 MG...")."""
    return [s for s in QUANTOS
            if re.search(robo.SETORES[s], objeto or "", re.I) or re.search(robo.SETORES_ITENS[s], objeto or "", re.I)]


def candidatos(paginas):
    fim = date.today()
    ini = fim - timedelta(days=60)
    por = defaultdict(lambda: {"nome": "", "contratos": 0, "valor": 0.0, "setores": Counter()})
    for p in range(1, paginas + 1):
        d = robo.get(f"{CONTRATOS}?dataInicial={ini:%Y%m%d}&dataFinal={fim:%Y%m%d}&pagina={p}&tamanhoPagina=500")
        for c in d["data"]:
            cnpj = c.get("niFornecedor") or ""
            setores = setores_do_contrato(c.get("objetoContrato"))
            if len(cnpj) != 14 or not setores:  # 14 dígitos = CNPJ (CPF fica de fora)
                continue
            f = por[cnpj]
            f["nome"] = c.get("nomeRazaoSocialFornecedor") or f["nome"]
            f["contratos"] += 1
            f["valor"] += c.get("valorGlobal") or 0
            f["setores"].update(setores)
        print(f"\r  contratos: página {p}/{min(paginas, d.get('totalPaginas', p))}", end="", file=sys.stderr, flush=True)
        if d["paginasRestantes"] == 0:
            break
        time.sleep(1)
    print(file=sys.stderr)
    return por


def cadastro(cnpj):
    # sem User-Agent próprio a BrasilAPI devolve 403 pro urllib
    req = urllib.request.Request(f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}", headers={"User-Agent": "ValeLance/0.1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def km(a, b):
    """Distância em linha reta (haversine) entre (lat, lon)."""
    h = sin(radians(b[0] - a[0]) / 2) ** 2 + cos(radians(a[0])) * cos(radians(b[0])) * sin(radians(b[1] - a[1]) / 2) ** 2
    return 12742 * asin(sqrt(h))


def oportunidades(setor, base, licitacoes, coords, raio=RAIO):
    """Licitações abertas do setor a até `raio` km da cidade base (cada uma ganha o campo "km")."""
    perto = []
    for l in licitacoes:
        c = coords.get((l["uf"], robo.norm(l["municipio"])))
        if setor in l["setor"].split(",") and c and (d := km(base, c)) <= raio:
            perto.append({**l, "km": d})
    valor = sum(float(l["valor_estimado"].replace(",", ".") or 0) for l in perto)
    return perto, valor


def brl(v):
    return f"R$ {v / 1e6:.1f} milhões".replace(".", ",") if v >= 1e6 else f"R$ {v:,.0f}".replace(",", ".")


def contexto():
    ultimo = sorted(robo.PASTA.glob("licitacoes_*.csv"))[-1]
    licitacoes = list(csv.DictReader(open(ultimo, encoding="utf-8-sig"), delimiter=";"))
    mun = list(csv.DictReader(open(robo.PASTA / "municipios.csv", encoding="utf-8")))
    coords = {(r["uf"], robo.norm(r["nome"])): (float(r["lat"]), float(r["lon"])) for r in mun}
    nomes = {(r["uf"], robo.norm(r["nome"])): r["nome"] for r in mun}  # nome com acento (a Receita manda sem)
    return ultimo, licitacoes, coords, nomes


def nome_bonito(s):
    """'CSK IMPORTADORA E DISTRIBUIDORA LTDA' -> 'CSK Importadora e Distribuidora' (sigla sem vogal fica maiúscula)."""
    s = re.sub(r"[\s-]*\b(LTDA|EIRELI|ME|EPP|S/?A)\b\.?$", "", s.strip(), flags=re.I)
    return " ".join(w.lower() if w.lower() in ("de", "da", "do", "das", "dos", "e")
                    else w.upper() if len(w) <= 3 and not re.search("[aeiou]", w, re.I) else w.capitalize()
                    for w in s.split())


def montar(cnpj, setor, contratos, valor_contratos, ctx):
    """Confere o cadastro e monta a linha do prospect; None se a empresa não serve."""
    _, licitacoes, coords, nomes = ctx
    r = cadastro(cnpj)
    time.sleep(1)
    if (r.get("porte") not in PORTES or r.get("opcao_pelo_mei") or r.get("descricao_situacao_cadastral") != "ATIVA"
            or not (r.get("ddd_telefone_1") or r.get("email"))):  # MEI fica de fora: o cadastro dele é dado de pessoa física
        return None
    setor = next(iter(setores_do_contrato(r.get("cnae_fiscal_descricao"))), setor)  # a atividade da empresa manda
    chave = (r["uf"], robo.norm(r["municipio"]))
    perto, valor = oportunidades(setor, coords[chave], licitacoes, coords) if chave in coords else ([], 0)
    if not perto:
        return None
    n_me = sum(l.get("me_epp") in ("exclusiva", "parcial") for l in perto)
    empresa, cidade, tel = nome_bonito(r.get("nome_fantasia") or r["razao_social"]), nomes[chave], r.get("ddd_telefone_1") or ""
    msg = MENSAGEM.format(empresa=empresa, setor_txt=SETOR_TXT[setor], n=len(perto), raio=RAIO, cidade=cidade,
                          n_me=n_me, valor=brl(valor))
    return {
        "setor": setor, "cnpj": cnpj, "empresa": empresa, "razao_social": r["razao_social"],
        "cnae": r.get("cnae_fiscal_descricao") or "", "cidade": cidade, "uf": r["uf"], "porte": r["porte"],
        "contratos_60d": contratos, "valor_contratos_60d": valor_contratos,
        "telefone": tel, "celular": "sim" if len(tel) == 11 and tel[2] == "9" else "não (fixo)",
        "email": (r.get("email") or "").lower(), "licitacoes_perto": len(perto), "me_epp_perto": n_me,
        "whatsapp": f"https://wa.me/55{tel}?text={quote(msg)}" if tel else "",  # abre o WhatsApp com a mensagem pronta
        "mensagem": msg,
    }


def gravar(saida):
    arq = robo.PASTA / "prospects.csv"
    with open(arq, "w", newline="", encoding="utf-8-sig") as o:
        w = csv.DictWriter(o, fieldnames=list(saida[0]) if saida else ["setor"], delimiter=";")
        w.writeheader()
        w.writerows(saida)
    return arq


def main(paginas):
    ctx = contexto()
    print(f"Licitações abertas de {ctx[0].name}; buscando quem já vence contratos...", file=sys.stderr)
    por = candidatos(paginas)
    # quem mais fechou contrato nos 60 dias primeiro: está ativo em licitação e sente a dor
    fila = sorted(((c, f) for c, f in por.items() if f["contratos"] >= 2), key=lambda x: -x[1]["contratos"])
    print(f"{len(fila)} candidatos com 2+ contratos; conferindo porte e contato...", file=sys.stderr)
    falta, saida = dict(QUANTOS), []
    for cnpj, f in fila:
        setor = next((s for s, _ in f["setores"].most_common() if s in falta), None)
        if not setor:
            continue
        try:
            linha = montar(cnpj, setor, f["contratos"], f'{f["valor"]:.2f}'.replace(".", ","), ctx)
        except Exception as e:
            print(f"\n  cadastro falhou ({e}): {cnpj}", file=sys.stderr)
            continue
        if not linha or linha["setor"] not in falta:
            continue
        saida.append(linha)
        falta[linha["setor"]] -= 1
        if not falta[linha["setor"]]:
            del falta[linha["setor"]]
        print(f"\r  prospects: {len(saida)}/{sum(QUANTOS.values())}", end="", file=sys.stderr, flush=True)
        if not falta:
            break
    arq = gravar(saida)
    print(f"\n{len(saida)} prospects -> {arq}" + (f" (faltaram: {falta}; rode com mais páginas)" if falta else ""),
          file=sys.stderr)


def refazer():
    """Remonta o prospects.csv atual (cadastro e números do dia) sem baixar os contratos de novo."""
    ctx = contexto()
    antigos = list(csv.DictReader(open(robo.PASTA / "prospects.csv", encoding="utf-8-sig"), delimiter=";"))
    saida = [l for a in antigos if (l := montar(a["cnpj"], a["setor"], a["contratos_60d"], a["valor_contratos_60d"], ctx))]
    print(f"{len(saida)} de {len(antigos)} prospects remontados -> {gravar(saida)}", file=sys.stderr)


def teste():
    assert setores_do_contrato("SULFADIAZINA DE PRATA 10 MG/G CREME") == ["saude"]
    assert setores_do_contrato("Aquisição de material de limpeza e higiene") == ["limpeza"]
    assert setores_do_contrato("Locação de veículos") == []
    assert setores_do_contrato("Sistema home theater com áudio multiroom") == ["audio"]
    assert setores_do_contrato("Automação residencial de iluminação e cortinas") == ["audio"]
    assert setores_do_contrato("Automação industrial com CLP") == []
    assert brl(1_234_567) == "R$ 1,2 milhões" and brl(45_300) == "R$ 45.300"
    assert nome_bonito("CSK IMPORTADORA E DISTRIBUIDORA DE MATERIAIS LTDA") == "CSK Importadora e Distribuidora de Materiais"
    assert nome_bonito("BIO LOGICA DISTRIBUIDORA") == "Bio Logica Distribuidora" and nome_bonito("JLM") == "JLM"
    assert setores_do_contrato("Comércio atacadista de medicamentos e drogas de uso humano") == ["saude"]
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--teste"]:
        teste()
    elif sys.argv[1:] == ["--refazer"]:
        refazer()
    else:
        main(int(sys.argv[1]) if sys.argv[1:] else 20)
