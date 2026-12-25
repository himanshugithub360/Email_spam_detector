// Hero 3D: a black 3x3x3 puzzle cube. It assembles on load, turns slowly,
// follows the pointer a little, twists one layer at a time, and is circled by an orange orbit.
// One random piece blinks orange now and then.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const wrap = document.querySelector(".hero-art");
const canvas = document.getElementById("hero3d");
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

// Small canvas textures for surface variety: a perforated grille and a fine grain.
function grilleTexture() {
  const c = document.createElement("canvas");
  c.width = c.height = 256;
  const g = c.getContext("2d");
  g.fillStyle = "#fff";
  g.fillRect(0, 0, 256, 256);
  g.fillStyle = "#000";
  for (let y = 8; y < 256; y += 10)
    for (let x = (y / 10) % 2 ? 13 : 8; x < 256; x += 10) {
      g.beginPath();
      g.arc(x, y, 3, 0, Math.PI * 2);
      g.fill();
    }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.NoColorSpace;
  return t;
}
function grainTexture() {
  const c = document.createElement("canvas");
  c.width = c.height = 128;
  const g = c.getContext("2d");
  const img = g.createImageData(128, 128);
  for (let i = 0; i < img.data.length; i += 4) {
    const v = 150 + Math.random() * 105;
    img.data[i] = img.data[i + 1] = img.data[i + 2] = v;
    img.data[i + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.NoColorSpace;
  return t;
}

function start() {
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" });
  } catch {
    return; // no WebGL: the CSS fallback stays
  }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.75;

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

  const camera = new THREE.PerspectiveCamera(28, 1, 0.1, 100);
  camera.position.set(0, 0, 13);

  // Neutral studio light: soft key from the top-left, cool rim from behind.
  scene.add(new THREE.AmbientLight(0xffffff, 0.05));
  const key = new THREE.DirectionalLight(0xffffff, 1.25);
  key.position.set(-5, 7, 6);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xdfe6ff, 1.1);
  rim.position.set(5, 2, -6);
  scene.add(rim);
  const under = new THREE.PointLight(0xffffff, 6, 12, 2);
  under.position.set(0, -4, 3);
  scene.add(under);

  // ---- materials: mostly glossy black, some matte, a few perforated
  const grille = grilleTexture();
  const grain = grainTexture();
  const glossy = () => new THREE.MeshPhysicalMaterial({
    color: 0x060607, metalness: 0.55, roughness: 0.32, clearcoat: 1, clearcoatRoughness: 0.18, envMapIntensity: 0.6,
  });
  const matte = () => new THREE.MeshStandardMaterial({
    color: 0x141417, metalness: 0.1, roughness: 0.9, roughnessMap: grain, bumpMap: grain, bumpScale: 0.6, envMapIntensity: 0.4,
  });
  const perforated = () => new THREE.MeshStandardMaterial({
    color: 0x101013, metalness: 0.6, roughness: 0.55, bumpMap: grille, bumpScale: 2.2, envMapIntensity: 0.6,
  });

  // ---- the cube
  const ORANGE = new THREE.Color(0xff6a1f);
  const cube = new THREE.Group();
  scene.add(cube);
  const geo = new RoundedBoxGeometry(0.96, 0.96, 0.96, 5, 0.075);
  const STEP = 1.0;
  const cubies = [];
  let n = 0;
  for (let x = -1; x <= 1; x++)
    for (let y = -1; y <= 1; y++)
      for (let z = -1; z <= 1; z++) {
        const kind = n % 9 === 4 ? "perforated" : n % 4 === 1 ? "matte" : "glossy";
        const mat = kind === "perforated" ? perforated() : kind === "matte" ? matte() : glossy();
        mat.emissive = ORANGE.clone();
        mat.emissiveIntensity = 0;
        const mesh = new THREE.Mesh(geo, mat);
        const home = new THREE.Vector3(x, y, z).multiplyScalar(STEP);
        const dir = home.lengthSq() ? home.clone().normalize() : new THREE.Vector3(0, 0, 1);
        const from = dir.multiplyScalar(6 + Math.random() * 3);
        mesh.position.copy(reduced ? home : from);
        cube.add(mesh);
        cubies.push({ mesh, home, from, delay: 0.1 + Math.random() * 0.7, spin: new THREE.Euler(Math.random() * 4, Math.random() * 4, 0) });
        n++;
      }
  cube.rotation.set(0.5, -0.65, 0.12);

  // ---- orange orbit: a ring that rides up and down around the cube, tilting back as it rises
  const orbit = new THREE.Group();
  scene.add(orbit);
  const ringMat = new THREE.MeshBasicMaterial({ color: 0xff7a2e, transparent: true, opacity: 0.95,
    blending: THREE.AdditiveBlending, depthWrite: false });
  const ring = new THREE.Mesh(new THREE.TorusGeometry(2.75, 0.016, 12, 220), ringMat);
  const haloMat = new THREE.MeshBasicMaterial({ color: 0xff6a1f, transparent: true, opacity: 0.16,
    blending: THREE.AdditiveBlending, depthWrite: false });
  const halo = new THREE.Mesh(new THREE.TorusGeometry(2.75, 0.09, 12, 220), haloMat);
  ring.rotation.x = halo.rotation.x = Math.PI / 2;
  orbit.add(ring, halo);
  // a bright spark travelling around the ring
  const spark = new THREE.Mesh(new THREE.SphereGeometry(0.06, 16, 16),
    new THREE.MeshBasicMaterial({ color: 0xffd2a8, blending: THREE.AdditiveBlending, transparent: true }));
  const sparkGlow = new THREE.Mesh(new THREE.SphereGeometry(0.2, 16, 16),
    new THREE.MeshBasicMaterial({ color: 0xff7a2e, transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending, depthWrite: false }));
  spark.add(sparkGlow);
  orbit.add(spark);
  const orbitLight = new THREE.PointLight(0xff6a1f, 0, 6, 2);
  orbit.add(orbitLight);

  // ---- random orange blink on one piece
  let blink = null; // { cubie, start }
  let nextBlinkAt = 2.6;
  const BLINK_MS = 1.2;

  // ---- layer twists
  const pivot = new THREE.Group();
  cube.add(pivot);
  const AXES = ["x", "y", "z"];
  let twist = null; // { axis, angle, start, members }
  let nextTwistAt = 2.8;
  let lastAxis = "";

  function startTwist(t) {
    let axis;
    do axis = AXES[Math.floor(Math.random() * 3)]; while (axis === lastAxis);
    lastAxis = axis;
    const layer = Math.floor(Math.random() * 3) - 1;
    const members = cubies.filter((c) => Math.round(c.mesh.position[axis] / STEP) === layer);
    pivot.rotation.set(0, 0, 0);
    pivot.updateMatrixWorld();
    members.forEach((c) => pivot.attach(c.mesh));
    twist = { axis, angle: (Math.random() < 0.5 ? 1 : -1) * Math.PI / 2, start: t, members };
  }
  function endTwist() {
    pivot.rotation[twist.axis] = twist.angle;
    pivot.updateMatrixWorld();
    twist.members.forEach((c) => {
      cube.attach(c.mesh);
      // snap to the grid so rounding errors never build up
      c.mesh.position.set(...["x", "y", "z"].map((a) => Math.round(c.mesh.position[a] / STEP) * STEP));
      const e = c.mesh.rotation;
      e.set(...["x", "y", "z"].map((a) => Math.round(e[a] / (Math.PI / 2)) * (Math.PI / 2)));
    });
    pivot.rotation.set(0, 0, 0);
    twist = null;
  }
  const easeInOut = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
  const easeOut = (x) => 1 - Math.pow(1 - x, 4);

  // ---- sizing
  function resize() {
    const w = wrap.clientWidth, h = wrap.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.position.z = w < 500 ? 16 : 14;
    camera.updateProjectionMatrix();
  }
  new ResizeObserver(resize).observe(wrap);
  resize();

  // ---- pointer parallax
  const target = { x: 0, y: 0 }, cur = { x: 0, y: 0 };
  addEventListener("pointermove", (e) => {
    target.x = (e.clientX / innerWidth - 0.5) * 2;
    target.y = (e.clientY / innerHeight - 0.5) * 2;
  }, { passive: true });

  // ---- loop (paused while off-screen)
  let visible = true;
  new IntersectionObserver(([e]) => (visible = e.isIntersecting)).observe(wrap);
  const clock = new THREE.Clock();
  const INTRO = 2.4;

  function frame() {
    requestAnimationFrame(frame);
    if (!visible || document.hidden) { clock.getDelta(); return; }
    clock.getDelta();
    const t = clock.elapsedTime;

    cur.x += (target.x - cur.x) * 0.04;
    cur.y += (target.y - cur.y) * 0.04;
    cube.rotation.y = -0.65 + t * 0.09 + cur.x * 0.3;
    cube.rotation.x = 0.5 + Math.sin(t * 0.35) * 0.06 + cur.y * 0.18;
    cube.position.y = Math.sin(t * 0.7) * 0.08;

    // orbit: rises and falls, leans back as it goes up, turns with the cube
    const intro = reduced ? 1 : easeOut(Math.min(1, Math.max(0, (t - 0.6) / 1.6)));
    const phase = t * 0.55;
    orbit.position.y = Math.sin(phase) * 1.3 + cube.position.y;
    orbit.rotation.set(0.32 - Math.sin(phase) * 0.22 + cur.y * 0.1, cube.rotation.y, 0.12 + cur.x * 0.05);
    orbit.scale.setScalar(0.6 + 0.4 * intro);
    ringMat.opacity = 0.95 * intro;
    haloMat.opacity = (0.12 + 0.06 * Math.sin(t * 2.2)) * intro;
    const a = t * 1.25;
    spark.position.set(Math.cos(a) * 2.75, 0, Math.sin(a) * 2.75);
    spark.visible = intro > 0.9;
    orbitLight.position.copy(spark.position);
    orbitLight.intensity = 2.5 * intro;

    // blink: one random outer piece glows orange, then fades
    if (!reduced && t > INTRO) {
      if (!blink && t >= nextBlinkAt) {
        const outer = cubies.filter((c) => (blink?.cubie !== c) && c.mesh.position.lengthSq() > 0.1);
        blink = { cubie: outer[Math.floor(Math.random() * outer.length)], start: t };
      }
      if (blink) {
        const p = (t - blink.start) / BLINK_MS;
        // two quick pulses
        const v = p >= 1 ? 0 : Math.pow(Math.sin(p * Math.PI * 2), 2) * (1 - p * 0.35);
        blink.cubie.mesh.material.emissiveIntensity = v * 1.8;
        if (p >= 1) {
          blink.cubie.mesh.material.emissiveIntensity = 0;
          blink = null;
          nextBlinkAt = t + 0.5 + Math.random() * 1.2;
        }
      }
    }

    // assemble intro
    if (t < INTRO + 1 && !reduced) {
      for (const c of cubies) {
        const k = easeOut(Math.min(1, Math.max(0, (t - c.delay) / 1.5)));
        c.mesh.position.lerpVectors(c.from, c.home, k);
        c.mesh.rotation.set(c.spin.x * (1 - k), c.spin.y * (1 - k), 0);
      }
    }

    // twists, one layer at a time
    if (!reduced && t > INTRO) {
      if (!twist && t >= nextTwistAt) startTwist(t);
      if (twist) {
        const p = Math.min(1, (t - twist.start) / 0.95);
        pivot.rotation.set(0, 0, 0);
        pivot.rotation[twist.axis] = twist.angle * easeInOut(p);
        if (p >= 1) {
          endTwist();
          nextTwistAt = t + 0.9 + Math.random() * 1.1;
        }
      }
    }
    renderer.render(scene, camera);
  }
  frame();
  requestAnimationFrame(() => wrap.classList.add("ready"));
}

start();
