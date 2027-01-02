#!/usr/bin/env python3
"""Stage a reviewed, pinned harness for Codex or Claude Code."""
from argparse import ArgumentParser
import os
from pathlib import Path
from subprocess import CalledProcessError, check_output
import sys

sys.dont_write_bytecode = True


def check_installer():
    # Check the helper before its module-level code can run.
    root = Path(__file__).resolve().parents[1]
    for script in ("scripts/install-codex.py", "scripts/harness_profile.py"):
        expected = check_output(
            ["git", "--no-replace-objects", "-C", str(root), "show", f"HEAD:{script}"],
            env={**os.environ, "GIT_ALLOW_PROTOCOL": ""},
        )
        path = root / script
        if path.is_symlink() or not path.is_file() or path.read_bytes() != expected:
            raise ValueError("el instalador local no coincide con la revisión")


try:
    check_installer()
except (CalledProcessError, OSError, ValueError) as error:
    sys.exit(f"Instalación rechazada: {error}")

from harness_profile import (
    LOCK_NAME, check_guide, git, managed_files, pending_files, profile_paths, resolve_revision,
    verify_profile, write_files,
)


def install(args, revision):
    if git("rev-parse", "HEAD").decode().strip() != revision:
        raise ValueError("HEAD no coincide con la revisión solicitada")
    home = args.home.resolve(strict=True)
    if not home.is_dir():
        raise ValueError("--home debe identificar un directorio ya existente")
    if args.project is not None:
        check_guide(args.project, revision)
    files = managed_files(revision, home, args.client)
    if args.verify:
        return 0, verify_profile(home, files, args.client)
    pending = pending_files(home, files, args.client)
    if args.apply:
        write_files(pending)
    return len(pending), len(files)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--revision", help="SHA de 40 caracteres del checkout revisado")
    parser.add_argument("--client", choices=("codex", "claude"), default="codex")
    parser.add_argument("--project", type=Path, help=f"raíz del proyecto con {LOCK_NAME}")
    parser.add_argument("--home", type=Path, default=Path.home())
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--apply", action="store_true", help="instala si no hay colisiones")
    modes.add_argument("--verify", action="store_true", help="comprueba la instalación sin escribir")
    options = parser.parse_args()
    try:
        revision = resolve_revision(options.project, options.revision)
        pending, total = install(options, revision)
    except (CalledProcessError, OSError, ValueError, RuntimeError) as error:
        sys.exit(f"Instalación rechazada: {error}")
    if options.verify:
        home = options.home.resolve()
        print(f"Verificado: {revision}; {total} ficheros gestionados.")
        rules, agents, skills = profile_paths(home, options.client)
        print(f"Reglas comunes: {rules}")
        print(f"Agentes {'Codex' if options.client == 'codex' else 'Claude Code'}: {agents}")
        print(f"Skills comunes: {skills}")
        if options.project is not None:
            print(f"Reglas del proyecto: {options.project.resolve() / 'AGENTS.md'}")
    else:
        mode = "Aplicado" if options.apply else "Previsualización"
        print(f"{mode}: {pending} por instalar, {total - pending} idénticos.")
