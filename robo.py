"""Robô de licitações — semana 1.

Puxa do PNCP as contratações com proposta aberta, filtra por setor e gera um CSV
(abre direto no Excel) + vale-lance.html (painel num arquivo só: dá pra abrir em
qualquer lugar e mandar pra alguém). Marca como "novo" o que não apareceu na
rodada anterior.

Uso:
    python robo.py                  # todos os setores
    python robo.py saude limpeza    # só esses
    python robo.py --teste          # confere o filtro de setores
"""
import base64
import csv
import hashlib
import http.client
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path

API = "https://pncp.gov.br/api/consulta/v1/contratacoes/proposta"
DIAS = 30  # propostas que encerram até daqui a N dias
MODALIDADES = {6: "Pregão eletrônico", 8: "Dispensa", 4: "Concorrência eletrônica"}
# Mesmo recorte nos títulos e itens; automação e receiver precisam de contexto de ambiente/AV.
AUDIO_AMBIENTES = (
    r"\bhome[ -]?(theat(er|re)|cinema)\b|\bmulti[ -]?room\b|\bdom[oó]tica\b"
    r"|(som|[aá]udio|sonoriza[cç][aã]o) multi[ -]?(ambiente|zona)s?\b"
    r"|\breceiver\s+(de\s+)?([aá]udio|v[ií]deo|av\b|a/v|hdmi|home[ -]?theat)"
    r"|(equipamentos?|sistemas?) audiovisua(l|is)\b|integra[cç][aã]o de [aá]udio e v[ií]deo"
    r"|(distribui[cç][aã]o|matriz|processador) de ([aá]udio|v[ií]deo)"
    r"|automa[cç][aã]o (residencial|de ambientes|d[aeo] (sistemas? de )?"
    r"([aá]udio|v[ií]deo|som\b|ilumina[cç][aã]o|cortinas?\b|persianas?\b))"
    r"|controle integrado de ([aá]udio|v[ií]deo|som\b|ilumina[cç][aã]o|cortinas?\b|persianas?\b)"
)
SETORES = {
    "saude": r"medicament|hospitalar|odontol[oó]gic|laborat[oó]ri|cir[uú]rgic|enfermagem|material m[eé]dico",
    "limpeza": r"limpeza|higiene|saneante|descart[aá]ve",
    # "alimentação" também é elétrica: fonte de alimentação, alimentação 220V. Medido: tira 6 falsos
    # positivos (fresadora, notebook, ventilador) e não perde nenhum edital de comida
    "alimentacao": r"(?<!fonte de )(?<!rede de )(?<!tens[aã]o de )aliment(?!a[cç][aã]o[: ]*(el[eé]tric|bivolt|monof|trif|220|110|12 ?v|24 ?v|\d+ ?v\b))|merenda|hortifr|carnes?\b|latic[ií]nio|p[aã]es\b|pnae",
    # peça pequena de madeira/MDF (caixa, moldura, troféu, lembrança). "madeira" solto também casa obra e
    # móvel sob medida: aqui só abre a porta; quem decide é o vocabulário dos itens, bem mais específico
    "madeira": r"\bm\.?d\.?f\.?\b|trof[ée]us?\b|medalh|porta-?retrato|placa[s]? (de |em )?homenage"
               r"|(material|materiais|artigos?|insumos?|kits?|produtos?)[^,;.]{0,25}artesanat"
               r"|artesanato em (madeira|mdf)|moldura (de |em )(madeira|mdf)"
               r"|(caixa|pe[cç]a|artigo|kit|lembran[cç]a|brinde|suvenir|souvenir)[^,;.]{0,30}(de |em )(madeira|mdf)",
    # "instalação" sozinho pega playground, piso e obra: só vale com vocabulário de eletrônica/baixa tensão
    # cuidado: "cancela" casa com CANCELAMENTO; "telefonia" sozinho é contrato de operadora, outro mercado
    "eletronica": r"cftv|circuito fechado de (tv|televis)|videomonitor|v[ií]deo ?monitor|seguran[cç]a eletr[oô]nic"
                  r"|monitoramento eletr[oô]nic|c[aâ]meras? (de )?(seguran[cç]a|monitoramento|vigil[aâ]ncia)"
                  r"|c[aâ]meras? ip\b|(central|sistema|kit|painel) de alarme"
                  r"|alarme (monitorad|perimetral|de inc[eê]ndio|patrimonial)|controle de acesso|catraca|\bcancelas?\b"
                  r"|interfone|porteiro eletr[oô]nic|cabeamento estruturad|rede estruturad|rede l[oó]gica|ponto[s]? de rede"
                  r"|rede sem fio|wi-? ?fi|wireless|hotspot|p ?a ?b ?x\b|central telef[oô]nic"
                  r"|telefonia (voip|ip\b)|infraestrutura de telefonia"
                  r"|automa[cç][aã]o predial|spda|para-?raios|fotovoltaic|energia solar",
    # Áudio, vídeo e automação de ambientes; CFTV e fotovoltaico seguem em eletrônica.
    # "som" e "rádio" soltos casam com som automotivo e rádio-relógio: exigir o equipamento
    "audio": r"som ambiente|sonoriza[cç][aã]o|caixa[s]? ac[uú]stica|amplificador|microfone|mesa de som"
             r"|equipamento[s]? de (som|[aá]udio)|sistema de som|r[aá]dios? ?comunica|" + AUDIO_AMBIENTES,
    # termos fracos ("auditoria", "laudo", "parecer") aparecem de passagem em qualquer edital: só valem se forem o serviço
    # "assessoria" solto casa com cláusula de seguro e com nome de departamento ("Assessoria de Mandados")
    "consultoria": r"consultoria|servi[cç]os? de assessoria"
                   r"|assessoramento (t[eé]cnico|jur[ií]dico|cont[aá]bil|financeiro|administrativo|em gest|na [aá]rea)"
                   r"|assessoria (e consultoria|t[eé]cnica|cont[aá]bil|jur[ií]dica|financeira|educacional|administrativa"
                   r"|previdenci[aá]ria|tribut[aá]ria|de imprensa|de comunica|em gest)|servi[cç]os? de auditoria"
                   r"|auditoria (cont[aá]bil|externa|independente|interna|operacional|de sistemas)"
                   r"|plano diretor|elabora[cç][aã]o de projeto (b[aá]sico|executivo|de engenharia|arquitet)",
    # confecção: "camisa"/"calça" soltos casam com peça de reposição e com nome de rua; exigir o vestuário
    "uniformes": r"uniformes?\b|fardamento|camisetas?\b|jalecos?\b|avental|aventais|bon[eé]s?\b|agasalhos?\b"
                 r"|vestu[aá]rio|confec[cç][aã]o de (uniforme|camiseta|vestu|roupa)|enxoval|roupas? de cama",
    # gráfica: "impressão" sozinho casa com impressora e com outsourcing de impressão (outro mercado)
    "grafica": r"servi[cç]os? gr[aá]fic|gr[aá]fica r[aá]pida|impress[aã]o de (material|cartilha|livro|banner|adesiv|folder|cartaz)"
               r"|banners?\b|comunica[cç][aã]o visual|placas? de sinaliza|faixas? em lona|lona impressa|folders?\b"
               r"|panfletos?|cartazes|cart[aã]o de visita|carimbos?\b|crach[aá]|plotagem|envelopamento"
               r"|adesivos? (vin[ií]lic|personalizad|para vidro)",
    # papelaria e material escolar: volume alto e muita cota ME/EPP
    "papelaria": r"materi(al|ais) (de )?(expediente|escolar|de escrit[oó]rio)|papelaria|papel a ?4|papel sulfite"
                 r"|cadernos?\b|l[aá]pis\b|canetas? esferogr|kits? escolar|mochilas? escolar|cola branca",
    # EPI: calçado e luva só contam com o contexto de proteção
    "epi": r"\bepis?\b|equipamentos? de prote[cç][aã]o individual|luvas? (de )?(prote|seguran|nitr[ií]l|l[aá]tex|vaqueta)"
           r"|capacetes?\b|protetor auricul|[oó]culos de prote|m[aá]scaras? (pff|n ?95|descart[aá]ve)"
           r"|botas? (de )?seguran|cal[cç]ados? de seguran|colete refletiv|cinto parquedista|cinto paraquedista",
}
OUTROS = "_outros"
# trecho de PDF traz caractere que o console do Windows (cp1252) não imprime: trocar em vez de estourar
for _saida in (sys.stdout, sys.stderr):
    getattr(_saida, "reconfigure", lambda **k: None)(errors="replace")

