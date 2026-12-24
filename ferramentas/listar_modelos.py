# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Refaz instalador/modelos.json: o nome, o tamanho e o resumo de cada arquivo dos modelos de IA, na revisão fixa que o
instalador/baixar_modelos.py pede. Rodar só quando um modelo ou uma revisão mudar lá. Lê fichas públicas; nenhum peso é baixado.

  python ferramentas/listar_modelos.py
"""
import ast
import fnmatch
import json
import urllib.request
from pathlib import Path

INSTALADOR = Path(__file__).resolve().parents[1] / "instalador"


def pedidos() -> list[tuple[str, str, list[str]]]:
    """A lista HF do baixar_modelos.py, lida sem rodar o arquivo (ele mexe em variáveis do ambiente ao abrir)."""
    nomes: dict = {}
    for no in ast.parse((INSTALADOR / "baixar_modelos.py").read_text(encoding="utf-8")).body:
        if isinstance(no, ast.Assign) and getattr(no.targets[0], "id", "") in ("PESOS", "WHISPER_PEQUENO", "HF"):
            exec(compile(ast.Module([no], []), "baixar_modelos.py", "exec"), nomes)
    return nomes["HF"]


def arquivos(repo: str, revisao: str, padroes: list[str]) -> list[list]:
    url = f"https://huggingface.co/api/models/{repo}/tree/{revisao}?recursive=true"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "pandora-instalador"}), timeout=60) as r:
        if r.headers.get("Link"):
            raise SystemExit(f"{repo}: a lista veio em mais de uma página")
        arvore = json.load(r)
    return sorted([a["path"], a["size"], "sha256:" + a["lfs"]["oid"] if a.get("lfs") else "git:" + a["oid"]]
                  for a in arvore if a["type"] == "file" and any(fnmatch.fnmatch(a["path"], p) for p in padroes))


def main() -> None:
    sai = {repo: {"revisao": rev, "arquivos": arquivos(repo, rev, padroes)} for repo, rev, padroes in pedidos()}
    (INSTALADOR / "modelos.json").write_text(json.dumps(sai, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    for repo, ficha in sai.items():
        print(f"{repo}: {len(ficha['arquivos'])} arquivos, {sum(a[1] for a in ficha['arquivos']) / 2**30:.2f} GB")


if __name__ == "__main__":
    main()
