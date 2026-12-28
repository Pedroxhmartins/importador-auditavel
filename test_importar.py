import csv
from io import StringIO
import sqlite3
import unittest
from pathlib import Path

from importar import importar


def lote(texto):
    return StringIO("codigo,nome,quantidade\n" + texto)


class TesteCarga(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)

    def linhas(self):
        return self.db.execute("SELECT * FROM catalogo ORDER BY codigo").fetchall()

    def test_repeticao(self):
        with Path("catalogo.csv").open() as f:
            r = importar(self.db, f, exemplo=True)
            self.assertEqual(r["totais"], {"incluído": 3, "atualizado": 1,
                                           "sem alteração": 1, "rejeitado": 1})
            self.assertEqual(r["registros"][-1]["registro"], 7)
            f.seek(0)
            self.assertEqual(importar(self.db, f)["totais"],
                             {"sem alteração": 5, "rejeitado": 1})
        self.assertEqual(len(self.linhas()), 5)

    def test_previa(self):
        importar(self.db, lote("A,Caneta,1"))
        r = importar(self.db, lote("A,Caneta,2\nB,Livro,2"), previa=True)
        self.assertEqual(self.linhas(), [("A", "Caneta", 1)])
        self.assertEqual(r["totais"], {"atualizado": 1, "incluído": 1})

    def test_primeiro_valido_vence(self):
        r = importar(self.db, lote(" a ,Papel,-1\na,Papel,2\nA,Caderno,1"))
        self.assertEqual(self.linhas(), [("A", "Papel", 2)])
        self.assertEqual(r["totais"]["rejeitado"], 2)

    def test_codigo_texto(self):
        importar(self.db, lote("007,Caneta,0\n7,Papel,1"))
        self.assertEqual([x[0] for x in self.linhas()], ["007", "7"])

    def test_erro_estrutural_desfaz_lote(self):
        importar(self.db, lote(""))
        with self.assertRaises(csv.Error):
            importar(self.db, lote('A,Teste,2\nB,"aberto,3'))
        self.assertFalse(self.linhas())

    def test_campos(self):
        r = importar(self.db, lote("A,,2\nB,Casa,3.5\nC,Objeto\nD,Copo,0"))
        self.assertEqual(r["totais"], {"rejeitado": 3, "incluído": 1})
        self.assertEqual(self.linhas(), [("D", "Copo", 0)])
