import * as THREE from 'three';

export function createRng(seed = 1337) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function hash2(ix, iy) {
  const n = Math.sin(ix * 127.1 + iy * 311.7) * 43758.5453123;
  return n - Math.floor(n);
}

function valueNoise2D(x, y) {
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  const fx = x - ix;
  const fy = y - iy;
  const ux = fx * fx * (3 - 2 * fx);
  const uy = fy * fy * (3 - 2 * fy);
  const a = hash2(ix, iy);
  const b = hash2(ix + 1, iy);
  const c = hash2(ix, iy + 1);
  const d = hash2(ix + 1, iy + 1);
  return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy;
}

export function fbm2D(x, y, octaves = 4) {
  let v = 0;
  let amp = 0.5;
  let freq = 1;
  for (let i = 0; i < octaves; i++) {
    v += amp * valueNoise2D(x * freq, y * freq);
    freq *= 2.02;
    amp *= 0.5;
  }
  return v;
}

/**
 * Pele cinza clara (#BCC2C7) em 3 escalas hierárquicas determinísticas:
 * 1. Dobras grandes (macro folds)
 * 2. Rugas médias (meso wrinkles)
 * 3. Poros pequenos (micro pores)
 */
export function createCreatureSkinTextures({ size = 512, wet = false, repeatX = 4, repeatY = 3 } = {}) {
  const albedoCanvas = document.createElement('canvas');
  const bumpCanvas = document.createElement('canvas');
  const roughCanvas = document.createElement('canvas');
  albedoCanvas.width = bumpCanvas.width = roughCanvas.width = size;
  albedoCanvas.height = bumpCanvas.height = roughCanvas.height = size;

  const aCtx = albedoCanvas.getContext('2d');
  const bCtx = bumpCanvas.getContext('2d');
  const rCtx = roughCanvas.getContext('2d');

  const aImg = aCtx.createImageData(size, size);
  const bImg = bCtx.createImageData(size, size);
  const rImg = rCtx.createImageData(size, size);

  const rng = createRng(9042);

  // Nível 3: Poros pequenos determinísticos (alta densidade)
  const poreCount = Math.floor(size * size * 0.026);
  const poreMap = new Float32Array(size * size);
  for (let p = 0; p < poreCount; p++) {
    const px = Math.floor(rng() * size);
    const py = Math.floor(rng() * size);
    const radius = 1 + (rng() > 0.65 ? 1 : 0);
    const depth = 0.48 + rng() * 0.52;
    for (let dy = -radius; dy <= radius; dy++) {
      for (let dx = -radius; dx <= radius; dx++) {
        const dist = Math.hypot(dx, dy);
        if (dist <= radius + 0.3) {
          const x = (px + dx + size) % size;
          const y = (py + dy + size) % size;
          const falloff = 1 - dist / (radius + 0.45);
          poreMap[y * size + x] = Math.max(poreMap[y * size + x], falloff * depth);
        }
      }
    }
  }

  for (let y = 0; y < size; y++) {
    const v = y / size;
    for (let x = 0; x < size; x++) {
      const u = x / size;
      const idx = y * size + x;
      const p4 = idx * 4;

      // Nível 1: Dobras grandes (macro folds contínuas e suaves)
      const warp = fbm2D(u * 3.0, v * 3.0, 3) * 0.85;
      const foldWave = Math.sin((u * 4.0 + warp) * Math.PI * 2);
      const macroFold = 0.5 + 0.5 * foldWave;
      const macroGroove = Math.pow(Math.max(0, 1.0 - Math.abs(foldWave) * 1.9), 1.6);

      // Nível 2: Rugas médias (sulcos secundários entrelaçados)
      const wWarp = fbm2D(u * 12.0 + 3.1, v * 12.0 + 7.4, 3);
      const w1 = Math.abs(Math.sin((v * 20.0 + wWarp * 2.4) * Math.PI * 2));
      const w2 = Math.abs(Math.sin((u * 15.0 - wWarp * 1.9) * Math.PI * 2));
      const mesoWrinkle = 0.62 * w1 + 0.38 * w2;
      const mesoCrease = Math.pow(Math.max(0, 1.0 - mesoWrinkle), 1.8);

      // Nível 3: Poros pequenos + micro-textura dérmica
      const microPore = poreMap[idx];
      const microGrain = (hash2(x * 0.77, y * 0.93) - 0.5) * 0.06;

      const height = Math.max(
        0,
        Math.min(1, 0.56 + (macroFold - 0.5) * 0.48 - macroGroove * 0.24 - mesoCrease * 0.22 - microPore * 0.22 + microGrain)
      );

      // Albedo cinza clara (#BCC2C7 base, #757C83 nos sulcos profundos, #D4D9DE nas cristas)
      const occlusion = macroGroove * 0.26 + mesoCrease * 0.16 + microPore * 0.15;
      const mottle = (fbm2D(u * 8.0 + 11.2, v * 8.0 + 4.7, 3) - 0.5) * 13;
      const baseR = 189 + (height - 0.5) * 28 - occlusion * 74 + mottle;
      const baseG = 195 + (height - 0.5) * 28 - occlusion * 72 + mottle;
      const baseB = 200 + (height - 0.5) * 28 - occlusion * 68 + mottle;

      aImg.data[p4] = Math.max(55, Math.min(232, Math.round(baseR)));
      aImg.data[p4 + 1] = Math.max(58, Math.min(236, Math.round(baseG)));
      aImg.data[p4 + 2] = Math.max(62, Math.min(240, Math.round(baseB)));
      aImg.data[p4 + 3] = 255;

      const bVal = Math.max(0, Math.min(255, Math.round(height * 255)));
      bImg.data[p4] = bImg.data[p4 + 1] = bImg.data[p4 + 2] = bVal;
      bImg.data[p4 + 3] = 255;

      const baseRough = wet ? 0.20 : 0.65;
      const rough = Math.max(0.10, Math.min(0.95, baseRough + occlusion * (wet ? 0.36 : 0.24)));
      const rVal = Math.round(rough * 255);
      rImg.data[p4] = rImg.data[p4 + 1] = rImg.data[p4 + 2] = rVal;
      rImg.data[p4 + 3] = 255;
    }
  }

  aCtx.putImageData(aImg, 0, 0);
  bCtx.putImageData(bImg, 0, 0);
  rCtx.putImageData(rImg, 0, 0);

  const setupTex = (canvas, isColor = false) => {
    const tex = new THREE.CanvasTexture(canvas);
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(repeatX, repeatY);
    if (isColor) tex.colorSpace = THREE.SRGBColorSpace;
    tex.needsUpdate = true;
    return tex;
  };

  return {
    map: setupTex(albedoCanvas, true),
    bumpMap: setupTex(bumpCanvas, false),
    roughnessMap: setupTex(roughCanvas, false),
  };
}

