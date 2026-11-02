#!/usr/bin/env python3
"""Synchronize immutable, provenance-tracked session copies across WSL/Windows."""
import argparse
import base64
import copy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def canonical_json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def fingerprint(exported):
    """Hash canonical export bytes; never persist the transcript itself."""
    return hashlib.sha256(canonical_json(exported).encode('utf-8')).hexdigest()


def copy_identity(origin, source_id, exported, parent_copy=None, fork_copy=None):
    """Give each immutable source revision a deterministic, fresh session ID."""
    identity = hashlib.sha256((origin + '\0' + source_id + '\0' + fingerprint(exported) +
                               '\0' + (parent_copy or '') + '\0' + (fork_copy or '')).encode()).hexdigest()[:32]
    return 'ses_' + identity


def provenance_record(origin, exported, copy_id, imported_export):
    return {
        'version': 1,
        'origin': origin,
        'source_id': exported['info']['id'],
        'source_hash': fingerprint(exported),
        'copy_id': copy_id,
        'copy_hash': fingerprint(imported_export),
    }


def is_diverged(record, source_hash, copy_hash):
    """True only when both replicas changed from their last recorded state."""
    return (source_hash != record.get('source_hash') and
            copy_hash != record.get('copy_hash'))


def remap_export(exported, copy_id, location, copied_parent=None, copied_fork=None):
    """Prepare a new immutable replica without changing the source export."""
    payload = json.loads(canonical_json(exported))
    payload['info']['id'] = copy_id
    payload['info']['location']['directory'] = location
    if copied_parent:
        if payload['info'].get('parentID'):
            payload['info']['parentID'] = copied_parent
    if copied_fork and payload['info'].get('fork', {}).get('sessionID'):
        payload['info']['fork']['sessionID'] = copied_fork
    return payload


def relationships_match(info, parent_id, fork_id):
    return (info.get('parentID') == parent_id and
            (info.get('fork') or {}).get('sessionID') == fork_id)


def record_key(origin, source_id):
    return origin + ':' + source_id


