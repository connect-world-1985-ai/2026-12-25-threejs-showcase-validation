import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const canvas = document.getElementById("three-canvas");
const stage = document.getElementById("canvas-stage");

const DEFAULT_CAM_POS = new THREE.Vector3(0.0, 2.35, 5.6);
const DEFAULT_TARGET = new THREE.Vector3(0.0, 1.55, 0.0);

// Renderer
const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias: true,
  powerPreference: "high-performance",
});
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

// Scene & Studio Environment
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0a0d14);
scene.fog = new THREE.FogExp2(0x0a0d14, 0.035);

const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.55;

// Camera & Controls
const camera = new THREE.PerspectiveCamera(38, 16 / 9, 0.1, 100);
camera.position.copy(DEFAULT_CAM_POS);

const controls = new OrbitControls(camera, canvas);
controls.target.copy(DEFAULT_TARGET);
controls.enableDamping = true;
controls.dampingFactor = 0.06;
controls.autoRotate = true;
controls.autoRotateSpeed = 0.75;
controls.minDistance = 2.6;
controls.maxDistance = 12.0;
controls.maxPolarAngle = Math.PI * 0.49;
controls.update();

// Shared Materials
const floorMat = new THREE.MeshStandardMaterial({
  color: 0x0d1017,
  roughness: 0.28,
  metalness: 0.18,
});

const plinthBaseMat = new THREE.MeshStandardMaterial({
  color: 0x171b24,
  roughness: 0.34,
  metalness: 0.42,
});

const plinthTopMat = new THREE.MeshStandardMaterial({
  color: 0x1c2230,
  roughness: 0.24,
  metalness: 0.55,
});

const goldMat = new THREE.MeshPhysicalMaterial({
  color: 0xe8be63,
  metalness: 0.96,
  roughness: 0.16,
  clearcoat: 0.25,
  clearcoatRoughness: 0.14,
});

const copperMat = new THREE.MeshPhysicalMaterial({
  color: 0xd48c70,
  metalness: 0.92,
  roughness: 0.20,
  clearcoat: 0.2,
  clearcoatRoughness: 0.18,
});

const crystalMat = new THREE.MeshPhysicalMaterial({
  color: 0xd8f3ff,
  metalness: 0.0,
  roughness: 0.04,
  transmission: 0.94,
  ior: 1.52,
  thickness: 1.15,
  attenuationColor: new THREE.Color(0x9bdcff),
  attenuationDistance: 2.2,
  flatShading: true,
});

// Studio Floor
const floor = new THREE.Mesh(new THREE.CircleGeometry(22, 96), floorMat);
floor.rotation.x = -Math.PI / 2;
floor.receiveShadow = true;
scene.add(floor);

// Two-tier Pedestal
const plinthGroup = new THREE.Group();

const baseTier = new THREE.Mesh(new THREE.CylinderGeometry(1.65, 1.72, 0.18, 72), plinthBaseMat);
baseTier.position.y = 0.09;
baseTier.castShadow = true;
baseTier.receiveShadow = true;
plinthGroup.add(baseTier);

const topTier = new THREE.Mesh(new THREE.CylinderGeometry(1.25, 1.32, 0.24, 72), plinthTopMat);
topTier.position.y = 0.30;
topTier.castShadow = true;
topTier.receiveShadow = true;
plinthGroup.add(topTier);

const accentRing = new THREE.Mesh(new THREE.TorusGeometry(1.25, 0.022, 24, 96), goldMat);
accentRing.rotation.x = Math.PI / 2;
accentRing.position.y = 0.425;
accentRing.castShadow = true;
plinthGroup.add(accentRing);

scene.add(plinthGroup);

// Hero Sculpture Group (matches Blender render_preview.py coordinates)
const sculptureGroup = new THREE.Group();
sculptureGroup.position.set(0.0, 1.85, 0.0);

// 1. Brushed Gold (2,3) Torus Knot
const torusKnot = new THREE.Mesh(
  new THREE.TorusKnotGeometry(0.72, 0.115, 220, 32, 2, 3),
  goldMat
);
torusKnot.castShadow = true;
torusKnot.receiveShadow = true;
sculptureGroup.add(torusKnot);

// 2. Faceted Optical Glass Icosahedron Core
const crystalCore = new THREE.Mesh(new THREE.IcosahedronGeometry(0.54, 0), crystalMat);
crystalCore.castShadow = true;
sculptureGroup.add(crystalCore);

// 3. Tilted Rose-Copper Halo Ring
const haloRing = new THREE.Mesh(new THREE.TorusGeometry(1.48, 0.032, 24, 120), copperMat);
haloRing.rotation.set(THREE.MathUtils.degToRad(28), 0, THREE.MathUtils.degToRad(-22));
haloRing.castShadow = true;
sculptureGroup.add(haloRing);

