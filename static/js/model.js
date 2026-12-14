import * as THREE from 'three';
import { OrbitControls } from '../vendor/three/OrbitControls.js';
import { GLTFLoader } from '../vendor/three/loaders/GLTFLoader.js';

for (const host of document.querySelectorAll('[data-model]')) {
  const button = host.querySelector('button');
  button.onclick = async () => {
    button.disabled = true;
    try {
      const url = new URL(host.dataset.model, location.href).href;
      const manager = new THREE.LoadingManager();
      manager.setURLModifier(path => {
        if (path === url || path.startsWith('blob:') || path.startsWith('data:')) return path;
        throw Error('Expected a self-contained model');
      });
      const { scene } = await new GLTFLoader(manager).loadAsync(url);
      const box = new THREE.Box3().setFromObject(scene);
      const radius = box.getBoundingSphere(new THREE.Sphere()).radius;
      if (!Number.isFinite(radius) || !radius) throw Error('Empty model');
      const camera = new THREE.PerspectiveCamera(40, 1, radius / 100, radius * 100);
      const renderer = new THREE.WebGLRenderer({ antialias:true, alpha:true });
      renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
      scene.add(new THREE.HemisphereLight(0xffffff, 0x9db8d3, 2));
      const light = new THREE.DirectionalLight(0xfff8ee, 2.3);
      light.position.set(1, 3, 2);
      scene.add(light);
      host.replaceChildren(renderer.domElement);
      const orbit = new OrbitControls(camera, renderer.domElement);
      box.getCenter(orbit.target);
      camera.position.copy(orbit.target).addScaledVector(new THREE.Vector3(.65, .45, 1).normalize(), radius * 3.5);
      orbit.update();
      const draw = () => renderer.render(scene, camera);
      orbit.addEventListener('change', draw);
      new ResizeObserver(() => {
        camera.aspect = host.clientWidth / host.clientHeight;
        camera.updateProjectionMatrix();
        renderer.setSize(host.clientWidth, host.clientHeight, false);
        draw();
      }).observe(host);
    } catch {
      host.textContent = document.documentElement.lang === 'en' ? 'Preview unavailable. Download below.' : '模型预览失败，可使用下方链接下载。';
    }
  };
}