def sync_sessions(source, destination, origin, manifest, map_location, dry_run=True, persist_manifest=None):
    """Sync immutable revisions via endpoint adapters exposing list/export/import."""
    def persist():
        if persist_manifest:
            persist_manifest()

    records = copy.deepcopy(manifest['records']) if dry_run else manifest['records']
    known_copies = set()
    for entry in records.values():
        revisions = entry.get('revisions', [entry])
        known_copies.update(item.get('copy_id') for item in revisions if item.get('copy_id'))
        if entry.get('pending', {}).get('copy_id'):
            known_copies.add(entry['pending']['copy_id'])
    sessions = [item for item in source.list_sessions() if item['id'] not in known_copies]
    ordered = order_sessions(sessions)
    source_ids = {item['id'] for item in sessions}
    for key, item in records.items():
        if (not dry_run and key.startswith(origin + ':') and item.get('pending') and
                item['pending'].get('source_id') not in source_ids):
            raise RuntimeError('Hay una importación pendiente cuyo origen ya no está disponible')
    target_sessions = list(destination.list_sessions())
    target_ids = {item['id'] for item in target_sessions}
    # Current replica IDs let children preserve parent links across each revision.
    replica_ids = {}
    skipped = 0
    for session in ordered:
        exported = source.export_session(session['id'])
        if exported.get('info', {}).get('id') != session['id'] or not isinstance(exported.get('messages'), list):
            raise RuntimeError('La exportación no es una sesión completa')
        listed_parent = session.get('parentID')
        exported_parent = exported['info'].get('parentID')
        listed_fork = (session.get('fork') or {}).get('sessionID')
        exported_fork = (exported['info'].get('fork') or {}).get('sessionID')
        if (listed_parent != exported_parent or listed_fork != exported_fork):
            raise RuntimeError('Las dependencias de la exportación no coinciden con el listado')
        source_hash = fingerprint(exported)
        key = record_key(origin, session['id'])
        entry = records.setdefault(key, {'revisions': [], 'divergences': []})
        # Accept the first task version's flat record without discarding its lineage.
        if 'revisions' not in entry:
            entry = {'revisions': [entry], 'divergences': []}
            records[key] = entry
        pending = entry.get('pending')
        if pending:
            if dry_run:
                skipped += 1
                continue
            if pending.get('destination') != destination.name or pending.get('source_id') != session['id']:
                raise RuntimeError('La procedencia pendiente no coincide con este destino')
            pending_id = pending.get('copy_id')
            if pending_id in target_ids:
                imported = destination.export_session(pending_id)
                if (imported.get('info', {}).get('id') != pending_id or
                        not relationships_match(imported.get('info', {}), pending.get('parent_copy'),
                                                pending.get('fork_copy')) or
                        fingerprint(imported.get('messages')) != pending.get('messages_hash') or
                        fingerprint(imported.get('info', {}).get('location', {}).get('directory')) !=
                        pending.get('destination_dir_hash')):
                    raise RuntimeError('No se pudo verificar una copia de importación pendiente')
            else:
                if (source_hash != pending.get('source_hash') or
                        fingerprint(exported['messages']) != pending.get('messages_hash')):
                    raise RuntimeError('Origen cambiado con una importación pendiente; se detiene para evitar duplicados')
                pending_destination_dir = map_location(session.get('location', {}).get('directory', ''), origin)
                if (not pending_destination_dir or
                        fingerprint(pending_destination_dir) != pending.get('destination_dir_hash')):
                    raise RuntimeError('La ubicación pendiente ya no puede verificarse')
                if any(parent and parent not in target_ids for parent in
                       (pending.get('parent_copy'), pending.get('fork_copy'))):
                    raise RuntimeError('Falta una dependencia de una importación pendiente')
                payload = remap_export(exported, pending_id, pending_destination_dir,
                                       pending.get('parent_copy'), pending.get('fork_copy'))
                if not relationships_match(payload.get('info', {}), pending.get('parent_copy'),
                                           pending.get('fork_copy')):
                    raise RuntimeError('La intención pendiente contiene dependencias inconsistentes')
                destination.import_session(payload, pending_destination_dir)
                imported = destination.export_session(pending_id)
                if (imported.get('info', {}).get('id') != pending_id or
                        not relationships_match(imported.get('info', {}), pending.get('parent_copy'),
                                                pending.get('fork_copy')) or
                        fingerprint(imported.get('messages')) != pending.get('messages_hash') or
                        fingerprint(imported.get('info', {}).get('location', {}).get('directory')) !=
                        pending['destination_dir_hash']):
                    raise RuntimeError('La copia recuperada no coincide con la intención guardada')
            entry['revisions'].append({
                'version': 1, 'origin': origin, 'source_id': session['id'],
                'source_hash': pending['source_hash'], 'copy_id': pending_id,
                'copy_hash': fingerprint(imported), 'destination': destination.name,
            })
            del entry['pending']
            target_ids.add(pending_id)
            persist()
        previous = entry['revisions'][-1] if entry['revisions'] else None
        destination_dir = map_location(session.get('location', {}).get('directory', ''), origin)
        if not destination_dir:
            skipped += 1
            continue
        parent_id = session.get('parentID')
        parent_copy = replica_ids.get(parent_id) if parent_id else None
        fork_id = (session.get('fork') or {}).get('sessionID')
        fork_copy = replica_ids.get(fork_id) if fork_id else None
        copy_id = copy_identity(origin, session['id'], exported, parent_copy, fork_copy)
        if previous and previous.get('copy_id') in target_ids:
            current_copy = destination.export_session(previous['copy_id'])
            current_copy_hash = fingerprint(current_copy)
            copy_changed = current_copy_hash != previous.get('copy_hash')
            if is_diverged(previous, source_hash, current_copy_hash):
                divergence_kind = 'both'
            elif copy_changed:
                divergence_kind = 'destination-only'
            else:
                divergence_kind = None
            if divergence_kind:
                divergence = {'kind': divergence_kind, 'source_hash': source_hash,
                              'copy_hash': current_copy_hash, 'previous_source_hash': previous['source_hash'],
                              'previous_copy_hash': previous['copy_hash']}
                if divergence not in entry['divergences']:
                    entry['divergences'].append(divergence)
            if is_diverged(previous, source_hash, current_copy_hash):
                skipped += 1
                continue
            if previous.get('source_hash') == source_hash and previous.get('copy_id') == copy_id:
                replica_ids[session['id']] = previous['copy_id']
                continue
        if parent_id and not parent_copy:
            skipped += 1
            continue
        if fork_id and not fork_copy:
            skipped += 1
            continue
        payload = remap_export(exported, copy_id, destination_dir, parent_copy, fork_copy)
        if copy_id in target_ids:
            # Recover an import that completed before the manifest could be committed.
            existing = destination.export_session(copy_id)
            if canonical_json(existing.get('messages')) != canonical_json(payload.get('messages')):
                skipped += 1
                continue
            if (existing.get('info', {}).get('id') != copy_id or
                    not relationships_match(existing.get('info', {}), payload['info'].get('parentID'),
                                            (payload['info'].get('fork') or {}).get('sessionID')) or
                    existing.get('info', {}).get('location', {}).get('directory') != destination_dir):
                skipped += 1
                continue
            if not dry_run:
                entry['revisions'].append({
                    'version': 1, 'origin': origin, 'source_id': session['id'],
                    'source_hash': source_hash, 'copy_id': copy_id,
                    'copy_hash': fingerprint(existing), 'destination': destination.name,
                })
                persist()
            replica_ids[session['id']] = copy_id
            continue
        if dry_run:
            replica_ids[session['id']] = copy_id
            continue
        if not relationships_match(payload.get('info', {}), parent_copy, fork_copy):
            raise RuntimeError('La intención de copia contiene dependencias inconsistentes')
        pending = {
            'source_id': session['id'], 'source_hash': source_hash,
            'messages_hash': fingerprint(exported['messages']), 'copy_id': copy_id,
            'destination': destination.name, 'destination_dir_hash': fingerprint(destination_dir),
            'parent_copy': parent_copy, 'fork_copy': fork_copy,
        }
        entry['pending'] = pending
        persist()
        destination.import_session(payload, destination_dir)
        imported = destination.export_session(copy_id)
        if (imported.get('info', {}).get('id') != copy_id or
                not relationships_match(imported.get('info', {}), payload['info'].get('parentID'),
                                        (payload['info'].get('fork') or {}).get('sessionID')) or
                fingerprint(imported.get('messages')) != pending['messages_hash'] or
                imported.get('info', {}).get('location', {}).get('directory') != destination_dir):
            raise RuntimeError('La copia importada no pudo verificarse')
        entry['revisions'].append({
            'version': 1, 'origin': origin, 'source_id': session['id'],
            'source_hash': source_hash, 'copy_id': copy_id,
            'copy_hash': fingerprint(imported), 'destination': destination.name,
        })
        del entry['pending']
        target_ids.add(copy_id)
        replica_ids[session['id']] = copy_id
        persist()
    return {'source': len(sessions), 'copies': len(replica_ids), 'skipped': skipped,
            'pending': sum(bool(item.get('pending')) for item in records.values()),
            'diverged': sum(len(item.get('divergences', [])) for item in records.values())}


