import base64
import fcntl
import gc
import importlib.util
import json
from types import SimpleNamespace
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import tempfile
import threading
import unittest
from unittest import mock
import weakref


SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'sync-sessions.py'
SPEC = importlib.util.spec_from_file_location('sync_sessions', SCRIPT)
SYNC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SYNC)


class SessionSyncTests(unittest.TestCase):
    def test_preview_reports_pending_without_import_or_manifest_changes(self):
        class Endpoint:
            name = 'isolated'
            def __init__(self, data):
                self.data, self.imports = data, 0
            def list_sessions(self):
                return [{'id': key, 'location': value['info']['location']} for key, value in self.data.items()]
            def export_session(self, key):
                return json.loads(json.dumps(self.data[key]))
            def import_session(self, data, location):
                self.imports += 1
                self.data[data['info']['id']] = data
        source_data = {'info': {'id': 'ses_source', 'location': {'directory': '/physical'}}, 'messages': ['same']}
        copy_id = SYNC.copy_identity('wsl', 'ses_source', source_data)
        manifest = {'version': 1, 'records': {'wsl:ses_source': {
            'revisions': [], 'divergences': [], 'pending': {
                'source_id': 'ses_source', 'source_hash': SYNC.fingerprint(source_data),
                'messages_hash': SYNC.fingerprint(source_data['messages']), 'copy_id': copy_id,
                'destination': 'isolated', 'destination_dir_hash': SYNC.fingerprint('/physical'),
                'parent_copy': None, 'fork_copy': None,
            }}}}
        before = json.dumps(manifest, sort_keys=True)
        source, destination, persist = Endpoint({'ses_source': source_data}), Endpoint({}), mock.Mock()
        result = SYNC.sync_sessions(source, destination, 'wsl', manifest, lambda path, origin: path,
                                    dry_run=True, persist_manifest=persist)
        self.assertEqual(result['pending'], 1)
        self.assertEqual(destination.imports, 0)
        self.assertEqual(json.dumps(manifest, sort_keys=True), before)
        persist.assert_not_called()

    def test_preview_reports_pending_even_when_origin_is_missing(self):
        class EmptyEndpoint:
            name = 'isolated'
            def list_sessions(self):
                return []
        manifest = {'version': 1, 'records': {'wsl:ses_gone': {
            'revisions': [], 'divergences': [],
            'pending': {'source_id': 'ses_gone', 'copy_id': 'ses_pending'},
        }}}
        before = json.dumps(manifest, sort_keys=True)
        result = SYNC.sync_sessions(EmptyEndpoint(), EmptyEndpoint(), 'wsl', manifest,
                                    lambda path, origin: None, dry_run=True)
        self.assertEqual(result['pending'], 1)
        self.assertEqual(json.dumps(manifest, sort_keys=True), before)

    def test_main_preview_does_not_create_lock_or_change_permissions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            root.chmod(0o755)
            service_file, manifest_file = root / 'service.json', root / 'manifest.json'
            service_file.write_text(json.dumps({'url': 'http://127.0.0.1:1', 'password': 'test'}))
            original = b'{"version":1,"records":{}}\n'
            manifest_file.write_bytes(original)
            manifest_file.chmod(0o644)
            class EmptyEndpoint:
                name = 'isolated'
                def list_sessions(self):
                    return []
            with mock.patch.object(SYNC.sys, 'argv', ['sync-sessions.py', '--service-file', str(service_file),
                                                      '--manifest', str(manifest_file), '--direction', 'wsl-to-windows']), \
                 mock.patch.object(SYNC, 'WSLService', return_value=EmptyEndpoint()), \
                 mock.patch.object(SYNC, 'WindowsService', return_value=EmptyEndpoint()):
                SYNC.main()
            self.assertFalse(Path(str(manifest_file) + '.lock').exists())
            self.assertEqual(manifest_file.read_bytes(), original)
            self.assertEqual(manifest_file.stat().st_mode & 0o777, 0o644)
            self.assertEqual(root.stat().st_mode & 0o777, 0o755)

    def test_export_parent_and_fork_must_match_list_metadata(self):
        class Endpoint:
            name = 'isolated'
            def __init__(self, listed, exported):
                self.listed, self.exported = listed, exported
            def list_sessions(self):
                return [self.listed]
            def export_session(self, key):
                return self.exported
            def import_session(self, data, location):
                raise AssertionError('mismatched relationship must fail before import')
        directory = {'directory': '/physical'}
        for relation, listed, exported in (
            ('parentID', 'ses_listed_parent', 'ses_exported_parent'),
            ('fork', 'ses_listed_fork', 'ses_exported_fork'),
        ):
            with self.subTest(relation=relation):
                listed_session = {'id': 'ses_child', 'location': directory}
                exported_info = {'id': 'ses_child', 'location': directory}
                if relation == 'parentID':
                    listed_session['parentID'] = listed
                    exported_info['parentID'] = exported
                else:
                    listed_session['fork'] = {'sessionID': listed}
                    exported_info['fork'] = {'sessionID': exported}
                source = Endpoint(listed_session, {'info': exported_info, 'messages': []})
                manifest = {'version': 1, 'records': {}}
                class EmptyDestination:
                    name = 'empty'
                    def list_sessions(self):
                        return []
                with self.assertRaisesRegex(RuntimeError, 'dependencias'):
                    SYNC.sync_sessions(source, EmptyDestination(), 'wsl', manifest,
                                       lambda path, origin: path, dry_run=False)
                self.assertEqual(manifest['records'], {})

    def test_import_result_must_preserve_parent_and_fork_relations(self):
        class Endpoint:
            name = 'isolated'
            def __init__(self, sessions=None, corrupt=None):
                self.data, self.corrupt = dict(sessions or {}), corrupt
            def list_sessions(self):
                return [{'id': key, 'parentID': value['info'].get('parentID'),
                         'fork': value['info'].get('fork'), 'location': value['info']['location']}
                        for key, value in self.data.items()]
            def export_session(self, key):
                return json.loads(json.dumps(self.data[key]))
            def import_session(self, payload, location):
                result = json.loads(json.dumps(payload))
                if result['info'].get('parentID') and self.corrupt == 'parentID':
                    result['info']['parentID'] = 'ses_wrong'
                if result['info'].get('fork') and self.corrupt == 'fork':
                    result['info']['fork']['sessionID'] = 'ses_wrong'
                self.data[result['info']['id']] = result
        directory = {'directory': '/physical'}
        roots = {
            'ses_parent': {'info': {'id': 'ses_parent', 'location': directory}, 'messages': []},
            'ses_fork': {'info': {'id': 'ses_fork', 'location': directory}, 'messages': []},
        }
        child = {'info': {'id': 'ses_child', 'parentID': 'ses_parent',
                          'fork': {'sessionID': 'ses_fork'}, 'location': directory}, 'messages': ['child']}
        for relation in ('parentID', 'fork'):
            with self.subTest(relation=relation):
                source = Endpoint({**roots, 'ses_child': child})
                destination, manifest = Endpoint(corrupt=relation), {'version': 1, 'records': {}}
                with self.assertRaisesRegex(RuntimeError, 'verificarse'):
                    SYNC.sync_sessions(source, destination, 'wsl', manifest,
                                       lambda path, origin: path, dry_run=False,
                                       persist_manifest=lambda: None)
                self.assertIn('pending', manifest['records']['wsl:ses_child'])
                self.assertNotIn('ses_child', destination.data)

    def test_pending_copy_must_match_recorded_parent_and_fork_intent(self):
        class Endpoint:
            name = 'isolated'
            def __init__(self, data):
                self.data = data
            def list_sessions(self):
                return [{'id': key, 'parentID': value['info'].get('parentID'),
                         'fork': value['info'].get('fork'), 'location': value['info']['location']}
                        for key, value in self.data.items()]
            def export_session(self, key):
                return json.loads(json.dumps(self.data[key]))
            def import_session(self, payload, location):
                raise AssertionError('existing pending copy must be checked, not re-imported')
        source_export = {'info': {'id': 'ses_child', 'parentID': 'ses_parent',
                                  'fork': {'sessionID': 'ses_fork'},
                                  'location': {'directory': '/physical'}}, 'messages': []}
        pending_id = SYNC.copy_identity('wsl', 'ses_child', source_export,
                                        'ses_parent_copy', 'ses_fork_copy')
        wrong_copy = {'info': {'id': pending_id, 'parentID': 'ses_wrong_parent',
                               'fork': {'sessionID': 'ses_wrong_fork'},
                               'location': {'directory': '/physical'}}, 'messages': []}
        source = Endpoint({'ses_child': source_export})
        destination = Endpoint({pending_id: wrong_copy})
        manifest = {'version': 1, 'records': {'wsl:ses_child': {
            'revisions': [], 'divergences': [], 'pending': {
                'source_id': 'ses_child', 'source_hash': SYNC.fingerprint(source_export),
                'messages_hash': SYNC.fingerprint([]), 'copy_id': pending_id,
                'destination': 'isolated', 'destination_dir_hash': SYNC.fingerprint('/physical'),
                'parent_copy': 'ses_parent_copy', 'fork_copy': 'ses_fork_copy',
            }}}}
        with self.assertRaisesRegex(RuntimeError, 'verificar'):
            SYNC.sync_sessions(source, destination, 'wsl', manifest,
                               lambda path, origin: path, dry_run=False)
        self.assertIn('pending', manifest['records']['wsl:ses_child'])

    def test_main_acquires_manifest_lock_before_reading_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            service_file = root / 'service.json'
            service_file.write_text(json.dumps({'url': 'http://127.0.0.1:1', 'password': 'test'}))
            manifest = root / 'manifest.json'
            observed = []
            real_load = SYNC.load_manifest
            def observe_load(path):
                with open(str(path) + '.lock', 'a') as probe:
                    try:
                        fcntl.flock(probe.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError:
                        observed.append(True)
                    else:
                        observed.append(False)
                        fcntl.flock(probe.fileno(), fcntl.LOCK_UN)
                return real_load(path)
            class EmptyEndpoint:
                name = 'isolated'
                def list_sessions(self):
                    return []
            with mock.patch.object(SYNC.sys, 'argv', ['sync-sessions.py', '--apply', '--service-file', str(service_file),
                                                      '--manifest', str(manifest), '--direction', 'wsl-to-windows']), \
                 mock.patch.object(SYNC, 'load_manifest', side_effect=observe_load), \
                 mock.patch.object(SYNC, 'WSLService', return_value=EmptyEndpoint()), \
                 mock.patch.object(SYNC, 'WindowsService', return_value=EmptyEndpoint()):
                SYNC.main()
            self.assertEqual(observed, [True])

    def test_main_persists_first_direction_before_starting_second(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            service_file, manifest_file = root / 'service.json', root / 'manifest.json'
            service_file.write_text(json.dumps({'url': 'http://127.0.0.1:1', 'password': 'test'}))
            events = []
            class Endpoint:
                name = 'isolated'
            def fake_sync(source, destination, origin, manifest, mapper, dry_run, persist_manifest):
                events.append('start:' + origin)
                if origin == 'wsl':
                    manifest['records']['wsl:ses_done'] = {'revisions': [], 'divergences': []}
                    persist_manifest()
                else:
                    self.assertIn('persist', events)
                events.append('end:' + origin)
                return {'source': 0, 'copies': 0, 'skipped': 0, 'pending': 0, 'diverged': 0}
            def save(path, manifest):
                events.append('persist')
            with mock.patch.object(SYNC.sys, 'argv', ['sync-sessions.py', '--apply',
                                                      '--service-file', str(service_file),
                                                      '--manifest', str(manifest_file)]), \
                 mock.patch.object(SYNC, 'WSLService', return_value=Endpoint()), \
                 mock.patch.object(SYNC, 'WindowsService', return_value=Endpoint()), \
                 mock.patch.object(SYNC, 'sync_sessions', side_effect=fake_sync), \
                 mock.patch.object(SYNC, 'save_manifest', side_effect=save):
                SYNC.main()
            self.assertEqual(events, ['start:wsl', 'persist', 'end:wsl', 'persist',
                                      'start:windows', 'end:windows', 'persist'])

    def test_pending_intent_is_durable_before_import_and_recovers_crash(self):
        class Endpoint:
            name = 'isolated'
            def __init__(self, data=None):
                self.data, self.imports, self.crash_after_write = dict(data or {}), 0, False
                self.before_import = None
            def list_sessions(self):
                return [{'id': key, 'location': value['info']['location']} for key, value in self.data.items()]
            def export_session(self, key):
                return json.loads(json.dumps(self.data[key]))
            def import_session(self, data, location):
                self.imports += 1
                self.before_import()
                self.data[data['info']['id']] = json.loads(json.dumps(data))
                if self.crash_after_write:
                    self.crash_after_write = False
                    raise RuntimeError('simulated lost import response')
        def export(text):
            return {'info': {'id': 'ses_source', 'location': {'directory': '/physical'}}, 'messages': [text]}
        source, destination = Endpoint({'ses_source': export('v1')}), Endpoint()
        manifest = {'version': 1, 'records': {}}
        state_dir = tempfile.TemporaryDirectory()
        self.addCleanup(state_dir.cleanup)
        manifest_file = Path(state_dir.name) / 'manifest.json'
        snapshots = []
        def persist():
            SYNC.save_manifest(manifest_file, manifest)
            snapshots.append(SYNC.load_manifest(manifest_file))
        destination.before_import = lambda: self.assertIn('pending', manifest['records']['wsl:ses_source'])
        destination.crash_after_write = True
        with self.assertRaises(RuntimeError):
            SYNC.sync_sessions(source, destination, 'wsl', manifest, lambda path, origin: path,
                               dry_run=False, persist_manifest=persist)
        self.assertTrue(snapshots)
        manifest = SYNC.load_manifest(manifest_file)
        self.assertTrue(snapshots[-1]['records']['wsl:ses_source']['pending'])
        self.assertNotIn('/physical', json.dumps(snapshots[-1]))
        reverse = SYNC.sync_sessions(destination, source, 'windows', manifest,
                                     lambda path, origin: path, dry_run=False)
        self.assertEqual(reverse['source'], 0)
        self.assertEqual(source.imports, 0)
        source.data['ses_source'] = export('v2')
        destination.before_import = lambda: self.assertIn('pending', manifest['records']['wsl:ses_source'])
        SYNC.sync_sessions(source, destination, 'wsl', manifest, lambda path, origin: path,
                           dry_run=False, persist_manifest=persist)
        self.assertEqual(destination.imports, 2)
        self.assertNotIn('pending', manifest['records']['wsl:ses_source'])
        self.assertEqual(len(manifest['records']['wsl:ses_source']['revisions']), 2)

    def test_unresolved_pending_intent_fails_closed_if_source_changed_before_import(self):
        class Endpoint:
            name = 'isolated'
            def __init__(self, data):
                self.data, self.imports = data, 0
            def list_sessions(self):
                return [{'id': key, 'location': value['info']['location']} for key, value in self.data.items()]
            def export_session(self, key):
                return json.loads(json.dumps(self.data[key]))
            def import_session(self, data, location):
                self.imports += 1
                self.data[data['info']['id']] = data
        def export(text):
            return {'info': {'id': 'ses_source', 'location': {'directory': '/physical'}}, 'messages': [text]}
        source, destination = Endpoint({'ses_source': export('v1')}), Endpoint({})
        manifest = {'version': 1, 'records': {}}
        def fail_after_write_ahead_log():
            raise RuntimeError('simulated stop before import')
        with self.assertRaises(RuntimeError):
            SYNC.sync_sessions(source, destination, 'wsl', manifest, lambda path, origin: path,
                               dry_run=False, persist_manifest=fail_after_write_ahead_log)
        source.data['ses_source'] = export('v2')
        with self.assertRaisesRegex(RuntimeError, 'Origen cambiado'):
            SYNC.sync_sessions(source, destination, 'wsl', manifest, lambda path, origin: path,
                               dry_run=False)
        self.assertEqual(destination.imports, 0)
        self.assertIn('pending', manifest['records']['wsl:ses_source'])

    def test_updated_parent_and_fork_force_a_new_unchanged_child_copy(self):
        class Endpoint:
            name = 'isolated'
            def __init__(self, data):
                self.data, self.imports = data, 0
            def list_sessions(self):
                return [{'id': key, 'parentID': value['info'].get('parentID'),
                         'fork': value['info'].get('fork'), 'location': value['info']['location']}
                        for key, value in self.data.items()]
            def export_session(self, key):
                return json.loads(json.dumps(self.data[key]))
            def import_session(self, data, location):
                self.imports += 1
                self.data[data['info']['id']] = json.loads(json.dumps(data))
        directory = '/physical'
        def session(session_id, text, parent=None, fork=None):
            info = {'id': session_id, 'location': {'directory': directory}}
            if parent:
                info['parentID'] = parent
            if fork:
                info['fork'] = {'sessionID': fork, 'boundary': {'messageID': 'msg_boundary'}}
            return {'info': info, 'messages': [text]}
        source = Endpoint({'ses_parent': session('ses_parent', 'p1'),
                           'ses_fork': session('ses_fork', 'f1'),
                           'ses_child': session('ses_child', 'child', 'ses_parent', 'ses_fork')})
        destination, manifest = Endpoint({}), {'version': 1, 'records': {}}
        mapper = lambda path, origin: path
        SYNC.sync_sessions(source, destination, 'wsl', manifest, mapper, dry_run=False)
        original_child_copy = manifest['records']['wsl:ses_child']['revisions'][-1]['copy_id']
        source.data['ses_parent'] = session('ses_parent', 'p2')
        source.data['ses_fork'] = session('ses_fork', 'f2')
        SYNC.sync_sessions(source, destination, 'wsl', manifest, mapper, dry_run=False)
        child_revisions = manifest['records']['wsl:ses_child']['revisions']
        self.assertEqual(len(child_revisions), 2)
        self.assertNotEqual(child_revisions[-1]['copy_id'], original_child_copy)
        new_child = destination.data[child_revisions[-1]['copy_id']]['info']
        self.assertEqual(new_child['parentID'], manifest['records']['wsl:ses_parent']['revisions'][-1]['copy_id'])
        self.assertEqual(new_child['fork']['sessionID'], manifest['records']['wsl:ses_fork']['revisions'][-1]['copy_id'])

    def test_exports_are_released_per_session_instead_of_accumulated(self):
        class Export(dict):
            pass
        class Endpoint:
            name = 'isolated'
            def __init__(self, side):
                self.side, self.refs, self.max_live = side, [], 0
                self.data = {f'ses_{index}': {'info': {'id': f'ses_{index}',
                             'location': {'directory': '/physical'}}, 'messages': [str(index)]}
                             for index in range(12)}
            def list_sessions(self):
                return [{'id': key, 'location': value['info']['location']} for key, value in self.data.items()]
            def export_session(self, key):
                gc.collect()
                self.max_live = max(self.max_live, sum(ref() is not None for ref in self.refs))
                result = Export(json.loads(json.dumps(self.data[key])))
                self.refs.append(weakref.ref(result))
                return result
            def import_session(self, data, location):
                self.data[data['info']['id']] = json.loads(json.dumps(data))
        source, destination = Endpoint('source'), Endpoint('destination')
        SYNC.sync_sessions(source, destination, 'wsl', {'version': 1, 'records': {}},
                           lambda path, origin: path, dry_run=False)
        self.assertLessEqual(source.max_live, 2)

    def test_sync_creates_revision_copies_and_is_idempotent(self):
        class Endpoint:
            name = 'isolated'
            def __init__(self, sessions=None):
                self.data = dict(sessions or {})
                self.imports = 0
            def list_sessions(self):
                return [{'id': key, 'parentID': val['info'].get('parentID'),
                         'location': val['info'].get('location')} for key, val in self.data.items()]
            def export_session(self, session_id):
                return json.loads(json.dumps(self.data[session_id]))
            def import_session(self, data, location):
                self.imports += 1
                # Model OpenCode's import-side metadata rewrites.
                stored = json.loads(json.dumps(data))
                stored['info']['location'] = {'directory': location}
                stored['info']['projectID'] = 'destination-project'
                self.data[stored['info']['id']] = stored
        def export(body):
            return {'info': {'id': 'ses_source', 'location': {'directory': '/tmp/physical-project'},
                             'projectID': 'source-project'}, 'messages': [{'body': body}]}
        source, destination = Endpoint({'ses_source': export('first')}), Endpoint()
        manifest = {'version': 1, 'records': {}}
        mapper = lambda path, origin: path if path == '/tmp/physical-project' else None
        SYNC.sync_sessions(source, destination, 'wsl', manifest, mapper, dry_run=False)
        first_id = next(iter(destination.data))
        self.assertNotEqual(first_id, 'ses_source')
        self.assertEqual(destination.imports, 1)
        SYNC.sync_sessions(source, destination, 'wsl', manifest, mapper, dry_run=False)
        self.assertEqual(destination.imports, 1)
        source.data['ses_source'] = export('updated')
        SYNC.sync_sessions(source, destination, 'wsl', manifest, mapper, dry_run=False)
        self.assertEqual(destination.imports, 2)
        self.assertEqual(len(destination.data), 2)
        self.assertNotEqual(next(key for key in destination.data if key != first_id), first_id)

    def test_divergent_source_and_copy_are_recorded_without_import(self):
        class Endpoint:
            name = 'isolated'
            def __init__(self, data):
                self.data, self.imports = data, 0
            def list_sessions(self):
                return [{'id': key, 'location': val['info']['location']} for key, val in self.data.items()]
            def export_session(self, key):
                return json.loads(json.dumps(self.data[key]))
            def import_session(self, data, location):
                self.imports += 1
                self.data[data['info']['id']] = data
        def export(content):
            return {'info': {'id': 'ses_src', 'location': {'directory': '/physical'}}, 'messages': [content]}
        source = Endpoint({'ses_src': export('v1')})
        destination = Endpoint({})
        manifest = {'version': 1, 'records': {}}
        mapper = lambda path, origin: path
        SYNC.sync_sessions(source, destination, 'wsl', manifest, mapper, dry_run=False)
        copy_id = next(iter(destination.data))
        destination.data[copy_id]['messages'] = ['edited on destination']
        source.data['ses_src'] = export('edited on source')
        before = destination.imports
        result = SYNC.sync_sessions(source, destination, 'wsl', manifest, mapper, dry_run=False)
        self.assertEqual(destination.imports, before)
        self.assertEqual(result['diverged'], 1)

    def test_parent_is_copied_before_child_without_replacing_source_ids(self):
        class Endpoint:
            name = 'isolated'
            def __init__(self, data):
                self.data = data
            def list_sessions(self):
                return [{'id': key, 'parentID': value['info'].get('parentID'),
                         'location': value['info']['location']} for key, value in self.data.items()]
            def export_session(self, key):
                return json.loads(json.dumps(self.data[key]))
            def import_session(self, data, location):
                self.data[data['info']['id']] = json.loads(json.dumps(data))
        directory = '/physical/project'
        parent = {'info': {'id': 'ses_parent', 'location': {'directory': directory}}, 'messages': []}
        child = {'info': {'id': 'ses_child', 'parentID': 'ses_parent',
                          'location': {'directory': directory}}, 'messages': ['child']}
        source = Endpoint({'ses_child': child, 'ses_parent': parent})
        destination = Endpoint({'ses_parent': json.loads(json.dumps(parent))})
        manifest = {'version': 1, 'records': {}}
        SYNC.sync_sessions(source, destination, 'wsl', manifest, lambda path, origin: path, dry_run=False)
        records = manifest['records']
        parent_copy = records['wsl:ses_parent']['revisions'][0]['copy_id']
        child_copy = records['wsl:ses_child']['revisions'][0]['copy_id']
        self.assertEqual(destination.data[child_copy]['info']['parentID'], parent_copy)
        self.assertEqual(destination.data['ses_parent']['info']['id'], 'ses_parent')

    def test_bidirectional_passes_do_not_echo_imported_copies(self):
        class Endpoint:
            def __init__(self, name, data):
                self.name, self.data, self.imports = name, data, 0
            def list_sessions(self):
                return [{'id': key, 'parentID': value['info'].get('parentID'),
                         'location': value['info']['location']} for key, value in self.data.items()]
            def export_session(self, key):
                return json.loads(json.dumps(self.data[key]))
            def import_session(self, data, location):
                self.imports += 1
                copy = json.loads(json.dumps(data))
                copy['info']['projectID'] = self.name + '-project'
                self.data[copy['info']['id']] = copy
        def session(session_id, text):
            return {'info': {'id': session_id, 'location': {'directory': '/same/physical/project'}},
                    'messages': [{'text': text}]}
        wsl = Endpoint('wsl', {'ses_linux': session('ses_linux', 'linux')})
        windows = Endpoint('windows', {'ses_win': session('ses_win', 'windows')})
        manifest = {'version': 1, 'records': {}}
        mapper = lambda path, origin: path
        SYNC.sync_sessions(wsl, windows, 'wsl', manifest, mapper, dry_run=False)
        SYNC.sync_sessions(windows, wsl, 'windows', manifest, mapper, dry_run=False)
        SYNC.sync_sessions(wsl, windows, 'wsl', manifest, mapper, dry_run=False)
        SYNC.sync_sessions(windows, wsl, 'windows', manifest, mapper, dry_run=False)
        self.assertEqual(windows.imports, 1)
        self.assertEqual(wsl.imports, 1)
        self.assertEqual(len(windows.data), 2)
        self.assertEqual(len(wsl.data), 2)

    def test_copy_identity_changes_with_export_and_never_reuses_original_id(self):
        exported = {'info': {'id': 'ses_original'}, 'messages': []}
        first = SYNC.copy_identity('wsl', 'ses_original', exported)
        self.assertNotEqual(first, 'ses_original')
        self.assertEqual(first, SYNC.copy_identity('wsl', 'ses_original', exported))
        updated = {'info': {'id': 'ses_original'}, 'messages': [{'id': 'msg_1'}]}
        self.assertNotEqual(first, SYNC.copy_identity('wsl', 'ses_original', updated))

    def test_manifest_detects_corruption_without_storing_conversation_content(self):
        exported = {'info': {'id': 'ses_original'}, 'messages': [{'text': 'private conversation'}]}
        imported = {'info': {'id': 'ses_copy', 'location': {'directory': '/copy'}}, 'messages': exported['messages']}
        record = SYNC.provenance_record('wsl', exported, 'ses_copy', imported)
        encoded = json.dumps(record)
        self.assertNotIn('private conversation', encoded)
        self.assertEqual(record['source_hash'], SYNC.fingerprint(exported))
        self.assertNotEqual(record['source_hash'], record['copy_hash'])
        self.assertTrue(SYNC.is_diverged(record, 'different-source', 'different-copy'))
        self.assertFalse(SYNC.is_diverged(record, 'different-source', record['copy_hash']))

    def test_manifest_is_atomic_private_and_persistent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'state' / 'manifest.json'
            manifest = {'version': 1, 'records': {'wsl:ses_x': {'revisions': [], 'divergences': []}}}
            SYNC.save_manifest(path, manifest)
            self.assertEqual(SYNC.load_manifest(path), manifest)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)

    def test_location_mapping_accepts_only_verified_wsl_unc_or_wslpath_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            real = Path(tmp).resolve()
            unc = '\\\\wsl.localhost\\Ubuntu' + str(real).replace('/', '\\')
            with mock.patch.object(SYNC, 'command', return_value=unc.encode()):
                self.assertEqual(SYNC.mapped_directory(str(real), 'wsl', 'Ubuntu'), unc)
            with mock.patch.object(SYNC, 'command', return_value=str(real).encode()):
                self.assertEqual(SYNC.mapped_directory('\\\\wsl.localhost\\Ubuntu' + str(real).replace('/', '\\'),
                                                       'windows', 'Ubuntu'), str(real))
                self.assertIsNone(SYNC.mapped_directory('\\\\wsl.localhost\\OtherDistro\\tmp', 'windows', 'Ubuntu'))
            with mock.patch.object(SYNC, 'command', return_value=str(real).encode()) as wslpath:
                self.assertEqual(SYNC.mapped_directory('D:\\projects\\demo', 'windows', 'Ubuntu'), str(real))
                self.assertEqual(wslpath.call_args.args[0][:2], ['wslpath', '-u'])

    def test_recovers_copy_created_before_manifest_write(self):
        class Endpoint:
            name = 'isolated'
            def __init__(self, data):
                self.data, self.imports = data, 0
            def list_sessions(self):
                return [{'id': key, 'location': val['info']['location']} for key, val in self.data.items()]
            def export_session(self, key):
                return json.loads(json.dumps(self.data[key]))
            def import_session(self, data, location):
                self.imports += 1
                self.data[data['info']['id']] = data
        source_data = {'info': {'id': 'ses_source', 'location': {'directory': '/physical'}}, 'messages': ['same']}
        copy_id = SYNC.copy_identity('wsl', 'ses_source', source_data)
        recovered = json.loads(json.dumps(source_data))
        recovered['info']['id'] = copy_id
        destination = Endpoint({copy_id: recovered})
        source = Endpoint({'ses_source': source_data})
        manifest = {'version': 1, 'records': {}}
        SYNC.sync_sessions(source, destination, 'wsl', manifest, lambda path, origin: path, dry_run=False)
        self.assertEqual(destination.imports, 0)
        self.assertEqual(manifest['records']['wsl:ses_source']['revisions'][0]['copy_id'], copy_id)

    def test_local_api_round_trip_keeps_large_export_and_imports_new_id_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / 'project'
            project.mkdir()
            state = {'ses_source': {'info': {'id': 'ses_source', 'location': {'directory': str(project)},
                                              'projectID': 'source'},
                                    'messages': [{'text': 'private ' + ('z' * 300_000)}]}}
            imported = []
            class Handler(BaseHTTPRequestHandler):
                def do_GET(self):
                    if '/export' in self.path:
                        session_id = self.path.split('/')[-2]
                        payload = {'data': state[session_id]}
                    else:
                        payload = {'data': [{'id': key, **{k: v for k, v in value['info'].items()
                                   if k in ('parentID', 'location')}} for key, value in state.items()], 'cursor': {}}
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(json.dumps(payload).encode())
                def do_POST(self):
                    body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                    imported.append(body)
                    payload = {key: value for key, value in body.items() if key != 'location'}
                    payload['info']['location'] = body['location']
                    payload['info']['projectID'] = 'rewritten-by-import'
                    state[payload['info']['id']] = payload
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(json.dumps({'data': payload['info']}).encode())
                def log_message(self, *args):
                    pass
            server = HTTPServer(('127.0.0.1', 0), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            endpoint = SYNC.WSLService({'url': 'http://127.0.0.1:%d' % server.server_port, 'password': 'test-only'})
            manifest = {'version': 1, 'records': {}}
            mapper = lambda path, origin: path if path == str(project) else None
            SYNC.sync_sessions(endpoint, endpoint, 'wsl', manifest, mapper, dry_run=False)
            self.assertEqual(len(imported), 1)
            copied_id = imported[0]['info']['id']
            self.assertNotEqual(copied_id, 'ses_source')
            self.assertEqual(len(state[copied_id]['messages'][0]['text']), 300_008)
            SYNC.sync_sessions(endpoint, endpoint, 'wsl', manifest, mapper, dry_run=False)
            self.assertEqual(len(imported), 1)
            self.assertNotEqual(manifest['records']['wsl:ses_source']['revisions'][0]['source_hash'],
                                manifest['records']['wsl:ses_source']['revisions'][0]['copy_hash'])

    def test_windows_bridge_streams_large_post_through_private_temp_file(self):
        payload = {'info': {'id': 'ses_new'}, 'messages': [{'text': 'private ' + ('x' * 300_000)}]}
        request_script = {}
        def fake_run(args, **kwargs):
            encoded_command = args[-1]
            script = base64.b64decode(encoded_command).decode('utf-16le')
            request_script['script'] = script
            # The payload remains in a private temp dir, not in the command line.
            request_script['temp_path'] = next(Path('/tmp').glob('opencode-session-sync-*/payload.json'))
            self.assertTrue(request_script['temp_path'].exists())
            self.assertEqual(json.loads(request_script['temp_path'].read_text(encoding='utf-8')), payload)
            self.assertLess(len(encoded_command), 32_767)
            return SimpleNamespace(returncode=0, stdout=base64.b64encode(b'{"data":true}'), stderr=b'')
        with mock.patch.object(SYNC, 'command', return_value=b'\\\\wsl.localhost\\Ubuntu\\tmp\\payload.json'), \
             mock.patch.object(SYNC.subprocess, 'run', side_effect=fake_run):
            result = SYNC.WindowsService().request('/api/experimental/session/import', payload)
        self.assertEqual(result, {'data': True})
        self.assertFalse(request_script['temp_path'].exists())
        self.assertNotIn(payload['messages'][0]['text'], request_script['script'])


if __name__ == '__main__':
    unittest.main()
