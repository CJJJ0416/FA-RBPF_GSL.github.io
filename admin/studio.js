import {login, logout, loggedIn, commit, drafts} from './backend.js';
import {story, escapeText as esc} from './story.js';

const $ = selector => document.querySelector(selector);
const form = $('#editor'), fields = form.elements;
const value = name => fields.namedItem(name).value.trim();
const kinds = {
  progress:['研究进展','Research update','progress'],simulation:['仿真实验','Simulation','progress'],
  hardware:['实机实验','Hardware test','progress'],integration:['系统集成','Integration','progress'],
  model:['三维模型','3D model','progress'],field:['实地调研','Field research','outreach'],
  exchange:['学术交流','Academic exchange','outreach'],milestone:['项目里程碑','Milestone','progress'],
  meeting:['组会安排','Team meeting','coordination'],pqa:['PQA','PQA','coordination'],document:['项目资料','Document','coordination']
};
const experiment = kind => ['simulation','hardware','integration','model'].includes(kind);
const uid = () => crypto.randomUUID().replaceAll('-','');
const today = () => new Date(Date.now()-new Date().getTimezoneOffset()*60000).toISOString().slice(0,10);
const assetURL = file => '../static/uploads/'+file.id;
const pathOf = entry => '../output/group-meeting/'+entry.path.slice(8,-5)+'.html';
const viewURL = entry => entry.data.zh.link ? new URL(entry.data.zh.link,new URL(pathOf(entry),location.href)).href : pathOf(entry);
const image = file => /\.(png|jpe?g|gif|webp)$/.test(file.id);
let catalog, saved=[], tab='all', entry, files=[], currentDraft, dirty=false;
let urls = [];
function objectURL(file) {
  if (!file.file) return assetURL(file);
  const url=URL.createObjectURL(file.file);
  urls.push(url);
  return url;
}
function clearURLs() { urls.forEach(url=>URL.revokeObjectURL(url)); urls=[]; }
function message(text='',error=false) {
  $('#status').textContent=text;
  $('#status').hidden=!text;
  $('#status').classList.toggle('error',error);
}
window.addEventListener('unhandledrejection',e=>message(e.reason.message||'操作失败，请重试。',true));
window.addEventListener('beforeunload',event=>{ if (dirty) {event.preventDefault();event.returnValue='';} });
function mode() {
  $('#mode').textContent = catalog.local ? '本机预览 · 不会同步到线上' : loggedIn() ? 'GitHub 已登录' : '浏览与草稿模式';
  $('#advanced').hidden = !catalog.oauth || catalog.local;
  $('#auth').hidden = catalog.local || !catalog.oauth;
  $('#auth').textContent = loggedIn() ? '退出登录' : '登录 GitHub';
  $('#publish').textContent = catalog.local ? '发布到本机' : '发布到网站';
  $('#hint').textContent = catalog.local ? '仅更新本机预览，线上网站保持不变。' : '发布后将提交至公开仓库，构建完成后上线。';
}
$('#auth').onclick = async () => {
  if (loggedIn()) logout();
  else await login(catalog.oauth);
  mode(); message();
};

