"""Check recorded evidence before packaging. Human review is still required."""
import csv
import hashlib
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def inventory():
    return {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for folder in ('views','thumbs')
            for path in sorted((ROOT/'rhythmscape'/folder).iterdir()) if path.is_file()}

def issues(*, commercial=True):
    with (ROOT/'ASSETS.csv').open(encoding='utf8',newline='') as stream:
        records=list(csv.DictReader(stream))
    rows={r['file']:r for r in records}
    if len(rows)!=len(records):
        yield 'Duplicate asset records'
    for path,digest in inventory().items():
        row=rows.pop(path,{})
        if row.get('sha256')!=digest:
            yield 'New or changed asset: '+path
        elif commercial and (row.get('status')!='reviewed' or not all((row.get(k) or '').strip() for k in ('source','creator','license','evidence','attribution'))):
            yield 'Missing rights review: '+path
    for path in rows:
        yield 'Obsolete record: '+path
    if not commercial:
        return
    for name in ('LICENSE','NOTICE.md'):
        path=ROOT/'rhythmscape'/name
        if not path.is_file() or not path.read_text().strip():
            yield 'Missing '+name

if __name__=='__main__':
    errors=list(issues())
    for error in errors:print(error)
    print(len(errors),'open documentation checks')
    raise SystemExit(bool(errors))