PASTA = Path(__file__).parent
VISTOS = PASTA / "vistos.txt"
ITENS = PASTA / "itens.json"  # cache: link -> {"me": "exclusiva"|"parcial"|"nao", "setores": [...] ou None}
# Vocabulário das descrições dos itens (padronizadas pelo catálogo): bem mais preciso que o título da licitação
SETORES_ITENS = {
    # o catálogo descreve remédio pela substância ("Mirtazapina concentração: 15"): os campos padrão valem mais
    "saude": r"medicament|concentra[cç][aã]o:|dosagem:|forma farmac|princ[ií]pio ativo|via de administra"
             r"|comprimido|c[aá]psula|ampola|injet[aá]vel|xarope|pomada|seringa|agulha|cateter|sonda|equipo"
             r"|gaze|atadura|esparadrapo|curativo|bisturi|sutura|luva (de )?(procedimento|cir[uú]rg)|reagente|odontol"
             r"|hospitalar|cir[uú]rgic|ortop[eé]d|\d+ ?mg\b",
    "limpeza": r"detergente|desinfetante|sanit[aá]ria|hipoclorito|sab[aã]o|sabonete|[aá]lcool (em )?gel|[aá]lcool et[ií]lico"
               r"|papel higi[eê]nico|papel toalha|saco (de|para) lixo|vassoura|\brodos?\b|esponja|pano de ch[aã]o|flanela"
               r"|lustra|multiuso|inseticida|desodorizador|limpa ?(vidro|piso|alum)|servi[cç]os? de limpeza"
               r"|limpeza (e conserva|predial|hospitalar)|higieniza",
    "alimentacao": r"(?<!fonte de )(?<!rede de )(?<!tens[aã]o de )aliment(?!a[cç][aã]o[: ]*(el[eé]tric|bivolt|monof|trif|220|110|12 ?v|24 ?v|\d+ ?v\b))|arroz|feij[aã]o|a[cç][uú]car|caf[eé]\b|leite|carne|frango|peixe|\bovos?\b|farinha|macarr[aã]o"
                   r"|[oó]leo (de soja|vegetal)|biscoito|bolacha|\bp[aã]es?\b|fruta|banana|tomate|batata|cebola|hortali"
                   r"|verdura|legume|iogurte|queijo|margarina|suco|achocolatado|sal (refinado|iodado)|fub[aá]|aveia"
                   r"|refei[cç]|marmit|[aá]gua mineral|polpa",
    # o que identifica a peça é material + formato: "caixa" e "placa" sozinhos casam com qualquer coisa
    "madeira": r"\bmdf\b|\bmdp\b|\bhdf\b|compensad|madeira (maci[cç]a|pinus|cedro|reflorest|tratada)"
               r"|trof[ée]u|medalha|moldura|porta-?(retrato|objeto|j[oó]ia|treco|l[aá]pis|chave)"
               r"|caixa[s]? (de |em )(madeira|mdf)|placa[s]? (de |em )(madeira|mdf|acr[ií]lico)"
               r"|(lembran|brinde|kit)[^,;]{0,40}(madeira|mdf)|marcenaria|entalh|pirograf"
               r"|corte a laser em (madeira|mdf|acr[ií]lico)",
    # "alarme" solto casa com monitor cardíaco ("com alarme sonoro"); "câmera" casa com webcam e gravador
    "eletronica": r"c[aâ]mera (ip|de seguran|de monitora|de vigil|bullet|dome)|cftv|\bdvr\b|\bnvr\b|videomonitor"
                  r"|(central|sistema|kit|painel) de alarme|alarme (monitorad|perimetral|de inc[eê]ndio|patrimonial)"
                  r"|sensor de (presen[cç]a|movimento|abertura)"
                  r"|controle de acesso|catraca|\bcancelas?\b|interfone|cabo (utp|coaxial|[oó]ptico|de rede)"
                  r"|\brack\b|patch (panel|cord)|\bswitch\b|roteador|access ?point|no-?break|nobreak|fonte de alimenta"
                  r"|eletroduto|conduletes?|canaleta|p[aá]ra-?raios|spda|m[oó]dulo fotovoltaic|painel solar|inversor",
    # "mixer" sozinho é batedeira de cozinha; "caixa de som" e "mesa de som" são inequívocos
    "audio": r"caixa (ac[uú]stica|de som)|amplificador|microfone|mesa de som|mixer de [aá]udio|som ambiente"
             r"|sonoriza|r[aá]dio (comunicador|ht\b|digital)|cabo (de )?[aá]udio|pedestal de microfone|" + AUDIO_AMBIENTES,
    "consultoria": r"consultoria|assessoria|assessoramento|auditoria|hora t[eé]cnica|servi[cç]o t[eé]cnico especializado"
                   r"|elabora[cç][aã]o de (projeto|plano|estudo)",
    "uniformes": r"uniforme|camiseta|camisa (polo|social|manga)|jaleco|avental|bon[eé]|fardamento|agasalho"
                 r"|cal[cç]a (profissional|jeans|brim)|lençol|fronha|cobertor|toalha de banho",
    "grafica": r"banner|lona impressa|adesivo vin[ií]lic|placa de sinaliza|impress[aã]o (de|do|em)|folder|panfleto"
               r"|cartaz|crach[aá]|carimbo|cart[aã]o de visita|bloco (de )?(receitu|anota)|talon[aá]rio",
    "papelaria": r"papel a ?4|papel sulfite|caderno|l[aá]pis (preto|de cor|grafite)|caneta esferogr|borracha escolar"
                 r"|apontador|cola branca|tesoura escolar|mochila|estojo escolar|pasta (cat[aá]logo|polionda|aba el[aá]stico)",
    "epi": r"\bepi\b|luva (nitr[ií]lica|de vaqueta|de prote|de seguran|de l[aá]tex)|capacete de seguran|protetor auricular"
           r"|[oó]culos de prote|m[aá]scara (pff|n ?95)|bota (de seguran|de borracha com biqueira)|cal[cç]ado de seguran"
           r"|colete refletivo|cinto (de seguran[cç]a )?(tipo )?paraquedista",
    # não é setor nosso: serve só pra reconhecer que a licitação é de outra coisa (obra, veículo, combustível)
    OUTROS: r"cimento|areia|brita|asfalto|concreto|tijolo|bloco estrutural|vergalh[aã]o|paver|meio-?fio|telha"
            r"|madeira (serrada|bruta|roli[cç]a|de lei|para forma|de constru)|t[aá]bua|caibro|sarrafo|vigota"
            r"|tinta|argamassa|pavimenta|terraplan|\bpneus?\b|[oó]leo lubrificante|gasolina|diesel|etanol|autope[cç]a"
            r"|motor de partida|ve[ií]culo|caminh[aã]o|retroescavadeira",
}