/**
 * Textura hiperdetalhada da íris colossal (âmbar antigo + borda azul-ardósia de estilo.md)
 */
export function createEyeIrisTexture(size = 1024) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d');
  const cx = size / 2;
  const cy = size / 2;
  const rMax = size * 0.49;

  // Esclera cinza-marfim úmida
  ctx.fillStyle = '#c5bfb5';
  ctx.fillRect(0, 0, size, size);

  const rng = createRng(7711);
  // Sombreamento sutil nas bordas da esclera
  const scleraShade = ctx.createRadialGradient(cx, cy, rMax * 0.35, cx, cy, rMax * 1.02);
  scleraShade.addColorStop(0, 'rgba(210, 205, 196, 0)');
  scleraShade.addColorStop(0.75, 'rgba(130, 118, 108, 0.25)');
  scleraShade.addColorStop(1, 'rgba(72, 58, 52, 0.65)');
  ctx.fillStyle = scleraShade;
  ctx.fillRect(0, 0, size, size);

  // Vasos capilares sutis na esclera
  for (let i = 0; i < 65; i++) {
    const a = rng() * Math.PI * 2;
    ctx.strokeStyle = `rgba(128, 66, 56, ${0.14 + rng() * 0.16})`;
    ctx.lineWidth = 0.9 + rng() * 1.5;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a) * rMax * 0.99, cy + Math.sin(a) * rMax * 0.99);
    ctx.quadraticCurveTo(
      cx + Math.cos(a + (rng() - 0.5) * 0.2) * rMax * 0.78,
      cy + Math.sin(a + (rng() - 0.5) * 0.2) * rMax * 0.78,
      cx + Math.cos(a + (rng() - 0.5) * 0.15) * rMax * 0.57,
      cy + Math.sin(a + (rng() - 0.5) * 0.15) * rMax * 0.57
    );
    ctx.stroke();
  }

  // Íris monumental (eixo âmbar-ouro #C2965B + azul-ardósia #3A4F63 de estilo.md)
  const irisGrad = ctx.createRadialGradient(cx, cy, rMax * 0.10, cx, cy, rMax * 0.56);
  irisGrad.addColorStop(0.0, '#090a0c');
  irisGrad.addColorStop(0.28, '#090a0c');
  irisGrad.addColorStop(0.35, '#c69a5e'); // anel interno âmbar quente
  irisGrad.addColorStop(0.58, '#8a6d4b'); // ocre médio
  irisGrad.addColorStop(0.80, '#3e5163'); // transição azul-ardósia (#4B627A)
  irisGrad.addColorStop(0.94, '#182430'); // anel limbal profundo
  irisGrad.addColorStop(1.0, 'rgba(20, 30, 40, 0)');
  ctx.fillStyle = irisGrad;
  ctx.beginPath();
  ctx.arc(cx, cy, rMax * 0.56, 0, Math.PI * 2);
  ctx.fill();

  // Fibras orgânicas da íris (criptas e estrias)
  for (let i = 0; i < 620; i++) {
    const a = (i / 620) * Math.PI * 2 + (rng() - 0.5) * 0.015;
    const r0 = rMax * (0.19 + rng() * 0.05);
    const r1 = rMax * (0.45 + rng() * 0.08);
    const pick = rng();
    ctx.strokeStyle =
      pick < 0.55
        ? `rgba(222, 186, 132, ${0.12 + rng() * 0.25})`
        : pick < 0.82
        ? `rgba(52, 76, 98, ${0.16 + rng() * 0.24})`
        : `rgba(28, 22, 16, ${0.18 + rng() * 0.22})`;
    ctx.lineWidth = 0.8 + rng() * 2.0;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0);
    ctx.lineTo(cx + Math.cos(a + (rng() - 0.5) * 0.03) * r1, cy + Math.sin(a + (rng() - 0.5) * 0.03) * r1);
    ctx.stroke();
  }

  // Pupila elíptica levemente horizontal (estética cetáceo/abissal)
  ctx.fillStyle = '#040507';
  ctx.beginPath();
  ctx.ellipse(cx, cy, rMax * 0.20, rMax * 0.185, 0, 0, Math.PI * 2);
  ctx.fill();

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

