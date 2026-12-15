import sqlite3
from pathlib import Path
import tempfile
import unittest

from backup_lab import restore
from operacao import executar, gerar_demo, validar_restauracao


class TestOperacao(unittest.TestCase):
    def test_recuperacao_e_retencao(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            origem, destino = root / "entrada", root / "snapshots"
            gerar_demo(origem)
            primeiro = executar(origem, destino, 1)
            segundo = executar(origem, destino, 1)
            self.assertNotEqual(primeiro["snapshot"], segundo["snapshot"])
            self.assertEqual(segundo["fora_da_retencao"], [primeiro["snapshot"]])
            restore(destino / segundo["snapshot"], root / "recuperado")
            validar_restauracao(root / "recuperado")

    def test_falha_nao_publica_snapshot(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            origem, destino = root / "entrada", root / "snapshots"
            gerar_demo(origem)
            (origem / "servico.sqlite").unlink()
            with self.assertRaises(sqlite3.OperationalError):
                executar(origem, destino, 2)
            self.assertEqual(list(destino.iterdir()), [])