# Portal onde acontece a sala de disputa: pelo link de origem ou por quem publicou no PNCP (mais específico primeiro)
PORTAIS = {"licitacoes-e": "Licitações-e (BB)", "licitações-e": "Licitações-e (BB)", "serpro.gov.br": "Compras.gov.br",
           "compras.gov.br": "Compras.gov.br", "portaldecompraspublicas": "Portal de Compras Públicas",
           "ecustomize": "Portal de Compras Públicas", "licitanet": "Licitanet", "bllcompras": "BLL", "bll compras": "BLL",
           "bnc.org": "BNC", "bolsa nacional de compras": "BNC", "bbmnet": "BBMNET", "licitar digital": "Licitar Digital",
           "compras.rs.gov": "Compras RS", "procergs": "Compras RS"}


# Sistemas de gestão que publicam no PNCP pelo órgão: não dizem nada sobre a sala de disputa
INTEGRADORES = r"\b(ipm|betha|elotech|equiplano|fiorilli|thema|memory|publicsoft|govbr sistemas|1doc|grp)\b"


def portal_de(c):
    txt = f'{c.get("linkSistemaOrigem") or ""} {c.get("usuarioNome") or ""}'.lower()
    nome = (c.get("usuarioNome") or "").strip()  # nome comprido = sistema do próprio órgão (ex.: secretaria estadual)
    if re.search(INTEGRADORES, txt):  # quem só integra o órgão ao PNCP não é onde a disputa acontece
        return ""
    return next((n for chave, n in PORTAIS.items() if chave in txt), nome if len(nome) <= 30 else "Portal próprio do órgão")


