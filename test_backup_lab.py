import json
from pathlib import Path
import stat
import tempfile
import unittest
from zipfile import ZipFile

from backup_lab import create, restore


class TestBackup(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "origem"
        self.source.mkdir()
        (self.source / "teste.txt").write_text("conteúdo sintético")
        self.archive = self.root / "backup.zip"
        self.output = self.root / "isolado"

    def test_integridade_e_colisao(self):
        create(self.source, self.archive)
        self.assertEqual(stat.S_IMODE(self.archive.stat().st_mode), 0o600)
        restore(self.archive, self.output)
        self.assertEqual((self.output / "teste.txt").read_text(), "conteúdo sintético")
        with self.assertRaises(FileExistsError):
            restore(self.archive, self.output)
        with self.assertRaises(FileExistsError):
            create(self.source, self.archive)

    def test_corrupcao_remove_saida_parcial(self):
        with ZipFile(self.archive, "w") as pack:
            pack.writestr("files/teste.txt", b"alterado")
            pack.writestr("manifest.json", json.dumps({"files/teste.txt": {"sha256": "0" * 64, "size": 8}}))
        with self.assertRaises(ValueError):
            restore(self.archive, self.output)
        self.assertFalse(self.output.exists())

    def test_origem_recusa_links(self):
        (self.source / "link").symlink_to("teste.txt")
        with self.assertRaises(OSError):
            create(self.source, self.archive)
        self.assertFalse(self.archive.exists())
