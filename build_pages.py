"""Build a standalone browser version in dist/ for GitHub Pages."""
from pathlib import Path
import base64, hashlib, io, shutil, sys, tarfile, urllib.request, zipfile

root = Path(__file__).resolve().parent
dest = root/'dist'
runtime = dest/'runtime'
runtime.mkdir(exist_ok=True,parents=True)
url = 'https://registry.npmjs.org/pyodide/-/pyodide-0.27.7.tgz'
archive = Path(sys.argv[1]).read_bytes() if len(sys.argv)>1 else urllib.request.urlopen(url,timeout=90).read()
if base64.b64encode(hashlib.sha512(archive).digest()).decode() != 'RUSVJlhQdfWfgO9hVHCiXoG+nVZQRS5D9FzgpLJ/VcgGBLSAKoPL8kTiOikxbHQm1kRISeWUBdulEgO26qpSRA==':
    raise ValueError('Pyodide package checksum mismatch')
with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as src:
    for name in ['pyodide.js','pyodide.asm.js','pyodide.asm.wasm','pyodide-lock.json','python_stdlib.zip','package.json']:
        (runtime/name).write_bytes(src.extractfile('package/'+name).read())
for folder in ['static','web']:
    for path in (root/folder).iterdir():
        if path.suffix in {'.svg','.css','.js','.html','.txt'}:
            shutil.copyfile(path,dest/path.name)
with zipfile.ZipFile(dest/'core.zip','w') as z:
    for mod in ['solver','analysis_core','chem','diagnostics','generate','haloether','patterns','verify_manual']:
        z.write(root/(mod+'.py'),mod+'.py')
shutil.copyfile(root/'benchmark/cases.json',dest/'cases.json')
index = dest/'index.html'
index.write_text(index.read_text().replace('<script defer src="app.js">','<script defer src="browser.js"></script>\n    <script defer src="app.js">'))
(dest/'.nojekyll').touch()
shutil.copyfile(root/'LICENSE',dest/'LICENSE')