function render() {
  for (const button of document.querySelectorAll('[data-tab]')) button.setAttribute('aria-pressed',button.dataset.tab === tab);
  const q = $('#filter').value.trim().toLowerCase();
  const rows = $('#rows');
  rows.replaceChildren();
  let count=0;
  for (const item of [...saved,...catalog.entries]) {
    const draft = !!item.form;
    const data = item.data;
    const title = (draft ? item.form.title : data.zh.title) || '未命名草稿';
    const kind = draft ? item.form.kind : data.kind;
    const group = item.path.split('/')[1];
    const matches = {all:true,draft,news:group==='news',individual:group==='individual',experiments:experiment(kind),
      resources:kinds[kind]?.[2]==='coordination',research:group==='research'||kind==='field'};
    if (tab==='media') {
      if (draft) continue;
      const media = (data.files||[]).map(f=>[f.name,assetURL(f)]);
      for (const block of data.zh.blocks||[]) {
        if (block.type==='html') {
          const template=document.createElement('template');
          template.innerHTML=block.html;
          for (const el of template.content.querySelectorAll('img[src],video[src],source[src],a[href$=".pdf"]')) {
            const src=el.getAttribute('src')||el.getAttribute('href');
            if (src && src.startsWith('../')) media.push([el.alt||src.split('/').pop(),new URL(src,new URL(pathOf(item),location.href)).href]);
          }
        }
        for (const f of block.items||[]) media.push([f.title,new URL(f.image,new URL(pathOf(item),location.href)).href]);
      }
      for (const [name,src] of media) {
        if (!(title+name).toLowerCase().includes(q) || !/^https?:/.test(new URL(src,location.href).protocol)) continue;
        const row = document.createElement('div');
        row.className='row';
        row.innerHTML='<div><strong>'+esc(name)+'</strong><small>'+esc(title)+'</small></div><a target="_blank" rel="noopener" href="'+esc(src)+'">打开 ↗</a>';
        rows.append(row); count++;
      }
      continue;
    }
    if (!matches[tab] || !title.toLowerCase().includes(q)) continue;
    count++;
    const label = group==='individual'?'研究方向':group==='research'?'实地调研':kinds[kind]?.[0]||data.zh.label;
    const row=document.createElement('div');
    row.className='row';
    const status = draft ? '草稿' : catalog.local ? '本机' : '已发布';
    row.innerHTML='<div><strong>'+esc(title)+'</strong><small>'+esc([status,label,draft?item.form.date:data.date].filter(Boolean).join('　/　'))+'</small></div>';
    if (draft) {
      const discard = document.createElement('button');
      discard.className='danger'; discard.textContent='删除草稿';
      discard.onclick=async()=>{if(confirm('确定删除当前浏览器中的这份草稿？')) {await drafts('delete',item.path);await desk();}};
      row.append(discard);
    } else {
      const link=document.createElement('a');
      link.textContent='查看 ↗';link.href=viewURL(item);link.target='_blank';link.rel='noopener';row.append(link);
    }
    const edit=document.createElement('button');
    edit.className='button';edit.textContent=draft?'继续编辑':'编辑';
    edit.onclick=()=>compose(item);
    row.append(edit); rows.append(row);
  }
  $('#count').textContent=$('[data-tab="'+tab+'"]').textContent+' · '+count;
  if (!count) rows.textContent='暂无内容';
}
async function desk() {
  clearURLs(); dirty=false; saved=await drafts('all');
  $('#desk').hidden=false; $('#composer').hidden=true;
  render();window.scrollTo(0,0);
}
for (const button of document.querySelectorAll('[data-tab]')) button.onclick=()=>{tab=button.dataset.tab;$('#filter').value='';render();};
$('#filter').oninput=render;
$('#back').onclick=()=>{if (!dirty || confirm('放弃尚未保存的修改？')) {message();desk();}};
function placement() {
  fields.featured.disabled=!experiment(value('kind'));
  if (fields.featured.disabled) fields.featured.checked=false;
}
function compose(item,kind='progress') {
  message(); form.reset();clearURLs();
  if (!item) {
    const slug='post-'+today().replaceAll('-','')+'-'+uid().slice(0,12);
    item={path:'content/news/'+slug+'.json',sha:null,data:{slug,studio:true,zh:{},en:{}}};
  }
  currentDraft=item.form;
  entry={path:item.path,sha:item.sha,data:item.data};
  const d=entry.data;
  const news=entry.path.startsWith('content/news/');
  const defaults={owner:d.owner,title:d.zh.title,summary:d.zh.summary,body:d.zh.text,kind:d.kind||kind,date:d.date||today(),
    english:d.fallback?'':d.en.title,abstract:d.fallback?'':d.en.summary,translation:d.fallback?'':d.en.text,
    recent:d.recent!==false,pinned:d.pinned,featured:d.featured};
  const values=currentDraft||defaults;
  for (const key of Object.keys(defaults)) {
    const control=fields.namedItem(key);
    if (control.type==='checkbox') control.checked=!!values[key];
    else control.value=values[key]||'';
  }
  for (const box of form.querySelectorAll('[name=topic]')) box.checked=(values.topics||d.topics||[]).includes(box.value);
  files=structuredClone(item.files||d.files||[]);
  $('#heading').textContent=item.sha?'编辑内容':'新建内容';
  $('#placement').hidden=!news;
  $('#owner-field').hidden=!entry.path.startsWith('content/individual/');
  fields.date.disabled=!news;
  $('#detail').hidden=!!d.zh.link;
  $('#preserve').hidden=!!d.studio;
  $('#withdraw').hidden=!item.sha||!d.studio;
  fields.kind.disabled=!d.studio;
  placement();uploads();
  $('#desk').hidden=true;$('#composer').hidden=false;
  dirty=false;window.scrollTo(0,0);
}
fields.kind.onchange=placement;
form.oninput=()=>{dirty=true;};
for (const button of document.querySelectorAll('[data-add]')) button.onclick=()=>compose(null,button.dataset.add);
for (const button of document.querySelectorAll('[data-format]')) button.onclick=()=>{
  const field=fields.body;
  const selected=field.value.slice(field.selectionStart,field.selectionEnd)||'文字';
  const type=button.dataset.format;
  let insert={heading:'\n## '+selected,bold:'**'+selected+'**',list:'\n- '+selected.replaceAll('\n','\n- ')}[type];
  if (type==='link') {
    const url=prompt('请输入链接地址','https://');
    if (!url) return;
    if (!/^https?:\/\/[^\s)]+$/.test(url)) return message('请填写 http 或 https 开头的完整链接。',true);
    insert='['+selected+']('+url+')';
  }
  field.setRangeText(insert,field.selectionStart,field.selectionEnd,'select');field.focus();dirty=true;
};
function uploads() {
  clearURLs();$('#uploads').replaceChildren();
  for (const f of files) {
    const row=document.createElement('div');row.className='row';
    if (image(f)) {
      const img=document.createElement('img');img.src=objectURL(f);img.alt='';row.append(img);
      const cover=document.createElement('button');cover.type='button';cover.className='button';
      cover.textContent=f.cover?'已选封面':'设为封面';
      cover.onclick=()=>{for (const other of files) other.cover=other===f;dirty=true;uploads();};row.append(cover);
    }
    const info=document.createElement('div');
    info.innerHTML='<small>'+esc(f.name)+'</small><input placeholder="说明（选填）" aria-label="文件说明">';
    const input=info.querySelector('input');input.value=f.caption||'';input.oninput=()=>{f.caption=input.value;};
    const remove=document.createElement('button');remove.type='button';remove.textContent='移除';remove.className='danger';
    remove.onclick=()=>{files=files.filter(other=>other!==f);dirty=true;uploads();};
    row.append(info,remove);$('#uploads').append(row);
  }
}
async function addFiles(list) {
  message();
  let size=files.reduce((sum,f)=>sum+(f.file?.size||0),0);
  const incoming=[];
  for (const file of list) {
    const ext=file.name.split('.').pop().toLowerCase();
    if (!/^(jpg|jpeg|png|gif|webp|pdf|glb|mp4|webm)$/.test(ext)||!file.size) throw Error('不支持该附件或文件为空。');
    size+=file.size;
    if (size>50*1024*1024) throw Error('此次上传超过 50 MB，请先压缩或分次上传。');
    const data=new Uint8Array(await file.slice(0,12).arrayBuffer());
    const magic=String.fromCharCode(...data);
    const checks={pdf:magic.startsWith('%PDF-'),glb:magic.startsWith('glTF'),png:magic.startsWith('\x89PNG'),gif:magic.startsWith('GIF8'),
      webp:magic.slice(8)==='WEBP',mp4:magic.slice(4,8)==='ftyp',webm:magic.startsWith('\x1a\x45\xdf\xa3'),jpg:data[0]===255&&data[1]===216};
    if (!checks[ext==='jpeg'?'jpg':ext]) throw Error(file.name+' 的格式与扩展名不符。');
    incoming.push({file,id:uid()+'.'+ext,name:file.name});
  }
  files.push(...incoming);dirty=true;uploads();
}
$('#files').onchange=e=>{const list=[...e.target.files];e.target.value='';addFiles(list);};
$('#drop').ondragover=e=>e.preventDefault();
$('#drop').ondrop=e=>{e.preventDefault();addFiles([...e.dataTransfer.files]);};

