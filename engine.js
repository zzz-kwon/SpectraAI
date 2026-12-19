importScripts('./runtime/pyodide.js');
const engine = (async () => {
  const py = await loadPyodide({indexURL:new URL('./runtime/',self.location.href).href});
  const response = await fetch('./core.zip');
  if (!response.ok) throw Error('Missing core');
  py.unpackArchive(await response.arrayBuffer(),'zip');
  py.runPython(`
import json
from solver import solve
def analyze_json(source):
    try:
        return json.dumps(dict(result=solve(json.loads(source))),allow_nan=False)
    except (ValueError,ArithmeticError) as e:
        return json.dumps(dict(error=str(e)))
`);
  self.postMessage({ready:true});
  return py.globals.get('analyze_json');
})();
self.onmessage = async ({data:{id,payload}}) => {
  try {
    const run = await engine;
    self.postMessage({id,...JSON.parse(run(JSON.stringify(payload)))});
  } catch(e) {
    console.error(e);
    self.postMessage({id,error:'解谱失败，请刷新网页或检查输入。'});
  }
};
