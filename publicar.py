"""Prepara somente os arquivos públicos após uma coleta completa."""
import json
import re
import shutil
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).parent
DESTINO = RAIZ / "publico"


def main():
    dados = (RAIZ / "dados.js").read_text(encoding="utf-8")
    data = re.search(r'^const GERADO_EM = "(\d{2}/\d{2}/\d{4})";', dados)
    lista = re.search(r'^const DADOS = (.+);$', dados, re.M)
    if not data or data.group(1) != date.today().strftime("%d/%m/%Y") or not lista:
        raise RuntimeError("dados.js ausente ou desatualizado")
    linhas = json.loads(lista.group(1))
    if not linhas or any(len(linha) != 13 for linha in linhas):
        raise RuntimeError("Base vazia ou com formato inesperado")
    if any(not linha[7].startswith("https://pncp.gov.br/app/editais/") for linha in linhas):
        raise RuntimeError("Link PNCP inválido")
    resumos = sorted((RAIZ / "resumos").glob("resumo-*.html"))
    if not any(r.name == "resumo-76919083000189-2026-208.html" for r in resumos):
        raise RuntimeError("Resumo público referenciado pelo site está ausente")
    DESTINO.mkdir(exist_ok=True)
    for nome in ("index.html", "piloto.html", "dados.js"):
        shutil.copyfile(RAIZ / nome, DESTINO / nome)
    pasta = DESTINO / "resumos"
    pasta.mkdir(exist_ok=True)
    for r in resumos:
        shutil.copyfile(r, pasta / r.name)
    print(f"Publicação preparada: {len(linhas)} licitações, {len(resumos)} resumo(s), {data.group(1)}")


if __name__ == "__main__":
    main()
