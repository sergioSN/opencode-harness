"""Read the pinned harness from local Git objects and compare agent profiles."""
import json
import os
from pathlib import Path
import re
from subprocess import CalledProcessError, PIPE, check_output


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ("https://github.com/sergioSN/opencode-harness",
           "https://github.com/sergioSN/ai-dev-harness")
LOCK_NAME = ".harness-lock.json"
SKILLS = ("ship-change", "tdd", "diagnosing-bugs", "codebase-design", "code-review", "verification")
AGENTS = ("developer", "reviewer", "janitor")
BEGIN = b"<!-- BEGIN SHARED HARNESS RULES -->"
END = b"<!-- END SHARED HARNESS RULES -->"
# Capture candidate guide URLs, leaving fragments and sentence punctuation intact.
GUIDE_LINK = re.compile(
    r"(?<![a-z0-9+.-])[a-z][a-z0-9+.-]*://"
    r"[^()\s<>\[\]|`*]+?/(?:opencode-harness|ai-dev-harness)(?:\.git)?(?=[/?#])"
    r"[^()\s<>\[\]|`*]*/docs/codex(?:-[\w-]+)?\.md"
    # Include unexpected suffixes for rejection, excluding prose and Markdown.
    r"""(?:[^()\s<>\[\]|`*#]*[^()\s<>\[\]|`*#.,;:!'"_~])?""", re.IGNORECASE,
)


def git(*args):
    return check_output(
        ["git", "--no-replace-objects", "-C", str(ROOT), *args],
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": ""}, stderr=PIPE,
    )


def require_safe(path: Path, home: Path):
    cursor = path
    while cursor != home:
        if cursor.is_symlink() or (cursor.exists() and cursor != path and not cursor.is_dir()):
            raise ValueError(f"ruta incompatible: {cursor}")
        cursor = cursor.parent


def checked_sha(revision):
    if not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("indica el SHA Git completo y revisado")
    return revision


def unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"{LOCK_NAME} contiene una clave duplicada: {key}")
        fields[key] = value
    return fields


def manifest_revision(data):
    manifest = json.loads(data, object_pairs_hook=unique_fields)
    if (
        not isinstance(manifest, dict)
        or set(manifest) != {"source", "revision"}
        or manifest["source"] not in SOURCES
    ):
        raise ValueError(f"{LOCK_NAME} debe fijar la fuente canónica y una revisión")
    return checked_sha(manifest["revision"])


def resolve_revision(project, revision=None):
    if project is None:
        return checked_sha(revision)
    project = project.resolve(strict=True)
    for path in (project / LOCK_NAME, project / "AGENTS.md"):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"{path} debe ser un fichero normal del proyecto")
    pinned = manifest_revision((project / LOCK_NAME).read_bytes())
    if revision is not None and revision != pinned:
        raise ValueError("--revision no coincide con el pin del proyecto")
    return pinned


def guide_suffix(revision):
    names = ("docs/codex.md", "docs/codex-cloud.md")
    paths = [path.as_posix() for path in read_files(revision, *names)]
    if len(paths) != 1 or paths[0] not in names:
        raise ValueError(f"guía de Codex ausente o ambigua en {revision}")
    return f"/blob/{revision}/{paths[0]}"


def check_guide(project, revision):
    policy = (project / "AGENTS.md").read_bytes().decode("utf-8")
    links = GUIDE_LINK.findall(policy)
    if links:
        suffix = guide_suffix(revision)
        expected = tuple(source + suffix for source in SOURCES)
        if any(link not in expected for link in links):
            raise ValueError(f"AGENTS.md apunta a otra guía. Se esperaba {expected}")
    return policy


def check_commit(revision):
    checked_sha(revision)
    try:
        if git("cat-file", "-t", revision) == b"commit\n":
            return
    except CalledProcessError:
        pass
    raise ValueError(f"se necesita el commit {revision} con sus objetos Git locales")


def codex_roles(revision):
    # The first adapter shipped six skills before the TOML profiles existed.
    if not git("ls-tree", revision, "--", "codex/agents"):
        if git("ls-tree", revision, "--", "docs/codex-cloud.md"):
            return ()
        raise ValueError("faltan los perfiles de agentes de Codex en la revisión")
    return AGENTS


