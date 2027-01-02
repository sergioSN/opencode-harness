#!/usr/bin/env python3
"""Diagnóstico y actualización asistida del arnés. Guía en docs/codex.md."""
from argparse import ArgumentParser
from contextlib import contextmanager
from difflib import unified_diff
from io import StringIO
import json
import os
from pathlib import Path
import shutil
from subprocess import CalledProcessError
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from harness_profile import (
    AGENTS, GUIDE_LINK, LOCK_NAME, ROOT, SKILLS, check_commit, check_guide,
    git, guide_suffix, managed_files, manifest_revision, profile_paths, profile_revision, profile_roles, read_files,
    resolve_revision, skill_files, verify_profile, write_files,
)


def check_catalog(kind, expected, observed, emit, skills=None):
    if not expected:
        return "not_applicable", [], []
    if observed is None:
        emit(f"Catálogo de {kind}s: pendiente de comprobar en el cliente")
        return "unknown", [], []
    visible = {name.strip() for name in observed.split(",")}
    missing = [name for name in expected if name not in visible]
    issues = []
    for name in missing:
        message = f"{kind} ausente en la sesión: {name}"
        if skills is not None:
            message += f". Lee {skills / name / 'SKILL.md'}"
        issues.append(message)
    if not issues:
        emit(f"Catálogo de {kind}s: nombres confirmados por la lista aportada")
    return "missing" if missing else "visible", missing, issues


def check_opencode(revision, config, emit):
    checkout = (config / "AGENTS.md").resolve(strict=True).parent
    for name in ("opencode.jsonc", "AGENTS.md", "agents", "skills", "commands"):
        link = config / name
        if not link.is_symlink() or link.resolve(strict=True) != checkout / name:
            raise ValueError(f"enlace de OpenCode incorrecto: {link}")
    head = git("-C", str(checkout), "rev-parse", "HEAD").decode().strip()
    emit(f"Revisión del perfil: {head}")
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


@contextmanager
def diagnostic_stage(report, code):
    try:
        yield
    except (CalledProcessError, OSError, ValueError, RuntimeError) as error:
        report["errors"].append("git_objects" if isinstance(error, CalledProcessError) else code)
        raise


def doctor(args):
    report = {
        "schema_version": 1, "client": args.client, "status": "failed",
        "revision": None, "installation": "unknown", "activation": "unknown",
        "visibility": {"skills": "unknown", "agents": "unknown"},
        "manual_fallback": [], "missing_tools": 0, "errors": [],
        "visibility_evidence": {"skills": "none", "agents": "none"},
    }
    try:
        diagnose(args, report, (lambda message: None) if args.json else print)
    except (CalledProcessError, OSError, ValueError, RuntimeError):
        if not args.json:
            raise
        print(json.dumps(report))
        sys.exit(1)
    report["status"] = "ok"
    if args.json:
        print(json.dumps(report))


