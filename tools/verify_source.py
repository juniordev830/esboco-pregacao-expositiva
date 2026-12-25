"""Exercise two identical archives and their independent extracted CLI."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from package_source import FILES, build


def main():
    with tempfile.TemporaryDirectory() as folder:
        directory = Path(folder)
        first, second = directory / "a.zip", directory / "b.zip"
        build(first)
        build(second)
        data = first.read_bytes()
        if data != second.read_bytes():
            raise RuntimeError("source packages differ")
        source = directory / "source"
        with ZipFile(first) as archive:
            if archive.testzip() is not None or archive.namelist() != sorted(FILES):
                raise RuntimeError("invalid source package")
            archive.extractall(source)
        subprocess.run([sys.executable, "-m", "unittest", "discover", "-v"],
                       cwd=source, check=True)
        fixture = source / "exemplo-cronograma.json"
        original = fixture.read_bytes()

        def cli(*options):
            return subprocess.check_output(
                [sys.executable, "app.py", str(fixture), *options], cwd=source)

        report = json.loads(cli())
        if report["quantidade_de_pontos"] != 2 or report["tempo"]["minutos_disponiveis"] != 18:
            raise RuntimeError("unexpected outline")
        if cli("--markdown").decode("utf-8") != report["esboco_markdown"] + "\n":
            raise RuntimeError("unexpected Markdown output")
        if cli("--validar") or "19:46–19:48".encode() not in cli("--cronograma", "--inicio", "19:30", "--sem-titulos"):
            raise RuntimeError("unexpected validation or schedule")
        if fixture.read_bytes() != original:
            raise RuntimeError("fixture was modified")
        print(f"Source ZIP: {len(data)} bytes SHA-256 {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