function readForm() {
  const data=Object.fromEntries(new FormData(form));
  for (const flag of ['pinned','recent','featured']) data[flag]=fields[flag].checked;
  data.topics=new FormData(form).getAll('topic');
  data.kind=value('kind');
  return data;
}
async function save() {
  await drafts('save',{...entry,form:readForm(),files});
  dirty=false;
}
$('#draft').onclick=async()=>{await save();message('已保存到此浏览器的草稿箱。');};
$('#peek').onclick=()=>{
  const article=$('#preview article');
  article.innerHTML='<h1>'+esc(value('title')||'未命名')+'</h1><p class="lead">'+esc(value('summary'))+'</p>';
  if (entry.sha && !entry.data.studio) {
    const link=document.createElement('a');
    link.href=viewURL(entry);link.target='_blank';link.rel='noopener';link.textContent='查看保留的原有内容 ↗';article.append(link);
  }
  article.insertAdjacentHTML('beforeend',story(value('body')));
  for (const f of files) {
    const url=objectURL(f);
    if (image(f)) article.insertAdjacentHTML('beforeend','<img alt="" src="'+esc(url)+'">');
    else if (/\.(mp4|webm)$/.test(f.id)) article.insertAdjacentHTML('beforeend','<video controls src="'+esc(url)+'"></video>');
    const caption=document.createElement('p');
    const link=document.createElement('a');link.href=url;link.download=f.name;link.textContent=f.caption||f.name;caption.append(link);article.append(caption);
  }
  $('#preview').showModal();
};
$('#close').onclick=()=>$('#preview').close();