def setores_do(objeto):
    return [s for s, rx in SETORES.items() if re.search(rx, objeto or "", re.I)]


def get(url, tentativas=10, timeout=60):
    for tentativa in range(tentativas):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                if r.status == 204:
                    return {"data": [], "paginasRestantes": 0}
                corpo = r.read()
                if not corpo:
                    raise RuntimeError(f"Resposta vazia do PNCP: {url}")
                return json.loads(corpo)
        except urllib.error.HTTPError as e:
            # 429 = pedindo calma; 5xx = tropeço do servidor. Erro nosso (4xx) estoura na hora.
            if e.code != 429 and e.code < 500:
                raise
        except (urllib.error.URLError, TimeoutError, http.client.RemoteDisconnected, http.client.IncompleteRead, ConnectionResetError):
            pass
        time.sleep(min(60, 10 * (tentativa + 1)))  # 429 = PNCP pedindo calma (não manda Retry-After)
    raise RuntimeError(f"PNCP não respondeu: {url}")


def contratacoes(modalidade, data_final, estrito=False, uf=None):
    pagina = 1
    while True:
        d = get(f"{API}?dataFinal={data_final}&codigoModalidadeContratacao={modalidade}"
                f"&pagina={pagina}&tamanhoPagina=50" + (f"&uf={uf}" if uf else ""))  # 50 é o máximo da API
        if not isinstance(d, dict) or not isinstance(d.get("data"), list) or not isinstance(d.get("paginasRestantes"), int):
            raise RuntimeError(f"Paginação inesperada na modalidade {modalidade}, página {pagina}")
        if not d["data"] and (pagina > 1 or d["paginasRestantes"]):
            raise RuntimeError(f"Página vazia antes do fim da modalidade {modalidade}, UF {uf}")
        if estrito and not uf and pagina == 1 and not d["data"]:
            raise RuntimeError(f"Modalidade {modalidade} vazia; publicação cancelada")
        yield from d["data"]
        print(f"\r  página {pagina}/{d.get('totalPaginas', pagina)}", end="", file=sys.stderr, flush=True)
        if d["paginasRestantes"] == 0:
            print(file=sys.stderr)
            return
        pagina += 1
        time.sleep(1)  # ponytail: throttle fixo; paralelizar só se o tempo de rodada incomodar


def sem_repetir(linhas):
    """O mesmo pregão às vezes é publicado por dois órgãos (prefeitura e fundo, ou o portal): o cliente vê uma vez.
    Fica a linha com link do portal da disputa, que é a mais útil pra quem vai participar."""
    unicas = {}
    for l in linhas:
        objeto = re.sub(r"^\[[^\]]+\]\s*-\s*", "", l["objeto"])  # o portal prefixa o próprio nome no objeto
        chave = (l["uf"], l["municipio"], l.get("modalidade", ""), l["encerramento"], norm(objeto)[:120])
        if chave not in unicas or (l["link_portal"] and not unicas[chave]["link_portal"]):
            unicas[chave] = l
    return list(unicas.values())


def me_epp(itens):
    """Exclusiva = todo item reservado a ME/EPP; parcial = só alguns (ou cota reservada)."""
    reservados = sum(any(t in (i.get("tipoBeneficioNome") or "").lower() for t in ("exclusiva", "cota reservada"))
                     for i in itens)
    return "exclusiva" if itens and reservados == len(itens) else "parcial" if reservados else "nao"


def setores_por_itens(itens):
    """Setores com pelo menos 30% dos itens; None se não há itens (aí vale o título)."""
    if not itens:
        return None
    conta = {s: sum(bool(re.search(rx, i.get("descricao") or "", re.I)) for i in itens) for s, rx in SETORES_ITENS.items()}
    return [s for s, n in conta.items() if n / len(itens) >= 0.3]


def analisar(link):
    cnpj, ano, seq = link.split("/")[-3:]
    itens, pagina = [], 1
    while True:
        lote = get(f"https://pncp.gov.br/api/pncp/v1/orgaos/{cnpj}/compras/{ano}/{seq}/itens"
                   f"?pagina={pagina}&tamanhoPagina=500", tentativas=2, timeout=30)  # item que falha volta na próxima rodada
        if not isinstance(lote, list):
            raise RuntimeError(f"Itens em formato inesperado: {link}")
        itens += lote
        time.sleep(1)  # com 4 em paralelo: no máximo ~4 consultas/s
        if len(lote) < 500:
            return {"me": me_epp(itens), "setores": setores_por_itens(itens)}
        pagina += 1


