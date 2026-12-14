import * as THREE from 'three';
import { OrbitControls } from '../vendor/three/OrbitControls.js';
import { PLYLoader } from '../vendor/three/PLYLoader.js';

const viewer = document.querySelector('[data-go2-viewer]');
const stage = viewer.querySelector('[data-go2-stage]');
const poster = stage.querySelector('img');
const status = stage.querySelector('[role="status"]');
const toolbar = viewer.querySelector('[data-go2-controls]');
const help = viewer.querySelector('[data-go2-help]');

function setState(state) {
  viewer.dataset.state = state;
  stage.setAttribute('aria-busy', String(state === 'loading'));
  poster.hidden = state === 'ready';
  status.hidden = !['loading', 'error'].includes(state);
  status.textContent = status.dataset[state] || '';
  toolbar.hidden = help.hidden = state !== 'ready';
}

// Reverse tools/pack_go2.py. The decoded buffer is the original PLY, including
// normals, vertex colours, face order, header and any trailing edges.
async function bundledMesh(name) {
  const loader = new PLYLoader();
  const url = new URL(`../models/${name}.bin?v=front4-v1`, import.meta.url);
  if (viewer.dataset.guardTop && 'DecompressionStream' in window) {
    try {
      const response = await fetch(url);
      if (!response.ok) throw Error('Packed mesh unavailable');
      const stream = response.body.pipeThrough(new DecompressionStream('gzip'));
      const buffer = await new Response(stream).arrayBuffer();
      const info = new DataView(buffer);
      const bytes = new Uint8Array(buffer, 12);
      const ply = bytes.slice();
      let start = info.getUint32(0, true);
      for (const [count, stride] of [[info.getUint32(4, true), 28], [info.getUint32(8, true), 13]]) {
        const end = start + count * stride;
        if (end > bytes.length) throw Error('Invalid mesh size');
        let cursor = start;
        for (let column = 0; column < stride; column++) {
          let value = 0;
          for (let i = start + column; i < end; i += stride) {
            value = (value + bytes[cursor++]) & 255;
            ply[i] = value;
          }
        }
        start = end;
      }
      return loader.parse(ply.buffer);
    } catch (error) {
      console.warn('Falling back to the original PLY.', error);
    }
  }
  return loader.loadAsync(new URL(`../models/${name}.ply?v=front4-v1`, import.meta.url).href);
}

