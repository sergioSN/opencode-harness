#!/usr/bin/env python3
"""Stage a reviewed, pinned harness for Codex. See docs/codex-cloud.md."""
from argparse import ArgumentParser
from pathlib import Path
from subprocess import CalledProcessError, check_output
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://github.com/sergioSN/opencode-harness"
LOCK_NAME = ".harness-lock.json"
SKILLS = ("ship-change", "tdd", "diagnosing-bugs", "codebase-design", "code-review", "verification")
BEGIN = b"<!-- BEGIN SHARED HARNESS RULES -->"
END = b"<!-- END SHARED HARNESS RULES -->"


def git(*args):
    return check_output(["git", "-C", str(ROOT), *args])


def require_safe(path: Path, home: Path):
    cursor = path
    while cursor != home:
        if cursor.is_symlink() or (cursor.exists() and cursor != path and not cursor.is_dir()):
            raise ValueError(f"ruta incompatible: {cursor}")
        cursor = cursor.parent


def resolve_revision(args):
    revision = args.revision
    if args.project is not None:
        project = args.project.resolve(strict=True)
        lock = project / LOCK_NAME
        policy = project / "AGENTS.md"
        for path in (lock, policy):
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"{path} debe ser un fichero normal del proyecto")
        manifest = json.loads(lock.read_bytes())
        if (
            not isinstance(manifest, dict)
            or set(manifest) != {"source", "revision"}
            or manifest["source"] != SOURCE
        ):
            raise ValueError(f"{LOCK_NAME} debe fijar la fuente canónica y una revisión")
        if revision is not None and revision != manifest["revision"]:
            raise ValueError("--revision no coincide con el pin del proyecto")
        revision = manifest["revision"]
    if not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("indica el SHA Git completo y revisado")
    return revision


def install(args, revision):
    if git("rev-parse", "HEAD").decode().strip() != revision:
        raise ValueError("HEAD no coincide con la revisión solicitada")
    if git("show", f"{revision}:scripts/install-codex.py") != Path(__file__).read_bytes():
        raise ValueError("el instalador local no coincide con la revisión")
    home = args.home.resolve(strict=True)
    if not home.is_dir():
        raise ValueError("--home debe identificar un directorio ya existente")

    guide = git("show", f"{revision}:AGENTS.md")
    if guide.count(BEGIN) != 1 or guide.count(END) != 1 or guide.index(BEGIN) >= guide.index(END):
        raise ValueError("no se encontraron los límites del flujo compartido")
    rules = guide.split(BEGIN, 1)[1].split(END, 1)[0].strip()
    if not rules:
        raise ValueError("las reglas compartidas no pueden estar vacías")
    files = {home / ".codex/AGENTS.md": (
        f"# Harness compartido — {revision}\n\n".encode() + rules + b"\n"
    )}
    for role in ("developer", "reviewer", "janitor"):
        profile = f"{role}.toml"
        files[home / ".codex/agents" / profile] = git("show", f"{revision}:codex/agents/{profile}")
    skills_root = home / ".agents/skills"
    for name in SKILLS:
        records = git("ls-tree", "-r", "-z", revision, "--", f"skills/{name}").split(b"\0")
        for record in filter(None, records):
            header, raw = record.split(b"\t", 1)
            mode, kind, oid = header.split()
            rel = Path(raw.decode()).relative_to("skills")
            if mode != b"100644" or kind != b"blob" or rel.parts[0] != name or ".." in rel.parts:
                raise ValueError(f"recurso no admitido: {rel}")
            files[skills_root / rel] = git("cat-file", "blob", oid.decode())
        if skills_root / name / "SKILL.md" not in files:
            raise ValueError(f"skill incompleta: {name}")

    override = home / ".codex/AGENTS.override.md"
    if override.exists() or override.is_symlink():
        raise ValueError(f"{override} impediría descubrir las reglas; no se modificó nada")
    for path in files:
        require_safe(path, home)
    for name in SKILLS:
        dest = skills_root / name
        expected = {p for p in files if dest in p.parents}
        if dest.exists():
            if not dest.is_dir():
                raise ValueError(f"la ruta no es una carpeta: {dest}")
            actual = {p for p in dest.rglob("*") if not p.is_dir() or p.is_symlink()}
            if actual != expected:
                raise ValueError(f"la skill ya existe con otro contenido: {dest}")
    for path, content in files.items():
        if path.exists() and (not path.is_file() or path.read_bytes() != content):
            raise ValueError(f"la ruta ya contiene otros datos: {path}")

    pending = {path: content for path, content in files.items() if not path.exists()}
    if args.verify and pending:
        raise ValueError(f"faltan {len(pending)} de {len(files)} ficheros gestionados")
    if args.apply:
        for path, content in pending.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as target:
                target.write(content)
    return len(pending), len(files)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--revision", help="SHA de 40 caracteres del checkout revisado")
    parser.add_argument("--project", type=Path, help=f"raíz del proyecto con {LOCK_NAME}")
    parser.add_argument("--home", type=Path, default=Path.home())
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--apply", action="store_true", help="instala si no hay colisiones")
    modes.add_argument("--verify", action="store_true", help="comprueba la instalación sin escribir")
    options = parser.parse_args()
    try:
        revision = resolve_revision(options)
        pending, total = install(options, revision)
    except (CalledProcessError, OSError, ValueError, RuntimeError) as error:
        sys.exit(f"Instalación rechazada: {error}")
    if options.verify:
        home = options.home.resolve()
        print(f"Verificado: {revision}; {total} ficheros gestionados.")
        print(f"Reglas comunes: {home / '.codex/AGENTS.md'}")
        print(f"Agentes Codex: {home / '.codex/agents'}")
        print(f"Skills comunes: {home / '.agents/skills'}")
        if options.project is not None:
            print(f"Reglas del proyecto: {options.project.resolve() / 'AGENTS.md'}")
    else:
        mode = "Aplicado" if options.apply else "Previsualización"
        print(f"{mode}: {pending} por instalar, {total - pending} idénticos.")
