"""Write each admitted instance's answer position into the manifest as pinned_position (added 2026-11-12).

family_engine gives an instance its target answer position from its index within its family in manifest order, so
removing an instance (a retirement, a withdrawn structure) shifted the answer letter of every later instance of the
same family, including published ones: retiring MNI071 / MNI077 reordered the options of 27 admitted
kinematic_extinction questions. A pinned instance keeps the position it was admitted with.

  python tools/pin_positions.py --run runs/family-pilot-v58 --dry-run
  python tools/pin_positions.py --run runs/family-pilot-v58 --write

Pins come from the run's private-answers.json (target_position as built). Only instances of that run that are still in
the manifest are pinned; an existing pin that disagrees with the run is an error, never overwritten.
"""
import argparse
import json
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'templates/family-manifest.json'


def pins_from_run(run):
    rows = json.loads((Path(run) / 'private-answers.json').read_text(encoding='utf-8'))
    out = {}
    for r in rows:
        pos = r.get('target_position')
        if pos is None:
            raise SystemExit('answer record without target_position: %s' % r.get('id'))
        out[r['id']] = int(pos)
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--dry-run', action='store_true')
    g.add_argument('--write', action='store_true')
    a = p.parse_args()
    run = Path(a.run) if Path(a.run).is_absolute() else ROOT / a.run
    pins = pins_from_run(run)
    raw = MANIFEST.read_bytes()
    manifest = json.loads(raw.decode('utf-8'), object_pairs_hook=OrderedDict)
    added = kept = 0
    for item in manifest['items']:
        if item['id'] not in pins:
            continue
        if 'pinned_position' in item:
            if item['pinned_position'] != pins[item['id']]:
                raise SystemExit('Pin disagrees with the run for %s: %s vs %s' % (item['id'], item['pinned_position'], pins[item['id']]))
            kept += 1
        else:
            item['pinned_position'] = pins[item['id']]
            added += 1
    print('run %s: %d instances; manifest pins added %d, already pinned %d' % (run.name, len(pins), added, kept))
    if a.write and added:
        MANIFEST.write_bytes((json.dumps(manifest, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
        print('written', MANIFEST.relative_to(ROOT).as_posix())


if __name__ == '__main__':
    main()