/**
 * Malha paramétrica esculpida de corpo cetáceo/leviatã ao longo do eixo Z
 * (zero pinching no focinho, dobras grandes orgânicas, crista dorsal, boca e arcada ocular)
 */
function buildSculptedBodyGeometry() {
  const zSegs = 96;
  const rSegs = 72;
  const geo = new THREE.BufferGeometry();
  const positions = [];
  const uvs = [];
  const indices = [];

  // t in [0, 1]: 0 = ponta do focinho (+26m), 1 = base da cauda (-38m)
  for (let iz = 0; iz <= zSegs; iz++) {
    const t = iz / zSegs;
    const z = 26.0 - t * 64.0;

    // Envoltória de largura (tronco central robusto ~21m; nadadeiras completam os 40m totais)
    const frontProfile = Math.pow(Math.sin(Math.min(1, t / 0.42) * Math.PI * 0.5), 0.58);
    const backTaper = t <= 0.38 ? 1.0 : Math.pow(Math.max(0.04, 1 - (t - 0.38) / 0.65), 1.08);
    const rx = 10.6 * frontProfile * backTaper + (t > 0.96 ? 0.12 : 0);

    // Envoltória vertical (dorso sobe até ~12.8m acima da base de flutuação)
    const ryTop = (9.6 * frontProfile * Math.pow(Math.max(0.08, 1 - Math.max(0, t - 0.32) / 0.72), 0.95)) + 0.1;
    const ryBot = (5.4 * frontProfile * Math.pow(Math.max(0.08, 1 - Math.max(0, t - 0.35) / 0.68), 1.05)) + 0.1;

    // Curvatura natural da espinha (leve arco dorsal)
    const spineY = Math.sin(t * Math.PI) * 2.2 - t * 1.4;

    for (let ir = 0; ir <= rSegs; ir++) {
      const s = ir / rSegs;
      const theta = s * Math.PI * 2; // 0=+X, PI/2=+Y(topo), PI=-X, 3PI/2=-Y(ventre)
      const ct = Math.cos(theta);
      const st = Math.sin(theta);

      let x = ct * rx;
      let y = spineY + (st >= 0 ? st * ryTop : st * ryBot);

      // Achatamento sutil da cabeça/focinho e bojo largo nos flancos
      if (t < 0.25 && st > 0) {
        y -= Math.pow(st, 2) * (1 - t / 0.25) * 1.1;
      }

      // Crista dorsal / manto dérmico orgânico (como na ficha conceitual!)
      if (t > 0.16 && t < 0.78 && st > 0.35) {
        const mantleEnv = Math.sin(((t - 0.16) / 0.62) * Math.PI);
        const edgeAng = Math.abs(ct);
        const mantleLift = Math.exp(-Math.pow((edgeAng - 0.38) / 0.22, 2)) * 0.95 + Math.exp(-Math.pow(edgeAng / 0.22, 2)) * 1.25;
        const ripple = 0.85 + 0.15 * Math.sin(z * 0.75);
        y += mantleLift * mantleEnv * ripple * Math.pow(st, 1.5);
      }

      // Linha de boca sutil no terço frontal
      if (t < 0.26 && st < 0.08 && st > -0.22) {
        const mouthEnv = Math.sin((t / 0.26) * Math.PI);
        const groove = Math.exp(-Math.pow((st + 0.06) / 0.07, 2)) * 0.65 * mouthEnv;
        x -= Math.sign(x || 1) * groove * 0.8;
        y -= groove * 0.25;
      }

      // DOBRAS GRANDES ESCULPIDAS (Nível 1 - Macro) nos flancos, pescoço e dorso
      const foldEnv = Math.sin(t * Math.PI);
      const foldFreq = z * 0.44 + Math.abs(ct) * 2.1;
      const macroFold = (Math.sin(foldFreq) * 0.42 + Math.sin(foldFreq * 1.85 + 0.9) * 0.18) * foldEnv;
      x += ct * macroFold * 0.72;
      y += st * macroFold * 0.46;

      // Arcada supraorbital proeminente + cavidade ocular em z ~ 14.5m, lateral-frontal
      const dEye = Math.hypot((z - 14.8) / 3.4, (Math.abs(x) - 8.4) / 2.6, (y - 3.6) / 2.4);
      if (dEye < 1.35) {
        const brow = Math.exp(-Math.pow((dEye - 0.92) / 0.26, 2)) * 1.05;
        const socket = Math.exp(-Math.pow(dEye / 0.48, 2)) * 0.85;
        y += brow * (y > 3.5 ? 0.85 : -0.25);
        x += Math.sign(x || 1) * (brow * 0.65 - socket * 1.15);
      }

      // Micro-variação orgânica na superfície
      const organic = (fbm2D(t * 7.5 + 1.2, s * 6.0 + 3.4, 3) - 0.5) * 0.35 * foldEnv;
      x += ct * organic;
      y += st * organic;

      positions.push(x, y, z);
      uvs.push(t * 2.4, s * 2.0);
    }
  }

  for (let iz = 0; iz < zSegs; iz++) {
    for (let ir = 0; ir < rSegs; ir++) {
      const a = iz * (rSegs + 1) + ir;
      const b = a + (rSegs + 1);
      const c = b + 1;
      const d = a + 1;
      indices.push(a, b, d);
      indices.push(b, c, d);
    }
  }

  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

/**
 * Nadadeira peitoral esculpida (estende a envergadura exata do corpo para 40,0 m: -20 m a +20 m)
 */
function buildFlipperGeometry(side = 1) {
  const geo = new THREE.SphereGeometry(1, 36, 24);
  const pos = geo.attributes.position;
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    // u along span [0..1]
    const spanT = (v.x * side + 1) * 0.5;
    const len = 13.8; // sai do flanco (~7.2m) até exatamente 20.0m!
    const chord = 5.4 * Math.sin(Math.pow(spanT, 0.65) * Math.PI) + 0.9 * (1 - spanT);
    const thick = 1.45 * Math.pow(1 - spanT * 0.82, 1.15);

    const x = side * (6.2 + spanT * len);
    const z = v.z * chord - spanT * 6.8 + Math.sin(spanT * Math.PI) * 1.1;
    const y = v.y * thick - 1.4 - spanT * 1.65 + Math.sin(spanT * Math.PI) * 0.55;
    pos.setXYZ(i, x, y, z);
  }
  geo.computeVertexNormals();
  return geo;
}