async function showAssembly() {
  setState('loading');
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.75));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    const canvas = renderer.domElement;
    canvas.setAttribute('aria-label', stage.dataset.label);
    canvas.setAttribute('aria-describedby', help.id);
    canvas.tabIndex = 0;
    canvas.hidden = true;
    stage.append(canvas);

    const scene = new THREE.Scene();
    scene.add(new THREE.HemisphereLight(0xffffff, 0x637286, 2.1));
    const key = new THREE.DirectionalLight(0xfff5e9, 2.8);
    key.position.set(2, 3, 4);
    scene.add(key);
    const rim = new THREE.DirectionalLight(0xd9ebff, 1.6);
    rim.position.set(-2, 1, -3);
    scene.add(rim);

    const camera = new THREE.PerspectiveCamera(35, 1, .015, 12);
    const orbit = new OrbitControls(camera, canvas);
    orbit.enablePan = false;
    orbit.minDistance = .13;
    orbit.maxDistance = 4;
    orbit.minPolarAngle = .05;
    orbit.maxPolarAngle = Math.PI - .05;
    const defaultAngle = new THREE.Vector3(-.69, .67, 1.84).normalize();

    let assembly, guard, material;
    if (viewer.dataset.assembly) {
      const { readAssembly } = await import('./assembly.js');
      const url = viewer.dataset.assembly;
      const response = await fetch(url);
      if (!response.ok) throw Error('Model unavailable');
      const model = await readAssembly(await response.arrayBuffer(), url.split('.').pop());
      scene.add(model);
      assembly = new THREE.Sphere(new THREE.Vector3(), .46);
    } else {
      const geometry = await bundledMesh('go2-mid360');
      material = new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: .68,
        side: THREE.DoubleSide,
      });
      scene.add(new THREE.Mesh(geometry, material));
      geometry.computeBoundingBox();
      const bounds = geometry.boundingBox.clone();
      if (viewer.dataset.guardTop) bounds.max.y = Math.max(bounds.max.y, Number(viewer.dataset.guardTop));
      assembly = bounds.getBoundingSphere(new THREE.Sphere());
    }
    // Frame the front shoulder feet and tilted sensor together in the Y-up export.
    const mount = new THREE.Sphere(new THREE.Vector3(.153, .154, 0), .123);
    let frame = 0;
    function render() {
      if (frame || viewer.dataset.state !== 'ready') return;
      frame = requestAnimationFrame(() => {
        frame = 0;
        renderer.render(scene, camera);
      });
    }

    function resize() {
      const { clientWidth: width, clientHeight: height } = stage;
      if (!width || !height) return;
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height, false);
      render();
    }

    function fit(sphere) {
      const vertical = THREE.MathUtils.degToRad(camera.fov / 2);
      const horizontal = Math.atan(Math.tan(vertical) * camera.aspect);
      const distance = sphere.radius / Math.sin(Math.min(vertical, horizontal));
      orbit.target.copy(sphere.center);
      camera.position.copy(sphere.center).addScaledVector(defaultAngle, distance);
      orbit.update();
      render();
    }

    function zoom(factor) {
      const offset = camera.position.clone().sub(orbit.target);
      const distance = THREE.MathUtils.clamp(offset.length() * factor, orbit.minDistance, orbit.maxDistance);
      camera.position.copy(orbit.target).add(offset.setLength(distance));
      orbit.update();
      render();
    }

    canvas.addEventListener('wheel', event => {
      if (document.activeElement !== canvas) event.stopImmediatePropagation();
    }, { capture: true, passive: true });
    canvas.addEventListener('pointerdown', event => {
      if (event.pointerType !== 'touch') canvas.focus({ preventScroll: true });
    });
    canvas.addEventListener('keydown', event => {
      switch (event.key) {
        case '+':
        case '=':
          zoom(.8);
          break;
        case '-':
          zoom(1.25);
          break;
        case 'r':
        case 'R':
          fit(assembly);
          break;
        case 'ArrowLeft':
        case 'ArrowRight':
        case 'ArrowUp':
        case 'ArrowDown': {
          const angle = new THREE.Spherical().setFromVector3(camera.position.clone().sub(orbit.target));
          if (event.key === 'ArrowLeft') angle.theta -= .12;
          if (event.key === 'ArrowRight') angle.theta += .12;
          if (event.key === 'ArrowUp') angle.phi -= .12;
          if (event.key === 'ArrowDown') angle.phi += .12;
          angle.phi = THREE.MathUtils.clamp(angle.phi, orbit.minPolarAngle, orbit.maxPolarAngle);
          camera.position.copy(orbit.target).add(new THREE.Vector3().setFromSpherical(angle));
          orbit.update();
          render();
          break;
        }
        default:
          return;
      }
      event.preventDefault();
    });

    toolbar.querySelector('[data-view="closer"]').addEventListener('click', () => zoom(.8));
    toolbar.querySelector('[data-view="farther"]').addEventListener('click', () => zoom(1.25));
    toolbar.querySelector('[data-view="mount"]')?.addEventListener('click', () => fit(mount));
    toolbar.querySelector('[data-view="guard"]')?.addEventListener('click', async event => {
      const button = event.currentTarget;
      if (!guard) {
        const label = button.textContent;
        button.disabled = true;
        button.textContent = '…';
        try {
          guard = new THREE.Mesh(await bundledMesh('go2-mid360-guard'), material);
          guard.visible = false;
          scene.add(guard);
          status.hidden = true;
        } catch (error) {
          status.textContent = document.documentElement.lang === 'en'
            ? 'Could not load the guard. Try again.' : '保护架加载失败，请重试。';
          status.hidden = false;
          return;
        } finally {
          button.textContent = label;
          button.disabled = false;
        }
      }
      guard.visible = !guard.visible;
      button.setAttribute('aria-pressed', String(guard.visible));
      render();
    });
    toolbar.querySelector('[data-view="reset"]').addEventListener('click', () => fit(assembly));
    orbit.addEventListener('change', render);
    new ResizeObserver(resize).observe(stage);
    canvas.addEventListener('webglcontextlost', event => {
      event.preventDefault();
      canvas.hidden = true;
      setState('error');
    });
    canvas.addEventListener('webglcontextrestored', () => {
      canvas.hidden = false;
      setState('ready');
      render();
    });

    resize();
    fit(assembly);
    canvas.hidden = false;
    setState('ready');
    render();
  } catch (error) {
    renderer?.domElement.remove();
    renderer?.dispose();
    setState('error');
    console.warn('The Go2 assembly preview could not be loaded.', error);
  }
}

if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) return;
    observer.disconnect();
    showAssembly();
  }, { rootMargin: '240px' });
  observer.observe(stage);
} else {
  showAssembly();
}