// 4. Three Floating Faceted Glass Octahedron Prisms
const prismConfigs = [
  { angle: 0, yOffset: -0.25 },
  { angle: (2 * Math.PI) / 3, yOffset: 0.24 },
  { angle: (4 * Math.PI) / 3, yOffset: -0.05 },
];
const floatingPrisms = [];
for (const cfg of prismConfigs) {
  const prism = new THREE.Mesh(new THREE.OctahedronGeometry(0.19, 0), crystalMat);
  prism.position.set(Math.cos(cfg.angle) * 1.72, cfg.yOffset, Math.sin(cfg.angle) * 1.72);
  prism.rotation.set(0.4, cfg.angle, 0.3);
  prism.castShadow = true;
  sculptureGroup.add(prism);
  floatingPrisms.push({ mesh: prism, baseY: cfg.yOffset, phase: cfg.angle });
}

scene.add(sculptureGroup);

// Three-Point Studio Lighting (matching Blender)
const ambient = new THREE.AmbientLight(0x1b2436, 0.45);
scene.add(ambient);

// Warm Key Light (front-right)
const keyLight = new THREE.DirectionalLight(0xfff1dc, 3.2);
keyLight.position.set(4.5, 5.2, 4.2);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(2048, 2048);
keyLight.shadow.camera.near = 1;
keyLight.shadow.camera.far = 18;
keyLight.shadow.camera.left = -4;
keyLight.shadow.camera.right = 4;
keyLight.shadow.camera.top = 4;
keyLight.shadow.camera.bottom = -4;
keyLight.shadow.bias = -0.0005;
scene.add(keyLight);

// Cool Rim Light (back-left)
const rimLight = new THREE.PointLight(0x66b8ff, 48, 20, 2);
rimLight.position.set(-4.8, 4.2, -3.5);
scene.add(rimLight);

// Soft Violet-Rose Fill Light (front-left)
const fillLight = new THREE.PointLight(0xc88cff, 26, 18, 2);
fillLight.position.set(-4.2, 2.2, 3.6);
scene.add(fillLight);

// Subtle under-glow accent inside crystal core
const coreGlow = new THREE.PointLight(0x7cd4ff, 3.5, 4.5, 2);
coreGlow.position.set(0, 1.85, 0);
scene.add(coreGlow);

// Resize Handler
function resize() {
  const width = stage.clientWidth;
  const height = stage.clientHeight || Math.round((width * 9) / 16);
  if (width === 0 || height === 0) return;
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
  renderer.setSize(width, height, false);
}
window.addEventListener("resize", resize);
resize();

// UI Controls
const btnAutoRotate = document.getElementById("btn-autorotate");
const btnReset = document.getElementById("btn-reset");

btnAutoRotate?.addEventListener("click", () => {
  controls.autoRotate = !controls.autoRotate;
  btnAutoRotate.classList.toggle("active", controls.autoRotate);
  btnAutoRotate.setAttribute("aria-pressed", String(controls.autoRotate));
  btnAutoRotate.textContent = controls.autoRotate ? "自动旋转：开" : "自动旋转：关";
});

btnReset?.addEventListener("click", () => {
  camera.position.copy(DEFAULT_CAM_POS);
  controls.target.copy(DEFAULT_TARGET);
  controls.update();
});

// Lightbox for RTX 4080 Preview Image
const previewTrigger = document.getElementById("preview-trigger");
const lightbox = document.getElementById("lightbox");
const lightboxClose = document.getElementById("lightbox-close");

function openLightbox() {
  if (lightbox) lightbox.hidden = false;
}
function closeLightbox() {
  if (lightbox) lightbox.hidden = true;
}

previewTrigger?.addEventListener("click", openLightbox);
previewTrigger?.addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    openLightbox();
  }
});
lightboxClose?.addEventListener("click", closeLightbox);
lightbox?.addEventListener("click", (e) => {
  if (e.target === lightbox) closeLightbox();
});
window.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && lightbox && !lightbox.hidden) closeLightbox();
});

// Animation Loop
const clock = new THREE.Clock();
function animate() {
  requestAnimationFrame(animate);
  const t = clock.getElapsedTime();
  crystalCore.rotation.y = t * 0.28;
  crystalCore.rotation.x = Math.sin(t * 0.4) * 0.14;
  for (const p of floatingPrisms) {
    p.mesh.position.y = p.baseY + Math.sin(t * 1.15 + p.phase) * 0.08;
    p.mesh.rotation.y = p.phase + t * 0.45;
  }
  controls.update();
  renderer.render(scene, camera);
}
animate();