def analisar_itens(linhas, alvo, estrito=False):
    """Lê os itens de cada licitação (1 consulta por licitação, só das que ainda não estão no cache):
    marca ME/EPP e reclassifica o setor pelos itens. Devolve só as linhas que continuam num setor do alvo."""
    # o veredito guardado depende do vocabulário: mexeu nele, o cache se invalida sozinho
    versao = hashlib.sha1(json.dumps(SETORES_ITENS, sort_keys=True).encode()).hexdigest()[:12]
    cache = json.loads(ITENS.read_text()) if ITENS.exists() else {}
    if cache.pop("_versao", None) != versao:
        print("  vocabulário mudou: reconferindo os itens do zero", file=sys.stderr)
        cache = {}
    faltam = [l["link"] for l in linhas if not isinstance(cache.get(l["link"]), dict)]  # str = cache antigo, refaz
    # ponytail: 4 em paralelo porque o gargalo é o PNCP montar listas grandes de itens; subir se não der 429
    seguidas = 0  # falhas em sequência: se a API de itens cair, desiste e fecha a rodada só com o título
    falhas = 0
    with ThreadPoolExecutor(4) as ex:
        futuros = {ex.submit(analisar, link): link for link in faltam}
        for n, f in enumerate(as_completed(futuros), 1):
            try:
                cache[futuros[f]] = f.result()
                seguidas = 0
            except Exception as e:  # uma licitação com erro não derruba a rodada; tenta de novo na próxima
                falhas += 1
                seguidas += 1
                print(f"\n  itens falharam ({e}): {futuros[f]}", file=sys.stderr)
                if seguidas >= 12:
                    print("\n  API de itens fora do ar: seguindo sem ela (fica pra próxima rodada)", file=sys.stderr)
                    ex.shutdown(wait=False, cancel_futures=True)
                    break
            print(f"\r  itens {n}/{len(faltam)}", end="", file=sys.stderr, flush=True)
            if n % 50 == 0:
                ITENS.write_text(json.dumps(cache))
    ITENS.write_text(json.dumps({**cache, "_versao": versao}))
    if estrito and falhas:
        raise RuntimeError(f"{falhas} consultas de itens falharam; publicação cancelada")
    ficam = []
    for l in linhas:
        info = cache.get(l["link"])
        info = {"me": info} if isinstance(info, str) else info or {}  # cache antigo só tinha o ME/EPP
        l["me_epp"] = info.get("me", "")
        # os itens mandam quando reconhecem alguma coisa; se não reconhecem nada, o título continua valendo
        achados = info.get("setores") or []
        novos = [s for s in achados if s in alvo]
        if novos:
            l["setor"] = ",".join(novos)
        elif OUTROS in achados:  # itens são de obra/veículo/combustível: a licitação não é nossa
            l["setor"] = ""
        if l["setor"]:
            ficam.append(l)
    print(f"\n  {len(linhas) - len(ficam)} descartadas: os itens não são dos setores", file=sys.stderr)
    return ficam