def diagnose(args, report, emit):
    with diagnostic_stage(report, "pin_invalid"):
        revision = resolve_revision(args.project, args.revision)
    report["revision"] = revision
    emit(f"Revisión solicitada: {revision}")
    with diagnostic_stage(report, "git_objects"):
        emit(f"Checkout de la herramienta: {git('rev-parse', 'HEAD').decode().strip()}")
        check_commit(revision)
    if args.project is not None:
        emit(f"Reglas del proyecto: {args.project.resolve() / 'AGENTS.md'}")
        with diagnostic_stage(report, "guide_invalid"):
            check_guide(args.project, revision)

    with diagnostic_stage(report, "profile_invalid"):
        home = (args.home or Path.home()).resolve(strict=True)
    if args.client == "opencode":
        config = home / ".config/opencode"
        if not args.home and os.environ.get("OPENCODE_CONFIG_DIR"):
            config = Path(os.environ["OPENCODE_CONFIG_DIR"])
        skills = config / "skills"
        roles = AGENTS
    else:
        rules, _, skills = profile_paths(home, args.client)
        with diagnostic_stage(report, "git_objects"):
            roles = profile_roles(revision, args.client)
    if args.client == "opencode":
        rules = config / "AGENTS.md"
    emit(f"Reglas comunes: {rules}")
    emit(f"Skills de la revisión: {', '.join(SKILLS)}")
    emit(f"Agentes de la revisión: {', '.join(roles) or 'sin perfiles TOML'}")
    emit(f"Lectura explícita: {skills / 'ship-change/SKILL.md'}")
    visibility = report["visibility"]
    visibility["skills"], missing, issues = check_catalog(
        "skill", SKILLS, args.visible_skills, emit, skills)
    visibility["agents"], _, agent_issues = check_catalog(
        "agente", roles, args.visible_agents, emit)
    issues.extend(agent_issues)
    for catalog, state in visibility.items():
        if state in ("visible", "missing"):
            report["visibility_evidence"][catalog] = "provided_list"
        if state == "missing":
            report["errors"].append(f"{catalog}_missing")
        elif state == "unknown" and args.strict:
            report["errors"].append(f"{catalog}_required")
            issues.append(f"Falta --visible-{catalog} en modo estricto")
    for tool in args.require:
        location = shutil.which(tool)
        if location:
            emit(f"Ejecutable disponible: {location}")
        else:
            report["missing_tools"] += 1
            issues.append(f"falta el ejecutable {tool} en PATH")
    if report["missing_tools"]:
        report["errors"].append("tool_missing")
    try:
        if args.client == "opencode":
            count = check_opencode(revision, config, emit)
        else:
            emit(f"Revisión del perfil: {profile_revision(home, args.client)}")
            count = verify_profile(home, managed_files(revision, home, args.client), args.client)
        report["installation"] = "verified"
        report["manual_fallback"] = missing
        emit(f"Perfil verificado en disco: {count} ficheros de {revision}")
    except CalledProcessError:
        report["errors"].append("git_objects")
        raise
    except (OSError, ValueError, RuntimeError) as error:
        report["errors"].append("profile_invalid")
        report["installation"] = "failed"
        issues.append(str(error))
    if issues:
        raise ValueError("\n".join(issues))


def project_changes(project, current, target):
    policy = check_guide(project, current)
    if current == target:
        return {}
    lock = (project / LOCK_NAME).read_bytes().decode("utf-8")
    updated = lock.replace(current, target)
    if lock.count(current) != 1 or manifest_revision(updated) != target:
        raise ValueError(f"{LOCK_NAME} debe contener el SHA literal una sola vez")
    changes = {LOCK_NAME: (lock, updated)}
    print(f"{LOCK_NAME}\n- {current}\n+ {target}")
    if GUIDE_LINK.search(policy):
        old = guide_suffix(current)
        new = guide_suffix(target)

        def replace_guide(match):
            url = match.group()
            updated_url = url[:-len(old)] + new
            print(f"AGENTS.md\n- {url}\n+ {updated_url}")
            return updated_url

        changes["AGENTS.md"] = (policy, GUIDE_LINK.sub(replace_guide, policy))
    return changes


def project_patch(changes):
    lines = []
    for name, (old, new) in changes.items():
        diff = unified_diff(StringIO(old).readlines(), StringIO(new).readlines(),
                            fromfile=f"a/{name}", tofile=f"b/{name}")
        for line in diff:
            lines.append(line)
            if not line.endswith("\n"):
                lines.append("\n\\ No newline at end of file\n")
    return "".join(lines).encode("utf-8")


