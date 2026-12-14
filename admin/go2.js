import * as THREE from 'three';
import { OrbitControls } from '../static/vendor/three/OrbitControls.js';
import { readAssembly } from '../static/js/assembly.js';
import { loggedIn, login, commit } from './backend.js';

const $ = id => document.getElementById(id);
const id = () => crypto.randomUUID().replaceAll('-','');
const dialog=$('go2-dialog'), selector=$('version'), input=$('assembly'), button=$('model-save');
const status=$('model-status'), host=$('model-preview'), title=$('model-name');

function preview(object) {
  const renderer = new THREE.WebGLRenderer({antialias:true,alpha:true});
  renderer.setSize(960,720,false);
  renderer.toneMapping=THREE.ACESFilmicToneMapping;
  host.replaceChildren(renderer.domElement);
  host.hidden=false;
  const scene=new THREE.Scene();
  const light=new THREE.DirectionalLight(0xfff5e9,2.8);
  light.position.set(2,3,4);
  scene.add(object,light,new THREE.HemisphereLight(0xffffff,0x637286,2.1));
  const camera=new THREE.PerspectiveCamera(35,host.clientWidth/host.clientHeight,.015,12);
  camera.position.set(-.69,.67,1.84).setLength(1.54);
  const orbit=new OrbitControls(camera,renderer.domElement);
  orbit.enablePan=false;
  orbit.minDistance=.13;
  orbit.maxDistance=4;
  const draw=()=>renderer.render(scene,camera);
  const resize=new ResizeObserver(()=>{
    if (!host.clientHeight) return;
    camera.aspect=host.clientWidth/host.clientHeight;
    camera.updateProjectionMatrix();
    draw();
  });
  resize.observe(host);
  orbit.addEventListener('change',draw);
  draw();
  return {
    poster() {
      const framed=camera.clone();
      framed.aspect=4/3;
      framed.position.set(-.69,.67,1.84).setLength(1.54);
      framed.lookAt(0,0,0);
      framed.updateProjectionMatrix();
      renderer.render(scene,framed);
      return new Promise((resolve,reject)=>renderer.domElement.toBlob(blob=>{
        draw();
        if (blob) resolve(blob);
        else reject(Error('生成封面失败。'));
      },'image/png'));
    },
    dispose() {
      resize.disconnect(); orbit.dispose();
      scene.traverse(node=>{
        node.geometry?.dispose();
        for (const material of [].concat(node.material||[])) {
          for (const value of Object.values(material)) if (value?.isTexture) value.dispose();
          material.dispose();
        }
      });
      renderer.dispose();host.replaceChildren();host.hidden=true;
    }
  };
}

export function openModel(catalog,onCommit) {
  const record=catalog.go2;
  const data=structuredClone(record.data);
  const all=[{id:'original',name:'Go2 + MID-360（原版）'},...data.versions];
  const current=all.find(v=>v.id===data.active);
  let session, generation=0, file, saving=false;
  $('current-version').textContent='当前版本 · '+current.name;
  title.value='';input.value='';
  selector.replaceChildren(new Option('上传新版整机','new'),...all.map(v=>new Option('使用 '+v.name,v.id)));
  button.textContent=catalog.local?'应用到本机':'发布到网站';
  function reset() {
    generation++; session?.dispose(); session=null;
    file=null;button.disabled=true;
  }
  function change() {
    reset();input.value='';title.value='';
    $('model-input').hidden=selector.value!=='new';
    if (selector.value==='new') status.textContent='选择文件后会在这里显示可旋转的整机预览。';
    else {
      const version=all.find(v=>v.id===selector.value);
      const img=new Image();
      img.src=version.poster?'../static/uploads/'+version.poster:'../output/group-meeting/assets/go2-mid360-assembly.webp';
      img.alt=version.name;img.style.cssText='height:100%;width:100%;object-fit:contain';
      host.hidden=false;host.replaceChildren(img);
      status.textContent=version===current?'已经在使用这个版本。':'将同步切换整机和封面。';
      button.disabled=version===current;
    }
  }
  selector.onchange=()=>{host.hidden=true;host.replaceChildren();change();};
  input.onchange=async()=>{
    reset();
    const turn=generation, selected=input.files[0];
    if (!selected) return;
    const ext=selected.name.split('.').pop().toLowerCase();
    try {
      if (!['ply','glb'].includes(ext)||selected.size>50*1024*1024) throw Error('请选择不超过 50 MB 的 GLB 或 PLY 文件。');
      status.textContent='正在检查模型…';
      const buffer=await selected.arrayBuffer();
      const signature=String.fromCharCode(...new Uint8Array(buffer,0,Math.min(buffer.byteLength,4)));
      if (ext==='glb'?signature!=='glTF':!signature.startsWith('ply')) throw Error('文件格式不正确。');
      const model=await readAssembly(buffer,ext);
      if (generation!==turn) return;
      session=preview(model);
      file={id:id()+'.'+ext,file:selected};
      if (!title.value.trim()) title.value=selected.name.replace(/\.[^.]+$/,'').slice(0,70);
      status.textContent='拖动检查模型。应用后自动生成封面，整机将使用默认视角。';
      button.disabled=false;
    } catch (err) {
      if (turn===generation) status.textContent='无法预览，请检查整机文件。'+err.message;
    }
  };
  dialog.oncancel=e=>{if (saving) e.preventDefault();};
  $('model-close').onclick=()=>dialog.close();
  dialog.onclose=()=>{reset();host.replaceChildren();host.hidden=true;};
  button.onclick=async()=>{
    if (saving) return;
    saving=true;dialog.inert=true;
    try {
      if (!catalog.local) {
        if (!catalog.oauth) throw Error('当前环境未接入发布服务。');
        if (!loggedIn()) await login(catalog.oauth);
        if (!confirm('确认将整机模型同步发布到公开网站？')) return;
      }
      const updated=structuredClone(data);
      const assets=[];
      if (selector.value==='new') {
        const name=title.value.trim();
        if (!file || !session || !name) throw Error('请上传整机并填写版本名称。');
        if (all.some(v=>v.name===name)) throw Error('版本名称已使用，请换一个名称。');
        const poster={id:id()+'.png',file:await session.poster()};
        assets.push(file,poster);
        updated.versions.unshift({name,id:file.id,poster:poster.id});
        updated.active=file.id;
      } else updated.active=selector.value;
      status.textContent='正在同步整机模型与封面…';
      const revision=await commit(catalog.local,record,updated,assets);
      dialog.close();
      await onCommit(revision);
    } catch(err) {status.textContent=err.message;}
    finally {saving=false;dialog.inert=false;}
  };
  change();dialog.showModal();
}