function record() {
  const d=structuredClone(entry.data);
  const f=readForm();
  if (f.date && !/^\d{4}-\d{2}-\d{2}$/.test(f.date)) throw Error('请用四位年份填写日期。');
  const kind=kinds[f.kind];
  if (!$('#owner-field').hidden) d.owner=value('owner');
  if (!value('title')) throw Error('请填写标题。');
  if (d.studio && !value('body') && !files.length) throw Error('请填写正文或上传附件。');
  if (entry.path.startsWith('content/news/')) {
    Object.assign(d,{date:f.date,topics:f.topics,pinned:f.pinned,recent:f.recent,featured:f.featured});
    if (d.studio) {
      Object.assign(d,{kind:f.kind,category:kind[2],order:0,fallback:!value('english')||(!value('translation')&&!!value('body'))});
      d.zh.label=kind[0];d.en.label=kind[1];
    }
  }
  function localized(lang,title,summary,text) {
    const target=d[lang];
    target.title=title;
    target.summary=summary||text.replace(/[*#]/g,'').slice(0,110)||title;
    if (d.studio || target.summary!==entry.data[lang].summary) target.intro=target.summary;
    if (!target.link) {
      target.text=text;
      target.blocks=(target.blocks||[]).filter(b=>b.label!=='studio-body');
      if (text||d.studio) target.blocks.push({type:'html',label:'studio-body',html:story(text)});
    }
  }
  localized('zh',value('title'),value('summary'),value('body'));
  if (!d.zh.link) {
    const fallback=d.studio && d.fallback;
    localized('en',value('english')||d.zh.title,fallback?d.zh.summary:value('abstract'),fallback?value('body'):value('translation'));
    d.files=files.map(({file,...meta})=>meta);
    const cover=files.find(x=>x.cover)||files.find(image);
    if (cover) d.cover='../../../static/uploads/'+cover.id;
    else if (d.cover?.includes('/uploads/')) delete d.cover;
  }
  return d;
}
async function submit(withdraw=false) {
  const data=withdraw?null:record();
  if (!catalog.local&&!loggedIn()) {
    if (!catalog.oauth) throw Error('此版本未连接发布服务，请保存草稿。');
    await login(catalog.oauth);mode();
  }
  if (withdraw && !confirm('撤下文章并将内容留在草稿箱？已上传附件仍可通过原链接访问。')) return;
  if (!catalog.local && !confirm('确认将这次修改提交至公开网站？')) return;
  await save();
  form.inert=true; $('#back').disabled=true;
  try {
    message('正在保存并更新网站…');
    const revision=await commit(catalog.local,entry,data,withdraw?[]:files);
    if (withdraw) await drafts('save',{...entry,sha:null,form:readForm(),files});
    else await drafts('delete',entry.path);
    tab=withdraw?'draft':'all';$('#filter').value='';
    if (catalog.local) {
      await load();
      message(withdraw?'已从本机预览撤下，内容保留在草稿箱。':'本机预览已更新。点击「查看」打开页面。');
    } else {
      catalog.entries=catalog.entries.filter(x=>x.path!==entry.path);
      if (data) {
        const encoded=new TextEncoder().encode(JSON.stringify(data,null,2)+'\n');
        const blob=new Blob(['blob '+encoded.length+'\0',encoded]);
        const digest=await crypto.subtle.digest('SHA-1',await blob.arrayBuffer());
        const sha=Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,'0')).join('');
        catalog.entries.unshift({...entry,sha,data});
      }
      await desk();message('已提交，等待网站构建完成。');
      const link=document.createElement('a');link.href='https://github.com/CJJJ0416/FA-RBPF_GSL.github.io/commit/'+revision+'/checks';
      link.textContent=' 查看构建状态 ↗';link.target='_blank';link.rel='noopener';$('#status').append(link);
    }
  } finally {form.inert=false;$('#back').disabled=false;mode();}
}
form.onsubmit=e=>{e.preventDefault();submit();};
$('#withdraw').onclick=()=>submit(true);
$('#model-update').onclick=async()=>{
  const {openModel} = await import('./go2.js');
  openModel(catalog, async revision=>{
    if (catalog.local) {
      await load();
      message('本机模型已更新。刷新首页或机器人平台页面即可查看。');
    } else {
      mode();
      $('#model-update').disabled=true;
      message('模型已提交。请等待网站构建完成后刷新工作台。版本号 '+revision.slice(0,8));
    }
  });
};
async function load() {
  const response=await fetch('catalog.json',{cache:'no-store'});
  if (!response.ok) throw Error('未读取到网站目录，请检查网站是否已构建。');
  catalog=await response.json();
  catalog.entries.sort((a,b)=>(b.data.date||'').localeCompare(a.data.date||''));
  fields.kind.replaceChildren(...Object.entries(kinds).map(([id,[label]])=>new Option(label,id)));
  $('#topics').innerHTML=catalog.entries.filter(i=>i.path.startsWith('content/individual/')).sort((a,b)=>a.data.order-b.data.order)
    .map(i=>'<label><input name="topic" type="checkbox" value="'+esc(i.data.slug)+'">'+esc(i.data.zh.title)+'</label>').join('');
  mode();await desk();
}
load();