def read_files(revision, *paths):
    files = {}
    records = git("ls-tree", "-r", "-z", revision, "--", *paths).split(b"\0")
    for record in filter(None, records):
        header, raw = record.split(b"\t", 1)
        mode, kind, oid = header.split()
        rel = Path(raw.decode())
        if mode != b"100644" or kind != b"blob" or rel.is_absolute() or ".." in rel.parts:
            raise ValueError(f"recurso no admitido: {rel}")
        files[rel] = git("cat-file", "blob", oid.decode())
    return files


def skill_files(revision):
    files = read_files(revision, *(f"skills/{name}" for name in SKILLS))
    for name in SKILLS:
        if Path("skills", name, "SKILL.md") not in files:
            raise ValueError(f"skill incompleta: {name}")
    return files


def profile_paths(home, client):
    if client == "codex":
        return home / ".codex/AGENTS.md", home / ".codex/agents", home / ".agents/skills"
    if client == "claude":
        return home / ".claude/CLAUDE.md", home / ".claude/agents", home / ".claude/skills"
    raise ValueError(f"cliente no admitido: {client}")


def profile_roles(revision, client):
    if client == "codex":
        return codex_roles(revision)
    if client == "claude":
        expected = tuple(f"claude/agents/{role}.md" for role in AGENTS)
        if set(read_files(revision, "claude/agents")) != {Path(p) for p in expected}:
            raise ValueError(f"la revisión {revision} no contiene el adaptador de Claude Code completo")
        return AGENTS
    raise ValueError(f"cliente no admitido: {client}")


def managed_files(revision, home, client="codex"):
    rules_path, agents_root, skills_root = profile_paths(home, client)
    ext = "toml" if client == "codex" else "md"
    profiles = [f"{client}/agents/{role}.{ext}" for role in profile_roles(revision, client)]
    source = read_files(revision, "AGENTS.md", *profiles)
    for path in ["AGENTS.md", *profiles]:
        if Path(path) not in source:
            raise ValueError(f"falta {path} en la revisión")
    guide = source[Path("AGENTS.md")]
    if guide.count(BEGIN) != 1 or guide.count(END) != 1 or guide.index(BEGIN) >= guide.index(END):
        raise ValueError("no se encontraron los límites del flujo compartido")
    rules = guide.split(BEGIN, 1)[1].split(END, 1)[0].strip()
    if not rules:
        raise ValueError("las reglas compartidas no pueden estar vacías")
    files = {rules_path: (
        f"# Harness compartido — {revision}\n\n".encode() + rules + b"\n"
    )}
    for profile in profiles:
        files[agents_root / Path(profile).name] = source[Path(profile)]
    for rel, content in skill_files(revision).items():
        files[skills_root / rel.relative_to("skills")] = content
    return files


def profile_revision(home, client="codex"):
    rules, _, _ = profile_paths(home, client)
    require_safe(rules, home)
    if rules.is_file():
        with rules.open("rb") as source:
            match = re.fullmatch("# Harness compartido — ".encode() + rb"([a-f0-9]{40})\n",
                                 source.readline(128))
        if match:
            return match.group(1).decode()
    return "sin identificar"


def pending_files(home, files, client="codex"):
    _, _, skills_root = profile_paths(home, client)
    override = home / ".codex/AGENTS.override.md"
    if client == "codex" and (override.exists() or override.is_symlink()):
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
                changed = ", ".join(str(p.relative_to(home)) for p in sorted(actual ^ expected))
                raise ValueError(f"la skill ya existe con otro contenido: {changed}")
    for path, content in files.items():
        if path.exists() and (not path.is_file() or path.read_bytes() != content):
            raise ValueError(f"la ruta ya contiene otros datos: {path}")

    return {path: content for path, content in files.items() if not path.exists()}


def verify_profile(home, files, client="codex"):
    missing = pending_files(home, files, client)
    if missing:
        raise ValueError("faltan archivos: " + ", ".join(str(p.relative_to(home)) for p in missing))
    return len(files)


def write_files(pending):
    for path, content in pending.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as target:
            target.write(content)