/**
 * Nadadeira caudal (fluke) orgânica
 */
function buildTailFlukeGeometry() {
  const geo = new THREE.SphereGeometry(1, 36, 20);
  const pos = geo.attributes.position;
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    const ax = Math.abs(v.x);
    const x = v.x * 10.5;
    const z = -37.2 + v.z * (3.2 * (1 - ax * 0.65)) - ax * ax * 4.2;
    const y = -1.2 + v.y * (0.85 * (1 - ax * 0.72)) + ax * 0.5;
    pos.setXYZ(i, x, y, z);
  }
  geo.computeVertexNormals();
  return geo;
}

export function buildColossalCreature({ wet = false, textureSize = 512 } = {}) {
  const root = new THREE.Group();
  root.name = 'LeviataColossal40m';

  const skinMaps = createCreatureSkinTextures({ size: textureSize, wet, repeatX: 4, repeatY: 3 });
  const skinMat = new THREE.MeshStandardMaterial({
    map: skinMaps.map,
    bumpMap: skinMaps.bumpMap,
    bumpScale: wet ? 0.52 : 0.44,
    roughnessMap: skinMaps.roughnessMap,
    roughness: 1.0,
    metalness: 0.04,
  });

  const bodyMesh = new THREE.Mesh(buildSculptedBodyGeometry(), skinMat);
  bodyMesh.castShadow = true;
  bodyMesh.receiveShadow = true;
  root.add(bodyMesh);

  for (const side of [1, -1]) {
    const flipper = new THREE.Mesh(buildFlipperGeometry(side), skinMat);
    flipper.castShadow = true;
    flipper.receiveShadow = true;
    root.add(flipper);
  }

  const fluke = new THREE.Mesh(buildTailFlukeGeometry(), skinMat);
  fluke.castShadow = true;
  fluke.receiveShadow = true;
  root.add(fluke);

  // Olhos colossais encaixados nas órbitas laterais-frontais (2,8 m de abertura)
  const irisTex = createEyeIrisTexture(1024);
  const eyeMat = new THREE.MeshPhysicalMaterial({
    map: irisTex,
    roughness: 0.05,
    metalness: 0.02,
    clearcoat: 1.0,
    clearcoatRoughness: 0.03,
    reflectivity: 0.96,
  });

  const lidMaps = createCreatureSkinTextures({ size: textureSize, wet, repeatX: 2, repeatY: 2 });
  const lidMat = new THREE.MeshStandardMaterial({
    map: lidMaps.map,
    bumpMap: lidMaps.bumpMap,
    bumpScale: wet ? 0.45 : 0.36,
    roughnessMap: lidMaps.roughnessMap,
    roughness: 1.0,
    metalness: 0.04,
  });

  const eyes = [];
  for (const side of [1, -1]) {
    const eyeRig = new THREE.Group();
    eyeRig.position.set(side * 7.85, 3.65, 14.9);
    eyeRig.rotation.y = side * 1.05; // voltado para lateral/frente
    root.add(eyeRig);

    // Anel dérmico orbital (integra a pálpebra suavemente à cabeça)
    const orbitalRing = new THREE.Mesh(new THREE.TorusGeometry(1.52, 0.42, 16, 36), lidMat);
    orbitalRing.scale.set(1.18, 0.86, 0.85);
    orbitalRing.position.z = -0.15;
    eyeRig.add(orbitalRing);

    // Globo ocular
    const eyeball = new THREE.Mesh(new THREE.SphereGeometry(1.38, 40, 32), eyeMat);
    eyeball.rotation.y = -Math.PI / 2;
    eyeRig.add(eyeball);

    // Pálpebra superior pesada com dobras
    const upperLid = new THREE.Mesh(
      new THREE.SphereGeometry(1.49, 32, 20, 0, Math.PI * 2, 0, Math.PI * 0.56),
      lidMat
    );
    upperLid.castShadow = true;
    eyeRig.add(upperLid);

    // Pálpebra inferior
    const lowerLid = new THREE.Mesh(
      new THREE.SphereGeometry(1.47, 32, 20, 0, Math.PI * 2, Math.PI * 0.44, Math.PI * 0.56),
      lidMat
    );
    lowerLid.castShadow = true;
    eyeRig.add(lowerLid);

    eyes.push({ rig: eyeRig, eyeball, upperLid, lowerLid, side });
  }

  // Garante largura total exata de 40,00 m (x in [-20, +20])
  const box = new THREE.Box3().setFromObject(root);
  const currentW = box.max.x - box.min.x;
  if (currentW > 0.1) {
    root.scale.x = 40.0 / currentW;
  }

  root.userData.setEyes = (openAmount = 0.65, lookYaw = 0, lookPitch = 0) => {
    const open = Math.max(0, Math.min(1, openAmount));
    for (const e of eyes) {
      e.upperLid.rotation.x = -0.14 - open * 0.86;
      e.lowerLid.rotation.x = 0.14 + open * 0.52;
      e.eyeball.rotation.y = -Math.PI / 2 + lookYaw;
      e.eyeball.rotation.z = lookPitch;
    }
  };
  root.userData.setEyes(0.65, 0, 0);

  return { group: root, skinMat, lidMat, eyeMat, eyes, skinMaps, lidMaps };
}

