"""Build a private reproducible source archive from an explicit allowlist."""
import argparse
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.1.0"
FILES = (
    ".github/workflows/testes.yml", ".gitignore", "CHANGELOG.md",
    "README.md", "VERSION", "app.py",
    "docs/ENGENHARIA_REVERSA.md", "docs/SPEC_CRONOGRAMA_ENSAIO.md",
    "docs/specs/horario-do-cronograma.md", "exemplo-cronograma.json",
    "exemplo.json", "test_app.py", "test_controles.py",
    "test_horario_cronograma.py", "test_json_size_limit.py",
    "test_saida_markdown.py", "test_stdin.py", "test_tempo.py",
    "test_transicao.py", "test_validar_cli.py", "test_validation.py",
    "tools/package_source.py", "tools/verify_source.py",
)


def build(output: Path) -> None:
    if (ROOT / "VERSION").read_text(encoding="utf-8").strip() != VERSION:
        raise ValueError("unexpected version")
    assets = []
    for name in sorted(FILES):
        path = ROOT / name
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f"expected a regular source file: {name}")
        assets.append((name, path.read_bytes()))
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "x", compression=ZIP_STORED) as archive:
        for name, content in assets:
            member = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=ROOT / "dist" / f"esboco-pregacao-expositiva-{VERSION}-source.zip")
    args = parser.parse_args()
    build(args.output)
    print(args.output)
