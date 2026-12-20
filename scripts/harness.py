#!/usr/bin/env python3
"""Diagnóstico del arnés de un proyecto. Guía en docs/codex.md."""
from argparse import ArgumentParser
import os
from pathlib import Path
import shutil
from subprocess import CalledProcessError
import sys

sys.dont_write_bytecode = True
from harness_profile import (
    AGENTS, SKILLS, check_commit, check_guide, codex_roles, git, managed_files,
    profile_revision, read_files, resolve_revision, skill_files, verify_profile,
)


def check_catalog(kind, expected, observed, skills=None):
    if not expected:
        return []
    if observed is None:
        print(f"Catálogo de {kind}s: pendiente de comprobar en el cliente")
        return []
    visible = {name.strip() for name in observed.split(",")}
    issues = []
    for name in expected:
        if name not in visible:
            message = f"{kind} ausente en la sesión: {name}"
            if skills is not None:
                message += f". Lee {skills / name / 'SKILL.md'}"
            issues.append(message)
    if not issues:
        print(f"Catálogo de {kind}s: nombres confirmados por la lista aportada")
    return issues


def check_opencode(revision, config):
    checkout = (config / "AGENTS.md").resolve(strict=True).parent
    for name in ("opencode.jsonc", "AGENTS.md", "agents", "skills", "commands"):
        link = config / name
        if not link.is_symlink() or link.resolve(strict=True) != checkout / name:
            raise ValueError(f"enlace de OpenCode incorrecto: {link}")
    head = git("-C", str(checkout), "rev-parse", "HEAD").decode().strip()
    print(f"Revisión del perfil: {head}")
    if head != revision:
        raise ValueError(f"el checkout enlazado de OpenCode está en {head}")
    files = read_files(revision, "AGENTS.md", "opencode.jsonc", "commands", "agents")
    files = {path: data for path, data in files.items() if path.name != ".gitkeep"}
    required = ["AGENTS.md", "opencode.jsonc", "commands/ship.md"]
    required.extend(f"agents/{role}.md" for role in AGENTS)
    for name in required:
        if Path(name) not in files:
            raise ValueError(f"falta {name} en la revisión")
    files.update(skill_files(revision))
    for rel, content in files.items():
        path = checkout / rel
        if path.resolve(strict=True) != path or not path.is_file() or path.read_bytes() != content:
            raise ValueError(f"archivo de OpenCode distinto de la revisión: {rel}")
    return len(files)


def doctor(args):
    revision = resolve_revision(args.project, args.revision)
    print(f"Revisión solicitada: {revision}")
    print(f"Checkout de la herramienta: {git('rev-parse', 'HEAD').decode().strip()}")
    check_commit(revision)
    if args.project is not None:
        print(f"Reglas del proyecto: {args.project.resolve() / 'AGENTS.md'}")
        check_guide(args.project, revision)

    home = (args.home or Path.home()).resolve(strict=True)
    if args.client == "opencode":
        config = home / ".config/opencode"
        if not args.home and os.environ.get("OPENCODE_CONFIG_DIR"):
            config = Path(os.environ["OPENCODE_CONFIG_DIR"])
        skills = config / "skills"
        roles = AGENTS
    else:
        config = home / ".codex"
        skills = home / ".agents/skills"
        roles = codex_roles(revision)
    print(f"Reglas comunes: {config / 'AGENTS.md'}")
    print(f"Skills de la revisión: {', '.join(SKILLS)}")
    print(f"Agentes de la revisión: {', '.join(roles) or 'sin perfiles TOML'}")
    print(f"Lectura explícita: {skills / 'ship-change/SKILL.md'}")
    issues = check_catalog("skill", SKILLS, args.visible_skills, skills)
    issues.extend(check_catalog("agente", roles, args.visible_agents))
    for tool in args.require:
        location = shutil.which(tool)
        if location:
            print(f"Ejecutable disponible: {location}")
        else:
            issues.append(f"falta el ejecutable {tool} en PATH")
    try:
        if args.client == "opencode":
            count = check_opencode(revision, config)
        else:
            print(f"Revisión del perfil: {profile_revision(home)}")
            count = verify_profile(home, managed_files(revision, home))
        print(f"Perfil verificado en disco: {count} ficheros de {revision}")
    except (OSError, ValueError) as error:
        issues.append(str(error))
    if issues:
        raise ValueError("\n".join(issues))


def main():
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("doctor", help="comprobar la instalación sin escribir")
    check.add_argument("--project", type=Path, help="raíz del proyecto con .harness-lock.json")
    check.add_argument("--revision", help="SHA revisado para un perfil local sin proyecto")
    check.add_argument("--client", choices=("codex", "opencode"), default="codex")
    check.add_argument("--home", type=Path, help="raíz del perfil (por defecto, la del usuario)")
    check.add_argument("--require", action="append", default=[], metavar="BIN",
                       help="localizar un ejecutable del proyecto (repetible)")
    check.add_argument("--visible-skills", help="skills observadas en la sesión, separadas por comas")
    check.add_argument("--visible-agents", help="agentes observados en la sesión, separados por comas")
    args = parser.parse_args()
    try:
        doctor(args)
    except (CalledProcessError, OSError, ValueError, RuntimeError) as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
