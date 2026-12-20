// 3D scene for the Spam Email Finder: a scanning "core" surrounded by floating envelopes.
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";

const COLORS = {
  idle: new THREE.Color("#7b6cff"),
  scanning: new THREE.Color("#00e5ff"),
  spam: new THREE.Color("#ff2d55"),
  safe: new THREE.Color("#19e68c"),
};
const SPIN = { idle: 0.25, scanning: 2.6, spam: 0.6, safe: 0.4 };

const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

export function createScene(canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.1;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#05060f");
  scene.fog = new THREE.FogExp2("#05060f", 0.035);

  const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 200);
  camera.position.set(0, 0, 14);

  scene.add(new THREE.AmbientLight("#8090ff", 0.35));
  const keyLight = new THREE.PointLight("#ffffff", 40, 40);
  keyLight.position.set(4, 6, 8);
  scene.add(keyLight);
  const coreLight = new THREE.PointLight(COLORS.idle.clone(), 60, 18);
  scene.add(coreLight);

  // ---------------------------------------------------------------- core
  const core = new THREE.Group();
  scene.add(core);

  const innerMat = new THREE.MeshStandardMaterial({
    color: "#0b0d20", emissive: COLORS.idle.clone(), emissiveIntensity: 1.6, roughness: 0.3, metalness: 0.2,
  });
  const inner = new THREE.Mesh(new THREE.IcosahedronGeometry(1.05, 4), innerMat);
  core.add(inner);

  const shellMat = new THREE.MeshBasicMaterial({ color: COLORS.idle.clone(), wireframe: true, transparent: true, opacity: 0.35 });
  const shell = new THREE.Mesh(new THREE.IcosahedronGeometry(1.75, 1), shellMat);
  core.add(shell);

  const ringMat = new THREE.MeshBasicMaterial({ color: COLORS.idle.clone(), transparent: true, opacity: 0.85 });
  const rings = [];
  const satellites = [];
  [[Math.PI / 2, 0, 2.6], [Math.PI / 3, Math.PI / 4, 3.1], [-Math.PI / 3, -Math.PI / 5, 3.6]].forEach(([rx, ry, r], i) => {
    const pivot = new THREE.Group();
    pivot.rotation.set(rx, ry, 0);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(r, 0.022, 8, 200), ringMat);
    pivot.add(ring);
    const sat = new THREE.Mesh(new THREE.SphereGeometry(0.09, 16, 16), ringMat);
    sat.userData = { r, speed: 0.6 + i * 0.35, phase: i * 2.1 };
    pivot.add(sat);
    core.add(pivot);
    rings.push(pivot);
    satellites.push(sat);
  });

  // Scan band that sweeps through the core while scanning.
  const scanMat = new THREE.MeshBasicMaterial({ color: COLORS.scanning.clone(), transparent: true, opacity: 0, side: THREE.DoubleSide });
  const scanBand = new THREE.Mesh(new THREE.TorusGeometry(1.9, 0.04, 8, 120), scanMat);
  scanBand.rotation.x = Math.PI / 2;
  core.add(scanBand);

  // Shockwave ring on reveal.
  const waveMat = new THREE.MeshBasicMaterial({ color: COLORS.safe.clone(), transparent: true, opacity: 0, side: THREE.DoubleSide });
  const wave = new THREE.Mesh(new THREE.RingGeometry(0.95, 1.0, 128), waveMat);
  scene.add(wave);
  let waveT = 1;

  // ---------------------------------------------------------------- stars
  const STAR_COUNT = 1800;
  const starPos = new Float32Array(STAR_COUNT * 3);
  for (let i = 0; i < STAR_COUNT; i++) {
    const v = new THREE.Vector3().randomDirection().multiplyScalar(25 + Math.random() * 45);
    starPos.set([v.x, v.y, v.z], i * 3);
  }
  const starGeo = new THREE.BufferGeometry();
  starGeo.setAttribute("position", new THREE.BufferAttribute(starPos, 3));
  const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({ color: "#aab4ff", size: 0.09, transparent: true, opacity: 0.8 }));
  scene.add(stars);

  // ---------------------------------------------------------------- envelopes
  const envBodyGeo = new THREE.BoxGeometry(1.2, 0.8, 0.04);
  const envEdgeGeo = new THREE.EdgesGeometry(envBodyGeo);
  const flapGeo = new THREE.BufferGeometry().setFromPoints([
    new THREE.Vector3(-0.6, 0.4, 0.025), new THREE.Vector3(0, -0.06, 0.025),
    new THREE.Vector3(0, -0.06, 0.025), new THREE.Vector3(0.6, 0.4, 0.025),
  ]);
  const envBodyMat = new THREE.MeshStandardMaterial({ color: "#121633", roughness: 0.5, metalness: 0.3, transparent: true, opacity: 0.85 });

  function makeEnvelope(color) {
    const g = new THREE.Group();
    const lineMat = new THREE.LineBasicMaterial({ color: color.clone(), transparent: true, opacity: 0.9 });
    g.add(new THREE.Mesh(envBodyGeo, envBodyMat));
    g.add(new THREE.LineSegments(envEdgeGeo, lineMat));
    g.add(new THREE.LineSegments(flapGeo, lineMat));
    g.userData.lineMat = lineMat;
    return g;
  }

  const envelopes = [];
  for (let i = 0; i < 28; i++) {
    const env = makeEnvelope(COLORS.idle);
    const radius = 6 + Math.random() * 7;
    env.userData = {
      ...env.userData,
      radius,
      angle: Math.random() * Math.PI * 2,
      height: (Math.random() - 0.5) * 9,
      speed: (0.04 + Math.random() * 0.08) * (Math.random() < 0.5 ? -1 : 1),
      bob: Math.random() * Math.PI * 2,
      spin: new THREE.Vector3(Math.random(), Math.random(), Math.random()).multiplyScalar(0.6),
      scale: 0.55 + Math.random() * 0.6,
    };
    env.scale.setScalar(env.userData.scale);
    env.rotation.set(Math.random() * 6, Math.random() * 6, Math.random() * 6);
    scene.add(env);
    envelopes.push(env);
  }

  // The user's message, flying into the core while scanning.
  const messenger = makeEnvelope(COLORS.scanning);
  messenger.visible = false;
  scene.add(messenger);
  let messengerT = 1;
  const messengerFrom = new THREE.Vector3();
  const messengerCtrl = new THREE.Vector3();

  // ---------------------------------------------------------------- burst particles
  const BURST = 400;
  const burstPos = new Float32Array(BURST * 3);
  const burstVel = new Float32Array(BURST * 3);
  const burstGeo = new THREE.BufferGeometry();
  burstGeo.setAttribute("position", new THREE.BufferAttribute(burstPos, 3));
  const burstMat = new THREE.PointsMaterial({ color: COLORS.safe.clone(), size: 0.12, transparent: true, opacity: 0, depthWrite: false });
  const burst = new THREE.Points(burstGeo, burstMat);
  scene.add(burst);
  let burstLife = 0;

  function fireBurst(color) {
    burstMat.color.copy(color);
    for (let i = 0; i < BURST; i++) {
      const d = new THREE.Vector3().randomDirection();
      burstPos.set([d.x, d.y, d.z], i * 3);
      d.multiplyScalar(4 + Math.random() * 9);
      burstVel.set([d.x, d.y, d.z], i * 3);
    }
    burstGeo.attributes.position.needsUpdate = true;
    burstLife = 1;
  }

  // ---------------------------------------------------------------- post-processing
  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 1.05, 0.55, 0.12);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());

  // ---------------------------------------------------------------- state
  let state = "idle";
  let spin = SPIN.idle;
  let pulse = 0;
  let intensity = 0.5; // how strongly envelopes take on the state colour
  const currentColor = COLORS.idle.clone();
  const pointer = new THREE.Vector2();
  const coreTarget = new THREE.Vector2(); // world-space x/y the core eases toward
  const coreScreen = { x: null, y: null }; // desired screen position in px (null = centre)

  function updateCoreTarget() {
    const w = window.innerWidth, h = window.innerHeight;
    const halfH = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.position.z;
    const halfW = halfH * camera.aspect;
    coreTarget.set(
      coreScreen.x == null ? 0 : ((coreScreen.x / w) * 2 - 1) * halfW,
      coreScreen.y == null ? 0 : -((coreScreen.y / h) * 2 - 1) * halfH,
    );
  }

  window.addEventListener("pointermove", (e) => {
    pointer.set((e.clientX / window.innerWidth) * 2 - 1, -((e.clientY / window.innerHeight) * 2 - 1));
  });

  function resize() {
    const w = window.innerWidth, h = window.innerHeight;
    renderer.setSize(w, h, false);
    composer.setSize(w, h);
    bloom.resolution.set(w, h);
    camera.aspect = w / h;
    // Push the camera back on narrow/portrait screens so the core still fits.
    camera.position.z = w / h < 1 ? 19 : 14;
    camera.updateProjectionMatrix();
    updateCoreTarget();
  }
  window.addEventListener("resize", resize);
  resize();

  const clock = new THREE.Clock();
  const tmp = new THREE.Vector3();

  function tick() {
    const dt = Math.min(clock.getDelta(), 0.05) * (reducedMotion ? 0.35 : 1);
    const t = clock.elapsedTime;

    // Colour + spin easing toward the current state.
    currentColor.lerp(COLORS[state], 1 - Math.pow(0.02, dt));
    spin += (SPIN[state] - spin) * (1 - Math.pow(0.05, dt));
    innerMat.emissive.copy(currentColor);
    shellMat.color.copy(currentColor);
    ringMat.color.copy(currentColor);
    coreLight.color.copy(currentColor);

    pulse *= Math.pow(0.03, dt);
    const breathe = 1 + Math.sin(t * 2) * 0.03 + pulse * 0.25;
    core.position.x += (coreTarget.x - core.position.x) * (1 - Math.pow(0.05, dt));
    core.position.y += (coreTarget.y - core.position.y) * (1 - Math.pow(0.05, dt));
    inner.scale.setScalar(breathe);
    innerMat.emissiveIntensity = 1.4 + Math.sin(t * 3) * 0.2 + pulse * 1.5 + (state === "scanning" ? 0.8 : 0);
    shell.rotation.y += dt * spin * 0.8;
    shell.rotation.x += dt * spin * 0.3;
    rings.forEach((r, i) => (r.rotation.z += dt * spin * (0.4 + i * 0.25) * (i % 2 ? -1 : 1)));
    satellites.forEach((s) => {
      const a = t * s.userData.speed * (0.5 + spin) + s.userData.phase;
      s.position.set(Math.cos(a) * s.userData.r, Math.sin(a) * s.userData.r, 0);
    });

    // Scan band.
    const scanning = state === "scanning";
    scanMat.opacity += ((scanning ? 0.9 : 0) - scanMat.opacity) * (1 - Math.pow(0.01, dt));
    scanBand.position.y = Math.sin(t * 5) * 1.5;
    scanBand.scale.setScalar(Math.sqrt(Math.max(0.05, 1 - (scanBand.position.y / 1.9) ** 2)));

    // Shockwave.
    if (waveT < 1) {
      waveT = Math.min(1, waveT + dt * 0.7);
      wave.position.copy(core.position);
      wave.lookAt(camera.position);
      wave.scale.setScalar(1 + waveT * 9);
      waveMat.opacity = (1 - waveT) * 0.9;
    }

    // Burst.
    if (burstLife > 0) {
      burstLife = Math.max(0, burstLife - dt * 0.6);
      for (let i = 0; i < BURST * 3; i++) {
        burstPos[i] += burstVel[i] * dt;
        burstVel[i] *= Math.pow(0.25, dt);
      }
      burst.position.copy(core.position);
      burstGeo.attributes.position.needsUpdate = true;
      burstMat.opacity = burstLife;
    }

    // Floating envelopes orbit slowly and pick up the state colour.
    intensity += ((state === "idle" ? 0 : 1) - intensity) * (1 - Math.pow(0.1, dt));
    envelopes.forEach((env, i) => {
      const u = env.userData;
      u.angle += u.speed * dt * (1 + spin * 0.6);
      const r = u.radius + (scanning ? -1.2 : 0);
      tmp.set(Math.cos(u.angle) * r, u.height + Math.sin(t * 0.8 + u.bob) * 0.4, Math.sin(u.angle) * r - 2);
      env.position.lerp(tmp.add(core.position), 1 - Math.pow(0.2, dt));
      env.rotation.x += u.spin.x * dt;
      env.rotation.y += u.spin.y * dt;
      env.userData.lineMat.color.copy(COLORS.idle).lerp(currentColor, intensity * (0.5 + 0.5 * Math.sin(t * 2 + i)));
    });

    // Messenger envelope: quadratic bezier from the input box into the core.
    if (messengerT < 1) {
      messengerT = Math.min(1, messengerT + dt * 0.9);
      const k = messengerT, a = (1 - k) ** 2, b = 2 * (1 - k) * k, c = k * k;
      messenger.position.set(
        a * messengerFrom.x + b * messengerCtrl.x + c * core.position.x,
        a * messengerFrom.y + b * messengerCtrl.y + c * core.position.y,
        a * messengerFrom.z + b * messengerCtrl.z + c * core.position.z,
      );
      messenger.rotation.y += dt * 6;
      messenger.scale.setScalar(1.1 * (1 - k * 0.85));
      messenger.userData.lineMat.color.copy(currentColor);
      if (messengerT >= 1) {
        messenger.visible = false;
        pulse = 1;
      }
    }

    // Camera parallax.
    camera.position.x += (pointer.x * 1.6 - camera.position.x) * (1 - Math.pow(0.1, dt));
    camera.position.y += (pointer.y * 1.0 - camera.position.y) * (1 - Math.pow(0.1, dt));
    camera.lookAt(0, 0, 0);
    stars.rotation.y += dt * 0.01;

    composer.render();
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);

  return {
    /** Start the scanning animation; `from` is a screen point (px) the message envelope flies from. */
    scan(from) {
      state = "scanning";
      const ndc = new THREE.Vector3(
        ((from?.x ?? window.innerWidth * 0.25) / window.innerWidth) * 2 - 1,
        -(((from?.y ?? window.innerHeight * 0.6) / window.innerHeight) * 2 - 1),
        0.5,
      ).unproject(camera);
      const dir = ndc.sub(camera.position).normalize();
      messengerFrom.copy(camera.position).addScaledVector(dir, 8);
      messengerCtrl.copy(messengerFrom).lerp(core.position, 0.5).add(new THREE.Vector3(0, 3, 2));
      messenger.position.copy(messengerFrom);
      messenger.visible = true;
      messengerT = 0;
    },
    /** Show the result: red for spam, green for safe. */
    reveal(isSpam) {
      state = isSpam ? "spam" : "safe";
      waveMat.color.copy(COLORS[state]);
      waveT = 0;
      pulse = 1.5;
      fireBurst(COLORS[state]);
    },
    reset() {
      state = "idle";
    },
    /** Small reaction, e.g. while typing. */
    nudge() {
      pulse = Math.min(1, pulse + 0.25);
    },
    /** Move the core so it appears at screen point (x, y) in px, e.g. the free space between panels. */
    setCoreScreen(x, y) {
      coreScreen.x = x;
      coreScreen.y = y;
      updateCoreTarget();
    },
  };
}