def check_patch_base(project):
    # A local edit can hide a guide URL even when the diff would only touch the lock.
    inputs = (LOCK_NAME, "AGENTS.md")
    repo = ("--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(project))
    try:
        top = git(*repo, "rev-parse", "--show-toplevel").decode().rstrip("\n")
        if Path(top).resolve() != project:
            raise ValueError("--project debe ser la raíz del repositorio Git")
        tracked = git(*repo, "ls-files", "-v", "--error-unmatch", "--", *inputs)
    except CalledProcessError:
        raise ValueError("prepara el parche en un proyecto Git con los archivos versionados") from None
    # Only ordinary tracked files, excluding skip-worktree and assume-unchanged.
    if set(tracked.decode().splitlines()) != {f"H {name}" for name in inputs}:
        raise ValueError(f"Git debe comprobar los cambios de {LOCK_NAME} y AGENTS.md")
    if git(*repo, "status", "--porcelain", "--", *inputs):
        raise ValueError(f"hay cambios locales en {LOCK_NAME} o AGENTS.md. Usa una copia limpia")


def profile_roots():
    home = Path.home()
    opencode = {home / ".config/opencode"}
    if os.environ.get("OPENCODE_CONFIG_DIR"):
        opencode.add(Path(os.environ["OPENCODE_CONFIG_DIR"]))
    configs = {home / ".agents", home / ".codex", home / ".claude", *opencode}
    if os.environ.get("CLAUDE_CONFIG_DIR"):
        configs.add(Path(os.environ["CLAUDE_CONFIG_DIR"]))
    if os.environ.get("CODEX_HOME"):
        configs.add(Path(os.environ["CODEX_HOME"]))
    # link.sh can point to another checkout, distinct from the tool's ROOT.
    for config in opencode:
        configs.update(config / name for name in ("skills", "agents", "commands"))
    return {path.resolve() for path in configs}


def new_destination(project, destination):
    destination = destination.parent.resolve(strict=True) / destination.name
    if destination.exists() or destination.is_symlink():
        raise ValueError(f"el destino ya existe: {destination}")
    if project in destination.parents or ROOT in destination.parents:
        raise ValueError("elige un destino fuera del proyecto y del arnés")
    configs = profile_roots()
    for path in (destination, *destination.parents):
        if (path.name in (".codex", ".agents", ".claude", ".git")
                or path.parts[-2:] == (".config", "opencode")
                or path in configs):
            raise ValueError(f"elige un destino fuera de {path}")
    return destination


def prepare(project, destination, changes, files):
    destination = new_destination(project, destination)
    check_patch_base(project)
    with TemporaryDirectory(dir=destination.parent) as tmp:
        bundle = Path(tmp) / "bundle"
        bundle.mkdir(mode=0o700)
        patch = bundle / "project.patch"
        patch.write_bytes(project_patch(changes))
        git("-C", str(project), "apply", "--whitespace=nowarn", "--check", str(patch))
        profile = bundle / "profile"
        expected = {profile / rel: data for rel, data in files.items()}
        write_files(expected)
        count = verify_profile(profile, expected)
        bundle.rename(destination)
    print(f"Perfil de prueba verificado: {destination / 'profile'} ({count} ficheros)")
    print(f"Revisa el parche antes de aplicarlo: {destination / 'project.patch'}")


def show_profile_changes(old, new):
    print(f"Perfil de Codex gestionado: {len(old)} → {len(new)} ficheros")
    for path in sorted(old.keys() | new.keys()):
        if old.get(path) == new.get(path):
            continue
        flag = "+" if path not in old else "-" if path not in new else "~"
        print(f"{flag} {path}")


def update(args):
    project = args.project.resolve(strict=True)
    current = resolve_revision(project)
    check_commit(current)
    check_commit(args.to)
    files = managed_files(args.to, Path())
    changes = project_changes(project, current, args.to)
    if not changes:
        print(f"El proyecto ya fija {current}. Sin cambios.")
        return
    show_profile_changes(managed_files(current, Path()), files)
    if args.prepare is None:
        print("Previsualización. Usa --prepare con un directorio nuevo para ensayar el cambio.")
    else:
        prepare(project, args.prepare, changes, files)
    print("El proyecto y el perfil actual se conservan.")


def main():
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("doctor", help="comprobar la instalación sin escribir")
    check.add_argument("--project", type=Path, help="raíz del proyecto con .harness-lock.json")
    check.add_argument("--revision", help="SHA revisado para un perfil local sin proyecto")
    check.add_argument("--client", choices=("codex", "opencode", "claude"), default="codex")
    check.add_argument("--home", type=Path, help="raíz del perfil (por defecto, la del usuario)")
    check.add_argument("--require", action="append", default=[], metavar="BIN",
                       help="localizar un ejecutable del proyecto (repetible)")
    check.add_argument("--visible-skills", help="skills observadas en la sesión, separadas por comas")
    check.add_argument("--visible-agents", help="agentes observados en la sesión, separados por comas")
    check.add_argument("--json", action="store_true", help="emitir diagnóstico JSON v1")
    check.add_argument("--strict", action="store_true",
                       help="exigir listas de visibilidad para todos los catálogos aplicables")
    check.set_defaults(run=doctor)
    change = commands.add_parser("update", help="previsualizar el cambio de revisión")
    change.add_argument("--project", type=Path, required=True, help="raíz del proyecto")
    change.add_argument("--to", required=True, metavar="SHA", help="commit revisado de destino")
    change.add_argument("--prepare", type=Path, metavar="DIR",
                        help="crear un perfil de prueba y un parche en un directorio nuevo")
    change.set_defaults(run=update)
    args = parser.parse_args()
    try:
        args.run(args)
    except (CalledProcessError, OSError, ValueError, RuntimeError) as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
