"""Automatiza o backup e a validação de um serviço fictício com SQLite."""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
from uuid import uuid4

from backup_lab import create, restore

NOME_SNAPSHOT = re.compile(r"servico-\d{8}T\d{6}Z-[0-9a-f]{32}\.zip")
BANCO = "servico.sqlite"


def gerar_demo(raiz):
    volume = raiz / "volume"
    volume.mkdir(parents=True)
    (volume / "inventario.txt").write_text("Servico de exemplo — teste de continuidade\n")
    with closing(sqlite3.connect(raiz / BANCO)) as banco, banco:
        banco.execute("CREATE TABLE registros (id INTEGER PRIMARY KEY, descricao TEXT NOT NULL)")
        banco.execute("INSERT INTO registros VALUES (1, 'registro fictício')")


def exportar_banco(caminho, saida):
    with closing(sqlite3.connect(caminho.as_uri() + "?mode=ro", uri=True)) as original:
        with closing(sqlite3.connect(":memory:")) as consistente:
            original.backup(consistente)
            saida.write_text("\n".join(consistente.iterdump()) + "\n", encoding="utf-8")


def validar_restauracao(raiz):
    inventario = raiz / "volume/inventario.txt"
    dump = raiz / "banco.sql"
    if not inventario.is_file() or not dump.is_file():
        raise ValueError("Inventário ou dump ausente na restauração.")
    # O dump é produzido neste fluxo e executado em banco descartável, em memória.
    with closing(sqlite3.connect(":memory:")) as banco:
        banco.executescript(dump.read_text(encoding="utf-8"))
        if banco.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("A reconstrução do banco não passou na verificação.")


def snapshots_excedentes(destino, manter):
    if manter < 1:
        raise ValueError("Mantenha ao menos um snapshot.")
    arquivos = sorted((p for p in destino.iterdir()
                      if NOME_SNAPSHOT.fullmatch(p.name) and p.is_file() and not p.is_symlink()),
                      key=lambda arquivo: (arquivo.stat().st_mtime_ns, arquivo.name))
    return [p.name for p in arquivos[:-manter]]


def executar(origem, destino, manter):
    origem, destino = origem.resolve(), destino.resolve()
    if destino.is_relative_to(origem):
        raise ValueError("O destino deve ficar fora da origem.")
    if manter < 1:
        raise ValueError("Mantenha ao menos um snapshot.")
    destino.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc)
    nome = f"servico-{timestamp:%Y%m%dT%H%M%SZ}-{uuid4().hex}.zip"
    with tempfile.TemporaryDirectory(dir=destino) as temp:
        base = Path(temp)
        coleta = base / "coleta"
        coleta.mkdir()
        # O fluxo copia arquivos do volume pelo mesmo leitor que já recusa links.
        volume_zip = base / "volume.zip"
        create(origem / "volume", volume_zip)
        restore(volume_zip, coleta / "volume")
        exportar_banco(origem / BANCO, coleta / "banco.sql")
        candidato = base / nome
        create(coleta, candidato)
        validacao = base / "validacao"
        restore(candidato, validacao)
        validar_restauracao(validacao)
        os.link(candidato, destino / nome)
    registro = {
        "horario": timestamp.isoformat(), "snapshot": nome,
        "estado": "restauração verificada", "fora_da_retencao": snapshots_excedentes(destino, manter),
    }
    return registro


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    operacoes = parser.add_subparsers(dest="acao", required=True)
    demo = operacoes.add_parser("demo")
    demo.add_argument("origem", type=Path)
    executar_parser = operacoes.add_parser("executar")
    executar_parser.add_argument("origem", type=Path)
    executar_parser.add_argument("destino", type=Path)
    executar_parser.add_argument("--manter", type=int, default=3)
    args = parser.parse_args()
    try:
        if args.acao == "demo":
            gerar_demo(args.origem)
        else:
            print(json.dumps(executar(args.origem, args.destino, args.manter), ensure_ascii=False))
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as error:
        parser.exit(1, f"Execução interrompida ({type(error).__name__}).\n")