export function buildSmallRaft() {
  const raft = new THREE.Group();
  raft.name = 'BalsaPequena3_5m';

  const woodMat = new THREE.MeshStandardMaterial({
    color: '#6b4f36',
    roughness: 0.78,
    metalness: 0.02,
  });
  const ropeMat = new THREE.MeshStandardMaterial({
    color: '#a38d72',
    roughness: 0.9,
  });
  const clothMat = new THREE.MeshStandardMaterial({
    color: '#d2c3ad',
    roughness: 0.85,
    side: THREE.DoubleSide,
  });

  for (let i = 0; i < 7; i++) {
    const log = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.17, 3.5, 10), woodMat);
    log.rotation.x = Math.PI / 2;
    log.position.set((i - 3) * 0.35, 0.08, 0);
    log.castShadow = true;
    log.receiveShadow = true;
    raft.add(log);
  }

  for (const zOff of [-1.05, 1.05]) {
    const beam = new THREE.Mesh(new THREE.BoxGeometry(2.55, 0.14, 0.18), woodMat);
    beam.position.set(0, 0.23, zOff);
    beam.castShadow = true;
    raft.add(beam);
    const rope = new THREE.Mesh(new THREE.TorusGeometry(0.18, 0.03, 6, 12), ropeMat);
    rope.position.set(0, 0.2, zOff);
    raft.add(rope);
  }

  const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.065, 2.35, 8), woodMat);
  mast.position.set(0.1, 1.2, -0.2);
  mast.castShadow = true;
  raft.add(mast);

  const sail = new THREE.Mesh(new THREE.PlaneGeometry(1.18, 1.38, 6, 6), clothMat);
  sail.position.set(0.1, 1.52, -0.1);
  sail.rotation.y = 0.24;
  sail.castShadow = true;
  raft.add(sail);

  // Pequena lanterna quente na proa (eco cromático #F2CFA8 de estilo.md)
  const lantern = new THREE.Mesh(
    new THREE.SphereGeometry(0.11, 10, 10),
    new THREE.MeshBasicMaterial({ color: '#ffcf86' })
  );
  lantern.position.set(-0.75, 0.72, 1.15);
  raft.add(lantern);

  const lanternLight = new THREE.PointLight('#ffbd6b', 2.2, 9.0, 1.8);
  lanternLight.position.copy(lantern.position);
  raft.add(lanternLight);

  const cloakMat = new THREE.MeshStandardMaterial({ color: '#473428', roughness: 0.86 });
  const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.26, 1.15, 10), cloakMat);
  torso.position.set(0.45, 0.82, 0.35);
  torso.castShadow = true;
  raft.add(torso);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.14, 10, 10), new THREE.MeshStandardMaterial({ color: '#c9a98c', roughness: 0.7 }));
  head.position.set(0.45, 1.54, 0.35);
  raft.add(head);

  return raft;
}
