// Authentication stays in this tab. Only a click on Publish can update a Git reference.
let token;
const repo = 'https://api.github.com/repos/CJJJ0416/FA-RBPF_GSL.github.io';
export const loggedIn = () => Boolean(token);
export function logout() { token = undefined; }

export function login(origin) {
  const url = new URL('/auth', origin);
  url.search = new URLSearchParams({provider:'github',site_id:location.hostname,scope:'public_repo'});
  const popup = window.open(url, 'rbm-auth', 'width=720,height=760');
  if (!popup) throw Error('请允许此网站打开 GitHub 登录窗口。');
  return new Promise((resolve, reject) => {
    function finish(error) {
      clearInterval(timer);
      window.removeEventListener('message', receive);
      popup.close();
      if (error) reject(Error(error));
      else resolve();
    }
    function receive(event) {
      if (event.origin !== url.origin || event.source !== popup || typeof event.data !== 'string') return;
      if (event.data === 'authorizing:github') return popup.postMessage(event.data, url.origin);
      const prefix = 'authorization:github:success:';
      if (event.data.startsWith(prefix)) {
        try { token = JSON.parse(event.data.slice(prefix.length)).token; } catch { logout(); }
        return finish(token ? null : '授权失败，请重新登录。');
      }
      if (event.data.startsWith('authorization:github:error:')) finish('GitHub 授权失败，请检查账号和仓库权限。');
    }
    window.addEventListener('message', receive);
    const timer = setInterval(() => { if (popup.closed) finish('登录窗口已关闭。'); }, 800);
  });
}

async function github(path, method='GET', body=null, optional=false) {
  const response = await fetch(repo+path, {
    method, cache:'no-store', redirect:'error',
    headers:{Authorization:'Bearer '+token, Accept:'application/vnd.github+json', 'Content-Type':'application/json'},
    body:body && JSON.stringify(body)
  });
  if (response.status === 404 && optional) return null;
  if (response.status === 401) logout();
  if (!response.ok) throw Error(({
    401:'登录过期，请重新登录。',403:'当前账号没有仓库写权限或请求额度不足。',
    409:'网站有新版本，请先刷新。',422:'提交冲突或分支受保护，请刷新后检查。'
  })[response.status] || 'GitHub 请求失败（'+response.status+'），请检查网络和授权。');
  return response.json();
}

function encode(file) {
  return new Promise((resolve, reject) => {
    const read = new FileReader();
    read.onload = () => resolve(read.result.split(',')[1]);
    read.onerror = reject;
    read.readAsDataURL(file);
  });
}

export async function commit(local, entry, data, files) {
  const {path,sha} = entry;
  if (path !== "content/models/go2.json" && !/^content\/(news|individual|research)\/[a-z0-9-]+\.json$/.test(path)) throw Error('无效的内容路径');
  const assets = [];
  for (const f of files) {
    if (!/^[a-f0-9]{32}\.(jpg|jpeg|png|gif|webp|ply|mp4|webm|pdf|glb)$/.test(f.id)) throw Error('附件不受支持');
    if (f.file) assets.push({id:f.id,content:await encode(f.file)});
  }
  if (local) {
    const response = await fetch('/api/preview', {
      method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({path,sha,data,assets})
    });
    if (!response.ok) throw Error((await response.json()).error);
    return;
  }
  if (!token) throw Error('请先登录 GitHub。');
  // Compare the precise version the author opened, then update the branch without force.
  const head = await github('/commits/main');
  const current = await github('/contents/'+path+'?ref='+head.sha,'GET',null,true);
  if ((current?.sha || null) !== sha) throw Error('原文已有改动。请刷新工作台后重新打开最新版本。');
  const tree = [];
  for (const asset of assets) {
    const blob = await github('/git/blobs','POST',{encoding:'base64',content:asset.content});
    tree.push({path:'static/uploads/'+asset.id, mode:'100644',type:'blob',sha:blob.sha});
  }
  tree.push({path,mode:'100644',type:'blob',...(data ? {content:JSON.stringify(data,null,2)+'\n'} : {sha:null})});
  const result = await github('/git/trees','POST',{base_tree:head.commit.tree.sha,tree});
  const next = await github('/git/commits','POST',{message:(data?'更新网站内容 · ':'撤下网站内容 · ')+(path==='content/models/go2.json'?'Go2 整机模型':(data||entry.data).zh.title),tree:result.sha,parents:[head.sha]});
  await github('/git/refs/heads/main','PATCH',{sha:next.sha,force:false});
  return next.sha;
}

// IndexedDB keeps File objects intact, including pending attachments.
export function drafts(operation, value) {
  return new Promise((resolve,reject) => {
    const open = indexedDB.open('rbm-studio-'+new URL('.',location.href).pathname,1);
    open.onupgradeneeded = () => open.result.createObjectStore('drafts',{keyPath:'path'});
    open.onerror = () => reject(open.error);
    open.onsuccess = () => {
      const db = open.result;
      const tx = db.transaction('drafts','readwrite');
      const store = tx.objectStore('drafts');
      const request = operation === 'all' ? store.getAll() : operation === 'save' ? store.put(value) : store.delete(value);
      tx.oncomplete = () => { db.close(); resolve(request.result); };
      tx.onabort = () => { db.close(); reject(Error('浏览器未能保存草稿，请检查可用空间。')); };
    };
  });
}