def main(alvo, estrito=False):
    vistos = set(VISTOS.read_text().split()) if VISTOS.exists() else set()
    data_final = (date.today() + timedelta(days=DIAS)).strftime("%Y%m%d")
    linhas, todos, ids_coletados = [], set(), set()
    ufs = sorted({r["uf"] for r in csv.DictReader(open(PASTA / "municipios.csv", encoding="utf-8"))})
    if estrito and len(ufs) != 27:
        raise RuntimeError("Lista de UFs incompleta; publicação cancelada")
    consultas = ((cod, nome, uf) for cod, nome in MODALIDADES.items()
                 for uf in (ufs if cod == 8 else [None]))
    for cod, nome, uf in consultas:
        print(f"Baixando {nome}" + (f" — {uf}" if uf else "") + "...", file=sys.stderr)
        for c in contratacoes(cod, data_final, estrito=estrito, uf=uf):
            id_ = c["numeroControlePNCP"]
            if estrito and uf and c["unidadeOrgao"]["ufSigla"] != uf:
                raise RuntimeError(f"PNCP retornou UF divergente para {id_}")
            if estrito and id_ in ids_coletados:
                raise RuntimeError(f"PNCP retornou compra duplicada: {id_}")
            ids_coletados.add(id_)
            setores = [s for s in setores_do(c["objetoCompra"]) if s in alvo]
            if not setores:
                continue
            todos.add(id_)
            org, und = c["orgaoEntidade"], c["unidadeOrgao"]
            linhas.append({
                "novo": "" if id_ in vistos else "NOVO",
                "setor": ",".join(setores),
                "modalidade": nome,
                "uf": und["ufSigla"],
                "municipio": und["municipioNome"],
                "orgao": org["razaoSocial"],
                "objeto": " ".join((c["objetoCompra"] or "").split()),
                "valor_estimado": f'{c["valorTotalEstimado"] or 0:.2f}'.replace(".", ","),
                "abertura": (c["dataAberturaProposta"] or "")[:16].replace("T", " "),
                "encerramento": (c["dataEncerramentoProposta"] or "")[:16].replace("T", " "),
                "link": f'https://pncp.gov.br/app/editais/{org["cnpj"]}/{c["anoCompra"]}/{c["sequencialCompra"]}',
                "portal": portal_de(c),  # a sala abre ~na hora do "encerramento" das propostas
                "link_portal": c.get("linkSistemaOrigem") or "",
            })
    linhas = sem_repetir(linhas)
    linhas.sort(key=lambda l: l["encerramento"])
    saida = PASTA / f"licitacoes_{date.today()}.csv"

    def salvar():
        with open(saida, "w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig + ";" = Excel BR abre certo
            w = csv.DictWriter(f, fieldnames=list(linhas[0]) if linhas else ["novo"], delimiter=";")
            w.writeheader()
            w.writerows(linhas)

    if not estrito:
        salvar()  # guarda a lista para investigação em uma execução manual
    print("Conferindo itens (ME/EPP e setor)...", file=sys.stderr)
    linhas = analisar_itens(linhas, alvo, estrito=estrito)
    if estrito and not linhas:
        raise RuntimeError("Coleta sem resultados; publicação cancelada")
    salvar()
    gerar_painel(linhas)
    VISTOS.write_text("\n".join(todos | vistos))
    novos = sum(l["novo"] == "NOVO" for l in linhas)
    print(f"{len(linhas)} licitações ({novos} novas) -> {saida}", file=sys.stderr)


def norm(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower().replace("'", "").replace("-", " ").strip()


def gerar_painel(linhas):
    """painel.html é o modelo; embute dados, municípios e logo e grava vale-lance.html autocontido."""
    # ponytail: casa cidade por nome+UF (99,9% bate); usar código IBGE se os erros incomodarem
    mun = {(r["uf"], norm(r["nome"])): (r["nome"], round(float(r["lat"]), 3), round(float(r["lon"]), 3))
           for r in csv.DictReader(open(PASTA / "municipios.csv", encoding="utf-8"))}
    linhas = [{**l, "geo": mun.get((l["uf"], norm(l["municipio"])), (0, None, None))[1:]} for l in linhas]
    cidades = json.dumps({f"{n} - {uf}": [la, lo] for (uf, _), (n, la, lo) in mun.items()}, ensure_ascii=False)
    dados = json.dumps(linhas, ensure_ascii=False).replace("</", "<\\/")  # objeto com "</script>" não quebra a página
    logo = base64.b64encode((PASTA / "marca" / "simbolo.svg").read_bytes()).decode()
    html = (PASTA / "painel.html").read_text(encoding="utf-8")
    html = html.replace('<script src="dados.js"></script>',
                        f"<script>const GERADO_EM = {json.dumps(time.strftime('%d/%m/%Y %H:%M'))};\n"
                        f"const DADOS = {dados};\nconst MUN = {cidades};</script>")
    html = html.replace("marca/simbolo.svg", f"data:image/svg+xml;base64,{logo}")
    (PASTA / "vale-lance.html").write_text(html, encoding="utf-8")
    # versão enxuta pro "Teste agora" do site (só dado público do PNCP; publicar = git push na pasta site/)
    curto = lambda s: s if len(s) <= 160 else s[:157].rsplit(" ", 1)[0] + "…"
    enxuto = [[l["setor"], l["uf"], l["municipio"], l["orgao"], curto(l["objeto"]), l["valor_estimado"], l["encerramento"],
               l["link"], l.get("me_epp", ""), *l["geo"], l.get("portal", ""), l.get("link_portal", "")] for l in linhas]
    (PASTA / "dados.js").write_text(
        f"const GERADO_EM = {json.dumps(time.strftime('%d/%m/%Y'))};\n"
        f"const DADOS = {json.dumps(enxuto, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')};\n"
        f"const MUN = {cidades};\n", encoding="utf-8")


def teste():
    assert setores_do("Aquisição de MEDICAMENTOS para farmácia básica") == ["saude"]
    assert setores_do("Gêneros alimentícios para merenda escolar") == ["alimentacao"]
    assert setores_do("Material de limpeza e higiene") == ["limpeza"]
    assert setores_do("Aquisição de veículos para a Secretaria de Saúde") == []
    assert setores_do(None) == []
    ex = {"tipoBeneficioNome": "Participação exclusiva para ME/EPP"}
    sem = {"tipoBeneficioNome": "Sem benefício"}
    assert me_epp([ex, ex]) == "exclusiva" and me_epp([ex, sem]) == "parcial" and me_epp([sem]) == me_epp([]) == "nao"
    assert norm("São Caetano d'Oeste") == "sao caetano doeste"
    assert portal_de({"linkSistemaOrigem": "https://cnetmobile.estaleiro.serpro.gov.br/x", "usuarioNome": "Compras.gov.br"}) == "Compras.gov.br"
    assert portal_de({"usuarioNome": "Licitações-E BB"}) == "Licitações-e (BB)"
    assert portal_de({"usuarioNome": "ECustomize Consultoria em Software S.A"}) == "Portal de Compras Públicas"
    assert portal_de({}) == ""
    assert portal_de({"usuarioNome": "Secretaria de Estado da Administração e da Previdência - SEAP-PR"}) == "Portal próprio do órgão"
    it = lambda *ds: [{"descricao": d} for d in ds]
    assert setores_por_itens([]) is None
    assert setores_por_itens(it("PAPEL HIGIENICO, FOLHA DUPLA", "DETERGENTE LIQUIDO NEUTRO")) == ["limpeza"]
    assert setores_por_itens(it("AGUA MINERAL NATURAL, COM GAS, 500 ML")) == ["alimentacao"]
    assert setores_por_itens(it("DIPIRONA SODICA 500 MG COMPRIMIDO", "SERINGA DESCARTAVEL 5 ML")) == ["saude"]
    assert setores_por_itens(it("Mirtazapina concentração: 15, forma farmacêutica: orodispersível")) == ["saude"]
    assert setores_por_itens(it("Amitriptilina Cloridrato dosagem: 25")) == ["saude"]
    assert setores_por_itens(it("PAVER DE CONCRETO", "AREIA MEDIA LAVADA", "CIMENTO CP II")) == [OUTROS]
    assert setores_por_itens(it("ARROZ TIPO 1", "FEIJAO CARIOCA", "CAFE TORRADO", "DETERGENTE")) == ["alimentacao"]
    assert setores_do("Serviços de segurança eletrônica com videomonitoramento") == ["eletronica"]
    assert setores_do("Consultoria jurídica preventiva e contenciosa") == ["consultoria"]
    assert setores_do("Aquisição de densitômetro ósseo em virtude de auditoria do TCE") == []  # "auditoria" de passagem
    assert setores_do("Elaboração de projeto gráfico e editorial") == []
    assert setores_do("Elaboração de projeto básico de requalificação da praça") == ["consultoria"]
    assert setores_do("Serviços de assessoria e consultoria na área contábil") == ["consultoria"]
    assert setores_do("Seguro patrimonial com cobertura e assessoria contra danos") == []
    assert setores_do("Material para a Assessoria de Mandados Judiciais") == []
    assert setores_do("Emissão, remarcação e CANCELAMENTO de bilhetes aéreos") == []  # "cancela" dentro de cancelamento
    assert setores_do("Catracas eletrônicas e cancela automática") == ["eletronica"]
    assert setores_do("Telefonia fixa e telefonia móvel corporativa") == []  # contrato de operadora, outro mercado
    assert setores_do("Infraestrutura de telefonia e PABX IP") == ["eletronica"]
    assert setores_do("Câmeras de vídeo USB tipo WebCam") == []
    assert setores_do("Instalação de 64 câmeras de segurança no cemitério") == ["eletronica"]
    assert setores_do("Aquisição e instalação de playgrounds e parques infantis") == []  # "instalação" sozinho não vale
    assert setores_do("Instalação de piso esportivo modular no ginásio") == []
    assert setores_por_itens(it("CAMERA IP BULLET 4MP", "CABO UTP CAT6", "SWITCH 24 PORTAS")) == ["eletronica"]
    # monitor cardíaco "com alarme sonoro" não pode virar eletrônica; sem casar nada, o título é que vale
    assert setores_por_itens(it("MONITOR DE PARAMETROS FISIOLOGICOS COM ALARME SONORO")) == []
    assert setores_do("Serviços de assessoramento na emissão de passagens aéreas") == []
    assert setores_do("Assessoramento técnico em gestão fiscal") == ["consultoria"]
    assert setores_por_itens(it("SERVICO DE CONSULTORIA CONTABIL, HORA TECNICA")) == ["consultoria"]
    assert setores_do("Aquisição de caixas em MDF") == ["madeira"]
    assert setores_do("Troféus e medalhas para os jogos escolares da rede municipal") == ["madeira"]
    assert setores_do("Aquisição de material de expediente") == ["papelaria"]
    # setores novos (26/12): confecção, gráfica, papelaria e EPI
    assert setores_do("Aquisição de uniformes escolares para a rede municipal") == ["uniformes"]
    assert setores_do("Contratação de serviços gráficos para impressão de cartilhas") == ["grafica"]
    assert setores_do("Aquisição de papel A4 e material escolar") == ["papelaria"]
    assert setores_do("Aquisição de equipamentos de proteção individual - EPI") == ["epi"]
    # os termos fracos continuam fora: impressora não é gráfica, peça de reposição não é uniforme
    assert setores_do("Aquisição de impressoras multifuncionais e scanners") == []
    assert setores_do("Aquisição de camisas de eixo para bomba hidráulica") == []
    assert setores_por_itens(it("LUVA NITRILICA SEM PO, CAIXA COM 100", "OCULOS DE PROTECAO INCOLOR")) == ["epi"]
    assert setores_por_itens(it("CAMISETA MALHA PV GOLA CARECA", "BONE BRIM COM ABA")) == ["uniformes"]
    # casos reais da rodada de 15/12 que "madeira" solto no título trazia junto
    assert setores_do("Aquisição de caminhonete zero quilômetro com carroceria de madeira") == []
    assert setores_do("Aquisição de playground ecológico em madeira plástica") == []
    assert setores_do("Registro de preços para aquisição de materiais de construção em geral") == []
    assert setores_do("Aquisições de madeiras de eucalipto e pinus, bem como macadame") == []
    assert setores_do("Confecção de mesa e bancos integrados em madeira") == []
    assert setores_do("Lousa com moldura de alumínio 120 x 90 cm") == []
    assert setores_do("Aquisição de caixa/armário guarda celular escolar em mdf") == ["madeira"]
    assert setores_do("Lembranças em madeira para os formandos") == ["madeira"]
    # artesanato: material comprado é nosso; contrato de oficineiro não (caso real da rodada de 26/12)
    assert setores_do("Aquisição de materiais de expediente e artesanato") == ["madeira", "papelaria"]
    assert setores_do("Contratação de oficineiros nas áreas de artesanato e artes visuais") == []
    # sistema de gestão do órgão não vira portal de disputa
    assert portal_de({"usuarioNome": "IPM Sistemas"}) == "" and portal_de({"usuarioNome": "Betha Sistemas"}) == ""
    # mesma compra publicada duas vezes: fica a que leva ao portal da disputa
    def pub(objeto, link_portal=""):
        return {"uf": "SC", "municipio": "Três Barras", "encerramento": "2027-01-08 08:00",
                "objeto": objeto, "link_portal": link_portal}
    r = sem_repetir([pub("CONTRATAÇÃO DE SERVIÇOS DE MUSICOTERAPIA"),
                     pub("[Portal de Compras Públicas] - CONTRATAÇÃO DE SERVIÇOS DE MUSICOTERAPIA", "https://p")])
    assert len(r) == 1 and r[0]["link_portal"] == "https://p", r
    assert len(sem_repetir([pub("COMPRA A"), pub("COMPRA B")])) == 2
    assert setores_por_itens(it("CAIXA EM MDF 3MM, 15X15X5 CM", "TROFEU EM MDF COM ACRILICO")) == ["madeira"]
    assert setores_por_itens(it("PORTA-RETRATO EM MDF", "MOLDURA EM MADEIRA MACICA")) == ["madeira"]
    # peça pequena não pode virar obra, nem obra virar peça: a madeira bruta continua em _outros
    assert setores_por_itens(it("MADEIRA SERRADA PARA FORMA", "CIMENTO CP II", "AREIA MEDIA")) == [OUTROS]
    assert setores_por_itens(it("LEMBRANCA PERSONALIZADA, CANECA DE PORCELANA")) == []
    # áudio: equipamento de som é mercado próprio, não segurança eletrônica
    assert setores_do("Aquisição de equipamentos de som ambiente para as escolas municipais") == ["audio"]
    assert setores_do("Registro de preços para aquisição de caixas acústicas e microfones") == ["audio"]
    assert setores_do("Aquisição de rádios comunicadores para a guarda municipal") == ["audio"]
    assert setores_do("Contratação de serviço de sonorização dos eventos do município") == ["audio"]
    assert setores_do("Implantação de videomonitoramento urbano com câmeras IP") == ["eletronica"]
    assert setores_por_itens(it("MESA DE SOM ANALOGICA 12 CANAIS COM INTERFACE DE AUDIO USB")) == ["audio"]
    assert setores_por_itens(it("CAIXA ACUSTICA ATIVA 300W", "MICROFONE SEM FIO DE MAO")) == ["audio"]
    # O novo recorte vale tanto para o título quanto para a descrição padronizada do item.
    for texto in (
        "Sistema de home theater 5.1", "HOME-THEATRE PARA AUDITORIO", "Sistema home cinema",
        "Sonorização ambiente", "Som multiroom", "SISTEMA MULTI-ROOM", "Audio multizona",
        "RECEIVER AV 7.2 HDMI", "Receiver de áudio e vídeo", "Matriz de vídeo HDMI",
        "Distribuição de áudio e vídeo", "Equipamentos audiovisuais para auditório", "Sistema audiovisual",
        "Sistema de domótica", "Automação residencial", "Automação de ambientes",
        "Automação de iluminação", "AUTOMACAO DE CORTINAS", "Automação de persianas",
        "Automação de sistema de áudio", "Controle integrado de som e iluminação",
    ):
        assert setores_do(texto) == ["audio"], texto
        assert setores_por_itens(it(texto)) == ["audio"], texto
    for texto in (
        "Automação industrial com CLP", "Automação de fábrica", "Automação de bombas de água",
        "Automação de processos administrativos", "Receiver GNSS para topografia",
        "Receiver de radiofrequência industrial", "Cortina de tecido", "Persiana manual",
        "Iluminação pública LED", "Sistema de videomonitoramento CFTV", "Forno industrial multizona",
    ):
        assert "audio" not in setores_do(texto), texto
        assert "audio" not in setores_por_itens(it(texto)), texto
    # "mixer" de cozinha e som automotivo não são o mercado
    assert setores_do("Aquisição de mixer e liquidificador para a merenda escolar") == ["alimentacao"]
    # "fonte de alimentação" não é comida: o CFTV estava entrando como alimentação
    assert setores_por_itens(it("FONTE DE ALIMENTACAO 12V 5A PARA CFTV")) == ["eletronica"]
    assert setores_do("Aquisição de equipamentos de TIC com fonte de alimentação bivolt") == []
    print("ok")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--teste"]:
        teste()
    elif set(args) - set(SETORES) - {"--estrito"}:
        sys.exit(f"Setor desconhecido. Opções: {', '.join(SETORES)}")
    else:
        main([a for a in args if a != "--estrito"] or list(SETORES), estrito="--estrito" in args)