def load_manifest(path):
    try:
        path = Path(path)
        data = json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return {'version': 1, 'records': {}}
    if data.get('version') != 1 or not isinstance(data.get('records'), dict):
        raise RuntimeError('El registro de procedencia no es válido')
    return data


def save_manifest(path, manifest):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)
    fd, temporary = tempfile.mkstemp(prefix='.session-sync-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as output:
            json.dump(manifest, output, ensure_ascii=False, sort_keys=True)
            output.write('\n')
            output.flush()
            os.fsync(output.fileno())
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
        directory_fd = os.open(path.parent, os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0))
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def command(args):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd='/mnt/c' if Path('/mnt/c').is_dir() else None)
    if result.returncode:
        raise RuntimeError('OpenCode o una utilidad necesaria ha fallado; no se muestran sus salidas por privacidad')
    return result.stdout


def get_source(service, path):
    url = urllib.parse.urlsplit(service['url'])
    if url.scheme != 'http' or url.hostname not in ('127.0.0.1', 'localhost', '::1') or url.username or url.password:
        raise RuntimeError('El servicio de origen debe ser HTTP local')
    token = base64.b64encode(('opencode:' + service['password']).encode()).decode()
    request = urllib.request.Request(service['url'].rstrip('/') + path, headers={'Authorization': 'Basic ' + token})
    with urllib.request.build_opener(NoRedirect).open(request, timeout=180) as response:
        return json.load(response)


def post_service(service, path, body):
    url = urllib.parse.urlsplit(service['url'])
    if url.scheme != 'http' or url.hostname not in ('127.0.0.1', 'localhost', '::1') or url.username or url.password:
        raise RuntimeError('El servicio local no es válido')
    token = base64.b64encode(('opencode:' + service['password']).encode()).decode()
    request = urllib.request.Request(service['url'].rstrip('/') + path,
        data=json.dumps(body, ensure_ascii=False).encode('utf-8'), method='POST',
        headers={'Authorization': 'Basic ' + token, 'Content-Type': 'application/json'})
    with urllib.request.build_opener(NoRedirect).open(request, timeout=180) as response:
        return json.load(response)


