(() => {
  const worker = new Worker('./engine.js');
  let serial = 0, failed = false;
  const pending = new Map();
  const status = document.querySelector('.local');
  const message = '解谱引擎加载失败，请检查网络并刷新。';
  status.textContent = '正在加载解谱引擎…';
  worker.onerror = () => {
    failed = true;
    status.textContent = message;
    for(const {reject} of pending.values()) reject(Error(message));
    pending.clear();
  };
  worker.onmessage = ({data}) => {
    if (data.ready) {
      status.innerHTML = '<i></i>浏览器运行';
      return;
    }
    const job = pending.get(data.id);
    if (!job) return;
    pending.delete(data.id);
    if (data.error) job.reject(Error(data.error));
    else job.resolve(data.result);
  };
  window.browserSolve = payload => new Promise((resolve,reject)=>{
    if (failed) return reject(Error(message));
    const id=++serial;
    pending.set(id,{resolve,reject});
    worker.postMessage({id,payload});
  });
})();
