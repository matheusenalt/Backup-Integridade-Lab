"""Cria um snapshot local e só restaura arquivos com integridade verificada."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

LIMIT = 32 * 1024 * 1024
MANIFEST = "manifest.json"


def transfer(source, target, limit=LIMIT):
    digest, size = hashlib.sha256(), 0
    while chunk := source.read(65536):
        size += len(chunk)
        if size > limit:
            raise ValueError("Limite do laboratório excedido.")
        digest.update(chunk)
        target.write(chunk)
    return {"sha256": digest.hexdigest(), "size": size}


def create(source, archive):
    if source.is_symlink() or not source.is_dir():
        raise ValueError("A origem deve ser um diretório comum.")
    if archive.parent.is_symlink() or archive.resolve().is_relative_to(source.resolve()):
        raise ValueError("Escolha um diretório de saída separado.")
    with tempfile.TemporaryDirectory(dir=archive.parent) as staging:
        candidate = Path(staging) / "snapshot.zip"
        files, remaining = {}, LIMIT
        with ZipFile(candidate, "w", compression=ZIP_DEFLATED) as pack:
            # fwalk e openat limitam a leitura à árvore aberta e recusam links.
            for root, dirs, names, directory in os.fwalk(source, follow_symlinks=False):
                if any(stat.S_ISLNK(os.stat(d, dir_fd=directory, follow_symlinks=False).st_mode) for d in dirs):
                    raise ValueError("A origem contém um link simbólico.")
                for name in sorted(names):
                    relative = (Path(root) / name).relative_to(source).as_posix()
                    member = "files/" + relative
                    validate_name(member)
                    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
                    with os.fdopen(fd, "rb") as data:
                        initial = os.fstat(data.fileno())
                        if not stat.S_ISREG(initial.st_mode):
                            raise ValueError("A origem contém um arquivo especial.")
                        with pack.open(member, "w") as destination:
                            files[member] = transfer(data, destination, remaining)
                        remaining -= files[member]["size"]
                        final = os.fstat(data.fileno())
                        if initial.st_size != final.st_size or initial.st_mtime_ns != final.st_mtime_ns:
                            raise ValueError("A origem foi modificada durante o backup.")
            pack.writestr(MANIFEST, json.dumps(files, sort_keys=True))
        # Publicar o arquivo fechado por link evita substituir backup existente.
        os.chmod(candidate, 0o600)
        os.link(candidate, archive)


def validate_name(name):
    parts = name.split("/")
    if parts[0] != "files" or len(parts) < 2 or any(p in ("", ".", "..") or "\\" in p for p in parts):
        raise ValueError("Caminho fora do formato do snapshot.")
    return PurePosixPath(*parts[1:])


def restore(archive, destination):
    with ZipFile(archive) as pack:
        names = pack.namelist()
        if len(names) != len(set(names)) or MANIFEST not in names:
            raise ValueError("Manifesto ausente ou entradas repetidas.")
        if pack.getinfo(MANIFEST).file_size > 1024 * 1024:
            raise ValueError("Manifesto acima do limite.")
        files = json.loads(pack.read(MANIFEST))
        if not isinstance(files, dict) or set(files) != set(names) - {MANIFEST}:
            raise ValueError("Conteúdo diverge do manifesto.")
        paths = {key: validate_name(key) for key in files}
        if sum(pack.getinfo(key).file_size for key in files) > LIMIT:
            raise ValueError("Snapshot acima do limite.")
        destination.mkdir(mode=0o700)
        try:
            remaining = LIMIT
            for key, name in paths.items():
                path = destination / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with pack.open(key) as data, path.open("xb") as target:
                    actual = transfer(data, target, remaining)
                    remaining -= actual["size"]
                    if actual != files[key]:
                        raise ValueError("Falha na verificação de integridade.")
        except BaseException:
            shutil.rmtree(destination)
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    steps = parser.add_subparsers(dest="action", required=True)
    for action in ("criar", "restaurar"):
        command = steps.add_parser(action)
        command.add_argument("source", type=Path)
        command.add_argument("target", type=Path)
    args = parser.parse_args()
    try:
        (create if args.action == "criar" else restore)(args.source, args.target)
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"Operação interrompida ({type(error).__name__}).\n")
    print("Operação concluída.")
