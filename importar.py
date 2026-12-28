"""Importa um catálogo CSV em uma única transação e explica cada decisão."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sqlite3
from contextlib import closing

CAMPOS = ["codigo", "nome", "quantidade"]


def criar_base(db, exemplo=False):
    db.execute("""CREATE TABLE IF NOT EXISTS catalogo(
        codigo TEXT PRIMARY KEY, nome TEXT NOT NULL,
        quantidade INTEGER NOT NULL CHECK (quantidade >= 0))""")
    if exemplo:
        db.executemany("INSERT INTO catalogo VALUES (?, ?, ?)",
                       [("A01", "Caneta", 1), ("B02", "Papel", 2)])


def validar(linha):
    if len(linha) != 3:
        raise ValueError("quantidade de colunas inválida")
    codigo, nome, qtd = (campo.strip() for campo in linha)
    codigo = codigo.upper()
    if not re.fullmatch(r"[A-Z0-9_-]{1,40}", codigo):
        raise ValueError("código ausente ou inválido")
    if not nome:
        raise ValueError("nome obrigatório")
    if not re.fullmatch(r"[0-9]{1,9}", qtd):
        raise ValueError("quantidade inválida")
    return codigo, nome, int(qtd)


def importar(db, arquivo, previa=False, exemplo=False):
    leitor = csv.reader(arquivo, strict=True)
    if next(leitor, []) != CAMPOS:
        raise ValueError("cabeçalho esperado: " + ",".join(CAMPOS))
    vistos = set()
    resultado = []
    with db:
        db.execute("BEGIN IMMEDIATE")
        criar_base(db, exemplo)
        for numero, linha in enumerate(leitor, start=2):
            item = {"registro": numero}
            resultado.append(item)
            try:
                codigo, nome, qtd = validar(linha)
                if codigo in vistos:
                    raise ValueError("código repetido no lote")
            except ValueError as exc:
                item.update(acao="rejeitado", motivo=str(exc))
                continue
            vistos.add(codigo)
            anterior = db.execute("SELECT nome, quantidade FROM catalogo WHERE codigo=?",
                                  (codigo,)).fetchone()
            if anterior is None:
                acao = "incluído"
                db.execute("INSERT INTO catalogo VALUES (?, ?, ?)", (codigo, nome, qtd))
            elif anterior == (nome, qtd):
                acao = "sem alteração"
            else:
                acao = "atualizado"
                db.execute("UPDATE catalogo SET nome=?, quantidade=? WHERE codigo=?",
                           (nome, qtd, codigo))
            item.update(codigo=codigo, acao=acao)
        if previa:
            db.rollback()
    return {"previa": previa, "totais": dict(Counter(r["acao"] for r in resultado)),
            "registros": resultado}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("csv", type=Path, nargs="?", default=Path(__file__).with_name("catalogo.csv"))
    cli.add_argument("--banco", type=Path, help="arquivo SQLite persistente, inicialmente vazio")
    cli.add_argument("--previa", action="store_true", help="desfaz a transação após a simulação")
    cli.add_argument("--repetir", action="store_true", help="processa o lote novamente na mesma sessão")
    args = cli.parse_args()
    if args.previa and args.repetir:
        cli.error("escolha prévia ou repetição")
    try:
        with closing(sqlite3.connect(args.banco or ":memory:")) as db:
            relatorios = []
            for i in range(2 if args.repetir else 1):
                with args.csv.open(encoding="utf-8-sig", newline="") as arquivo:
                    relatorios.append(importar(db, arquivo, previa=args.previa,
                                                exemplo=args.banco is None and i == 0))
            print(json.dumps(relatorios, ensure_ascii=False, indent=2))
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