class WSLService:
    name = 'wsl'
    def __init__(self, service):
        self.service = service
    def request(self, path, body=None):
        if body is None:
            return get_source(self.service, path)
        return post_service(self.service, path, body)
    def list_sessions(self):
        return pages(self.request)
    def export_session(self, session_id):
        return self.request('/api/experimental/session/' + urllib.parse.quote(session_id, safe='') + '/export')['data']
    def import_session(self, payload, location):
        self.request('/api/experimental/session/import', {**payload, 'location': {'directory': location}})


class WindowsService:
    """Call the Windows-local service from Windows; WSL localhost is not shared."""
    name = 'windows'
    def request(self, path, body=None):
        path64 = base64.b64encode(path.encode('utf-8')).decode()
        method = 'POST' if body is not None else 'GET'
        payload_directory = None
        file64 = ''
        if body is not None:
            payload_directory = tempfile.TemporaryDirectory(prefix='opencode-session-sync-')
            payload_path = Path(payload_directory.name) / 'payload.json'
            payload_path.write_text(json.dumps(body, ensure_ascii=False), encoding='utf-8')
            os.chmod(payload_path, 0o600)
            windows_path = command(['wslpath', '-w', str(payload_path)]).decode().strip()
            file64 = base64.b64encode(windows_path.encode('utf-8')).decode()
        script = r'''
$ErrorActionPreference = 'Stop'
try {
  $service = Get-Content -Raw -LiteralPath (Join-Path $env:USERPROFILE '.local\state\opencode\service.json') | ConvertFrom-Json
  $base = [Uri]$service.url
  if ($base.Scheme -ne 'http' -or $base.Host -notin @('127.0.0.1','localhost','::1') -or $base.UserInfo) { exit 21 }
  $path = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('__PATH__'))
  $uri = $base.AbsoluteUri.TrimEnd('/') + $path
  $raw = 'opencode:' + [string]$service.password
  $auth = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($raw))
  $headers = @{ Authorization = 'Basic ' + $auth }
  if ('__METHOD__' -eq 'GET') {
    $response = Invoke-WebRequest -UseBasicParsing -MaximumRedirection 0 -Uri $uri -Headers $headers -TimeoutSec 180
  } else {
    $file = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('__FILE__'))
    $json = [IO.File]::ReadAllText($file, [Text.Encoding]::UTF8)
    $response = Invoke-WebRequest -UseBasicParsing -MaximumRedirection 0 -Uri $uri -Method Post -Headers $headers -ContentType 'application/json; charset=utf-8' -Body $json -TimeoutSec 180
  }
  [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes([string]$response.Content))
  exit 0
} catch { exit 22 }
'''.replace('__PATH__', path64).replace('__METHOD__', method).replace('__FILE__', file64)
        encoded = base64.b64encode(script.encode('utf-16le')).decode('ascii')
        executable = '/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe'
        try:
            result = subprocess.run([executable, '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if result.returncode:
                raise RuntimeError('No se pudo consultar el servicio Windows; salida oculta por privacidad')
            try:
                return json.loads(base64.b64decode(result.stdout.strip(), validate=True))
            except ValueError:
                raise RuntimeError('Respuesta incompleta del puente Windows')
        finally:
            if payload_directory:
                payload_directory.cleanup()
    def list_sessions(self):
        return pages(self.request)
    def export_session(self, session_id):
        return self.request('/api/experimental/session/' + urllib.parse.quote(session_id, safe='') + '/export')['data']
    def import_session(self, payload, location):
        self.request('/api/experimental/session/import', {**payload, 'location': {'directory': location}})


def mapped_directory(directory, origin, distro):
    """Return only a real path translated by WSL's own physical-path mapper."""
    if not isinstance(directory, str) or not directory or '\0' in directory:
        return None
    try:
        if origin == 'wsl':
            source = Path(directory)
            if not source.is_absolute() or not source.is_dir():
                return None
            real = source.resolve(strict=True)
            converted = command(['wslpath', '-w', str(real)]).decode().strip()
            unc_prefixes = ('\\\\wsl.localhost\\' + distro + '\\',
                            '\\\\wsl$\\' + distro + '\\')
            if converted.lower().startswith(tuple(prefix.lower() for prefix in unc_prefixes)):
                return converted
            if re.match(r'^[A-Za-z]:\\', converted):
                return converted
            return None
        if not (re.match(r'^[A-Za-z]:[\\/]', directory) or
                directory.lower().startswith('\\\\wsl.localhost\\') or
                directory.lower().startswith('\\\\wsl$\\')):
            return None
        if directory.lower().startswith(('\\\\wsl.localhost\\', '\\\\wsl$\\')):
            prefix = ('\\\\wsl.localhost\\' + distro + '\\', '\\\\wsl$\\' + distro + '\\')
            if not directory.lower().startswith(tuple(item.lower() for item in prefix)):
                return None
        converted = command(['wslpath', '-u', directory]).decode().strip()
        target = Path(converted)
        if not target.is_absolute() or not target.is_dir():
            return None
        real = target.resolve(strict=True)
        return str(real)
    except (OSError, RuntimeError, ValueError):
        return None


def pages(fetch):
    cursor = None
    seen = set()
    while True:
        path = '/api/session?limit=10'
        if cursor:
            path += '&cursor=' + urllib.parse.quote(cursor, safe='')
        result = fetch(path)
        if not isinstance(result.get('data'), list) or not isinstance(result.get('cursor'), dict):
            raise RuntimeError('Respuesta de listado incompleta')
        yield from result['data']
        cursor = result['cursor'].get('next')
        if not cursor:
            return
        if cursor in seen:
            raise RuntimeError('El listado repitió un cursor')
        seen.add(cursor)


def order_sessions(sessions):
    pending = {s['id']: s for s in sessions}
    ordered = []
    while pending:
        ready = [s for s in pending.values() if all(
            dependency not in pending for dependency in
            (s.get('parentID'), (s.get('fork') or {}).get('sessionID')) if dependency)]
        if not ready:
            raise RuntimeError('Hay una dependencia circular entre sesiones')
        for item in ready:
            ordered.append(item)
            del pending[item['id']]
    return ordered


def main():
    parser = argparse.ArgumentParser(description='Sincroniza copias versionadas de sesiones entre WSL y Windows.')
    parser.add_argument('--apply', action='store_true', help='crear copias nuevas; nunca sobrescribe sesiones')
    parser.add_argument('--direction', choices=('both', 'wsl-to-windows', 'windows-to-wsl'), default='both')
    parser.add_argument('--service-file', default=str(Path.home() / '.local/state/opencode/service.json'))
    parser.add_argument('--manifest', default=str(Path.home() / '.local/state/opencode/session-sync.json'))
    parser.add_argument('--distro', default=os.environ.get('WSL_DISTRO_NAME', 'Ubuntu'))
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9._-]+', args.distro):
        raise RuntimeError('Nombre de distribución no válido')
    manifest_path = Path(args.manifest)
    service = json.loads(Path(args.service_file).read_text(encoding='utf-8'))
    if not args.apply:
        print('Vista previa: no se crearán copias ni se guardará procedencia.')

    def run_directions(manifest):
        wsl, windows = WSLService(service), WindowsService()
        directions = [('wsl', wsl, windows), ('windows', windows, wsl)]
        if args.direction == 'wsl-to-windows':
            directions = directions[:1]
        elif args.direction == 'windows-to-wsl':
            directions = directions[1:]
        for origin, source, destination in directions:
            result = sync_sessions(source, destination, origin, manifest,
                lambda path, source_name: mapped_directory(path, source_name, args.distro),
                dry_run=not args.apply,
                persist_manifest=(lambda: save_manifest(manifest_path, manifest)) if args.apply else None)
            print(origin + ' → ' + destination.name + ': sesiones=', result['source'],
                  '| copias/versiones=', result['copies'], '| omitidas=', result['skipped'],
                  '| pendientes=', result['pending'], '| divergencias=', result['diverged'])
            if args.apply:
                save_manifest(manifest_path, manifest)

    if not args.apply:
        run_directions(load_manifest(manifest_path))
        return

    manifest_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(manifest_path.parent, 0o700)
    with open(str(manifest_path) + '.lock', 'a', encoding='utf-8') as lock:
        os.chmod(str(manifest_path) + '.lock', 0o600)
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        manifest = load_manifest(manifest_path)
        if manifest_path.exists():
            os.chmod(manifest_path, 0o600)
        run_directions(manifest)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('Sincronización detenida:', type(exc).__name__, file=sys.stderr)
        sys.exit(1)
