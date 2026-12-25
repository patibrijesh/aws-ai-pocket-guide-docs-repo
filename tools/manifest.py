#!/usr/bin/env python3
"""Bring manifest.json up to date after a file is edited here, so the app downloads it."""
import datetime, hashlib, json, pathlib, sys

root = pathlib.Path(__file__).resolve().parent.parent
manifest = json.loads((root / 'manifest.json').read_text())
now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

def read(path):
    content = path.read_bytes()
    try:
        return hashlib.sha256(content).hexdigest()[:16], json.loads(content)
    except ValueError as e:
        sys.exit(f'{path.relative_to(root)} is not valid JSON: {e}')

for name, info in manifest['units'].items():
    digest, data = read(root / f'{name}.json')
    manifest['units'][name] = {'hash': digest, 'checked': data['checked']}
for name, info in manifest['packs'].items():
    digest, _ = read(root / 'packs' / f'{name}.json')
    if digest != info['hash']:
        manifest['packs'][name] = {'hash': digest, 'updated': now}
(root / 'manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')
