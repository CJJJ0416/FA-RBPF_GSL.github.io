import * as THREE from 'three';
import { PLYLoader } from '../vendor/three/PLYLoader.js';

// Both the editor and the public viewer use this loader. Do not fetch sidecar files.
export async function readAssembly(buffer, extension) {
  let object;
  if (extension === 'glb') {
    const { GLTFLoader } = await import('../vendor/three/loaders/GLTFLoader.js');
    const manager = new THREE.LoadingManager();
    manager.setURLModifier(url => {
      if (/^(blob:|data:)/.test(url)) return url;
      throw Error('请导出包含全部材质和贴图的单个 GLB 文件。');
    });
    const result = await new GLTFLoader(manager).parseAsync(buffer, '');
    object = result.scene;
    object.traverse(node => { if (node.isLight) node.visible = false; });
  } else if (extension === 'ply') {
    const geo = new PLYLoader().parse(buffer);
    if (!geo.index && !geo.attributes.normal) throw Error('请上传带三角面的 PLY 网格。');
    if (!geo.attributes.normal) geo.computeVertexNormals();
    object = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({
      vertexColors: Boolean(geo.attributes.color), roughness:.68, side:THREE.DoubleSide
    }));
  } else throw Error('请选择 GLB 或 PLY 文件。');
  const box = new THREE.Box3().setFromObject(object);
  const bounds = box.getBoundingSphere(new THREE.Sphere());
  if (!Number.isFinite(bounds.radius) || bounds.radius <= 0) throw Error('模型为空或尺寸异常。');
  const group = new THREE.Group();
  group.add(object);
  // Fit any export units without altering relative component transforms.
  group.scale.setScalar(.46 / bounds.radius);
  group.position.copy(bounds.center).multiplyScalar(-group.scale.x);
  return group;
}
