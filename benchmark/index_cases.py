"""Build the diagnostic viewer's index from the released CSV snapshots."""
import csv
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from patterns import LIBRARY


def rows(name):
    with (here/name).open(encoding='utf-8-sig') as source:
        return list(csv.DictReader(source))


def score(row):
    fields = {k: int(row[k]) for k in ('complete','rank','tie')}
    if row['ref']:
        fields.update({k:int(row[k]) for k in ('matched','found','ref')})
    return dict(fields, first=row['first'])


def build():
    manifest = {r['file']: r['url'] for r in rows('manifest.csv')}
    jpeg = {(r['cas'],r['kind']): r for r in rows('results-jpeg.csv')}
    library = {m['name'] for m in LIBRARY}
    records = rows('results.csv')
    assert len(records) == len(jpeg)
    cases = []
    for row in records:
        cas, kind = row['cas'], row['kind']
        files = [row['file']] if row['file'] else [r['file'] for r in records if r['file'] and r['cas']==cas]
        urls = [manifest[f.replace('-0.png','.pdf')] for f in files]
        cases.append(dict(score(row),split=row['split'],cas=cas,kind=kind,name=row['name'],detected=row['detected'],
                          known=row['name'] in library,files=files,urls=urls,jpeg=score(jpeg[cas,kind])))
    return cases


if __name__ == '__main__':
    (here/'cases.json').write_text(json.dumps(build(), ensure_ascii=False, indent=1),encoding='utf8')
