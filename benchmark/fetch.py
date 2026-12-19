"""Restore only the pinned public files used for this local benchmark."""
import csv
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

here = Path(__file__).resolve().parent
cache = Path(sys.argv[1] if len(sys.argv)>1 else 'cache').resolve()


def digest(src):
    return hashlib.sha256(src.read_bytes()).hexdigest()


def restore(row):
    name, url, expected = row['file'], row['url'], row['sha256']
    if expected == 'unavailable' or name == '78842IR.png':
        return True
    if Path(name).name != name or not url.startswith('https://'):
        raise ValueError('Invalid manifest entry '+name)
    dest = cache/name
    if dest.exists():
        if digest(dest) == expected:
            return True
        print('Checksum mismatch, existing file unchanged:', name, flush=True)
        return False
    time.sleep(.8)
    with tempfile.TemporaryDirectory(dir=cache) as temp:
        target = Path(temp)/name
        response = subprocess.run(['curl', '-fLsS', '--proto', '=https', '--max-time','35',
                                   '--retry','2', url, '-o',str(target)],capture_output=True)
        if response.returncode or not target.is_file():
            print('Download failed:', name, flush=True)
            return False
        if digest(target) != expected:
            print('Upstream content changed:', name, flush=True)
            return False
        target.replace(dest)
        return True


if __name__ == '__main__':
    cache.mkdir(parents=True,exist_ok=True)
    with (here/'manifest.csv').open(encoding='utf8') as fp, ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(restore, csv.DictReader(fp)))
    if not all(results):
        raise SystemExit('Some sources unavailable. Resolve the issues above and retry.')
    print('Reference files checked. Run evaluate.py to render the PDF pages and score spectra.')
