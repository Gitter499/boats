// Minimal STL scene renderer used for manual illustrations and visual checks.
import * as THREE from 'three';
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

window.renderScene = async (job) => {
  const { parts, view, width, height, water, bg, explode, ghost } = job;
  const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  r.setSize(width, height); r.setPixelRatio(1);
  r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 0.95;
  r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap;
  document.body.replaceChildren(r.domElement);
  const s = new THREE.Scene(); s.background = new THREE.Color(bg || '#f4f6f8');
  const pm = new THREE.PMREMGenerator(r); s.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
  s.environmentIntensity = 0.55;
  const g = new THREE.Group(); const L = new STLLoader();
  for (const p of parts) {
    const geo = L.parse(Uint8Array.from(atob(p.b64), c => c.charCodeAt(0)).buffer);
    const c = new THREE.Color(...p.color); const a = ghost && ghost.includes(p.name) ? 0.15 : (p.alpha ?? 1);
    const m = new THREE.Mesh(geo.index ? geo : geo, new THREE.MeshStandardMaterial({
      color: c, roughness: p.rough ?? 0.55, metalness: p.metal ?? 0.05, transparent: a < 1, opacity: a, side: THREE.DoubleSide, depthWrite: a > 0.5, flatShading: false }));
    geo.computeVertexNormals(); m.castShadow = a > 0.5; m.receiveShadow = a > 0.5;
    if (p.offset) m.position.set(...p.offset);
    const e = new THREE.LineSegments(new THREE.EdgesGeometry(geo, 32), new THREE.LineBasicMaterial({ color: '#1b2733', transparent: true, opacity: a < 1 ? 0.12 : 0.45 }));
    if (p.offset) e.position.set(...p.offset);
    g.add(m); g.add(e);
  }
  s.add(g);
  const box = new THREE.Box3().setFromObject(g); const c = box.getCenter(new THREE.Vector3()); const d = box.getSize(new THREE.Vector3()).length();
  const cam = new THREE.PerspectiveCamera(view.fov || 28, width / height, d / 100, d * 20); cam.up.set(0, 0, 1);
  const az = view.az * Math.PI / 180, el = view.el * Math.PI / 180, R = d * (view.dist || 1.75);
  const t = view.target ? new THREE.Vector3(...view.target) : c;
  cam.position.set(t.x + R * Math.cos(el) * Math.cos(az), t.y + R * Math.cos(el) * Math.sin(az), t.z + R * Math.sin(el)); cam.lookAt(t);
  const k = new THREE.DirectionalLight('#ffffff', 2.2); k.position.set(t.x + d * .7, t.y - d * .8, t.z + d * 1.6); k.target.position.copy(t); k.castShadow = true;
  k.shadow.mapSize.set(2048, 2048); Object.assign(k.shadow.camera, { left: -d, right: d, top: d, bottom: -d, near: d / 50, far: d * 5 }); k.shadow.bias = -0.0006; k.shadow.normalBias = d * 0.0008;
  s.add(k, k.target);
  if (water != null) { const w = new THREE.Mesh(new THREE.PlaneGeometry(d * 6, d * 6), new THREE.MeshStandardMaterial({ color: '#3d7ea6', transparent: true, opacity: .55, roughness: .15 })); w.position.set(c.x, c.y, water); s.add(w); }
  else { const f = new THREE.Mesh(new THREE.PlaneGeometry(d * 8, d * 8), new THREE.ShadowMaterial({ opacity: .16 })); f.position.set(c.x, c.y, box.min.z - d * .003); f.receiveShadow = true; s.add(f); }
  r.render(s, cam);
  // project requested labels to pixels
  return (job.labels || []).map(l => { const q = new THREE.Vector3(...l.at).project(cam); return { text: l.text, x: (q.x + 1) / 2 * width, y: (1 - q.y) / 2 * height }; });
};
window.ready = true;
