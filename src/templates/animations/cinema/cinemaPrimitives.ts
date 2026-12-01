import {
  CanvasSceneContext,
  clamp,
  finiteOr,
  prng,
  sanitizeSceneContext,
  smoothstep,
  withAlpha,
} from "../mathUtils";

/**
 * NEXUS Sinema Motoru — Ortak Film Primitifleri (Faz 1 · Görev #4)
 * ================================================================
 * 37k satırlık eski backgroundEngines.ts arşivinden bağımsız, temiz, fotoğrafik
 * ("screen" harmanlamalı, aşırı pozlamasız, %100 Hanefî fıkhına uygun figürsüz)
 * 2D sinema katman yardımcıları.
 */

export interface CinemaSceneInput {
  ctx: CanvasRenderingContext2D;
  W: number;
  H: number;
  t: number;
  p: number;
  seed: number;
  horizonY: number;
  cTop: string;
  cMid: string;
  cBot: string;
  cAccent: string;
  cGlow: string;
  colA: string;
  colB: string;
  speakBoost: number;
  rand: () => number;
}

export interface FourActCurve {
  /** 0.00 -> 0.25: Sahne açılış nefesi ve mekan kurulumu */
  opening: number;
  /** 0.20 -> 0.65: Dramatik ışık/hareket yükselişi */
  build: number;
  /** 0.55 -> 0.88: Duygusal ve görsel zirve */
  climax: number;
  /** 0.82 -> 1.00: Sonraki sahneye yumuşak geçiş dinginliği */
  settle: number;
}

export function clamp01(v: number): number {
  return clamp(v, 0, 1);
}

export function easeInOut(u: number): number {
  const x = clamp01(u);
  return x * x * (3 - 2 * x);
}

export function sceneActs(p: number): FourActCurve {
  return {
    opening: smoothstep(0.0, 0.25, p),
    build: smoothstep(0.18, 0.68, p),
    climax: smoothstep(0.52, 0.88, p),
    settle: smoothstep(0.82, 1.0, p),
  };
}

export function makeCinemaInput(
  sc: CanvasSceneContext,
  colA?: string,
  colB?: string
): CinemaSceneInput {
  const safeSc = sanitizeSceneContext(sc);
  return {
    ctx: safeSc.ctx,
    W: safeSc.W,
    H: safeSc.H,
    t: safeSc.t,
    p: safeSc.p,
    seed: safeSc.seed,
    horizonY: safeSc.horizonY,
    cTop: safeSc.cTop,
    cMid: safeSc.cMid,
    cBot: safeSc.cBot,
    cAccent: safeSc.cAccent,
    cGlow: safeSc.cGlow,
    colA: colA || safeSc.cAccent,
    colB: colB || safeSc.cGlow,
    speakBoost: safeSc.speakBoost,
    rand: prng(safeSc.seed + 709),
  };
}

/** Çok duraklı fotoğrafik gökyüzü ve ufuk gradyanı */
export function drawAtmosphericSky(
  ctx: CanvasRenderingContext2D,
  W: number,
  H: number,
  horizonY: number,
  zenithColor: string,
  midColor: string,
  horizonColor: string,
  groundColor: string
): void {
  const safeW = Math.max(1, finiteOr(W, 1080));
  const safeH = Math.max(1, finiteOr(H, 1920));
  const safeHorizonY = clamp(finiteOr(horizonY, safeH * 0.58), 1, safeH);
  const sky = ctx.createLinearGradient(0, 0, 0, safeH);
  const hStop = clamp(safeHorizonY / safeH, 0.35, 0.82);
  sky.addColorStop(0, zenithColor || "#050a18");
  sky.addColorStop(hStop * 0.58, midColor || "#0d1b38");
  sky.addColorStop(hStop, horizonColor || "#102a43");
  sky.addColorStop(1, groundColor || "#02050d");
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, safeW, safeH);
}

/** Fotoğrafik "screen" harmanlamalı radyal ışık hâlesi (neon beyaz patlamasını engeller) */
export function drawScreenGlow(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  innerR: number,
  outerR: number,
  coreColor: string,
  edgeColor: string,
  coreAlpha: number = 0.36,
  midAlpha: number = 0.14
): void {
  const sx = finiteOr(x, 0);
  const sy = finiteOr(y, 0);
  const sIn = Math.max(0.5, finiteOr(innerR, 1));
  const sOut = Math.max(sIn + 2, finiteOr(outerR, sIn + 2));
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  const g = ctx.createRadialGradient(sx, sy, sIn, sx, sy, sOut);
  g.addColorStop(0, withAlpha(coreColor, coreAlpha));
  g.addColorStop(0.48, withAlpha(edgeColor, midAlpha));
  g.addColorStop(1, "transparent");
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(sx, sy, sOut, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

/** Hacimsel ışık huzmesi ("screen" modunda yumuşak şafak / pencere / nur ışını) */
export function drawVolumetricShaft(
  ctx: CanvasRenderingContext2D,
  xTop: number,
  yTop: number,
  wTop: number,
  xBot: number,
  yBot: number,
  wBot: number,
  color: string,
  alpha: number = 0.22
): void {
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  const grad = ctx.createLinearGradient(xTop, yTop, xBot, yBot);
  grad.addColorStop(0, withAlpha(color, alpha));
  grad.addColorStop(0.65, withAlpha(color, alpha * 0.38));
  grad.addColorStop(1, "transparent");
  ctx.fillStyle = grad;
  ctx.beginPath();
  ctx.moveTo(xTop - wTop * 0.5, yTop);
  ctx.lineTo(xTop + wTop * 0.5, yTop);
  ctx.lineTo(xBot + wBot * 0.5, yBot);
  ctx.lineTo(xBot - wBot * 0.5, yBot);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

/** Çok derinlikli gece yıldız tarlası (sıcak/soğuk yıldız renk sıcaklığı + nazik titreşim) */
export function drawStarfield(
  ctx: CanvasRenderingContext2D,
  W: number,
  maxY: number,
  t: number,
  seed: number,
  count: number = 70,
  opacity: number = 0.78
): void {
  const rnd = prng(seed + 419);
  for (let i = 0; i < count; i++) {
    const x = rnd() * W;
    const y = rnd() * maxY;
    const r = 0.65 + rnd() * 1.45;
    const speed = 0.8 + rnd() * 2.1;
    const phase = rnd() * Math.PI * 2;
    const tw = 0.35 + 0.65 * (0.5 + 0.5 * Math.sin(t * speed + phase));
    const tint = i % 7 === 0 ? "#fde68a" : i % 5 === 0 ? "#bae6fd" : "#f8fafc";
    ctx.fillStyle = withAlpha(tint, tw * opacity * (1 - (y / Math.max(1, maxY)) * 0.35));
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }
}

/** Sivri İslâmî mimari kemer yolu (revak, eyvan, pencere ve taçkapılar için) */
export function tracePointedArch(
  ctx: CanvasRenderingContext2D,
  cx: number,
  baseY: number,
  width: number,
  height: number
): void {
  const half = width * 0.5;
  const springY = baseY - height * 0.58;
  const apexY = baseY - height;
  ctx.beginPath();
  ctx.moveTo(cx - half, baseY);
  ctx.lineTo(cx - half, springY);
  ctx.quadraticCurveTo(cx - half * 0.92, apexY + height * 0.16, cx, apexY);
  ctx.quadraticCurveTo(cx + half * 0.92, apexY + height * 0.16, cx + half, springY);
  ctx.lineTo(cx + half, baseY);
  ctx.closePath();
}

/** Çok katmanlı ufuk dağ / kumul silueti (hava perspektifli derinlik) */
export function drawHorizonRidges(
  ctx: CanvasRenderingContext2D,
  W: number,
  H: number,
  baseY: number,
  layers: number,
  seed: number,
  farColor: string,
  nearColor: string,
  parallaxX: number = 0
): void {
  for (let l = 0; l < layers; l++) {
    const depth = l / Math.max(1, layers - 1);
    const y0 = baseY - (layers - 1 - l) * 44;
    const amp = 26 + l * 14;
    const freq = 0.0028 + l * 0.0009;
    ctx.beginPath();
    ctx.moveTo(0, H);
    for (let x = 0; x <= W; x += 24) {
      const px = x + parallaxX * (0.25 + depth * 0.75);
      const ridge =
        Math.sin(px * freq + seed * 0.3 + l * 2.1) * amp +
        Math.cos(px * freq * 2.3 + l * 1.4) * (amp * 0.32);
      ctx.lineTo(x, y0 + ridge);
    }
    ctx.lineTo(W, H);
    ctx.closePath();
    ctx.fillStyle = l === layers - 1 ? nearColor : withAlpha(farColor, 0.35 + depth * 0.55);
    ctx.fill();
  }
}

/** Zincirli geleneksel kandil (sıcak titreyen iç alev + fotoğrafik screen hâlesi) */
export function drawHangingLantern(
  ctx: CanvasRenderingContext2D,
  x: number,
  topY: number,
  cordLen: number,
  scale: number,
  t: number,
  phase: number,
  glowColor: string = "#fde68a"
): void {
  const sway = Math.sin(t * 1.15 + phase) * (5 * scale);
  const lx = x + sway;
  const ly = topY + cordLen;
  const flicker = 0.86 + 0.14 * Math.sin(t * 6.3 + phase * 2.1);

  ctx.save();
  ctx.strokeStyle = "rgba(212, 175, 55, 0.55)";
  ctx.lineWidth = Math.max(1.2, 1.8 * scale);
  ctx.beginPath();
  ctx.moveTo(x, topY);
  ctx.lineTo(lx, ly - 16 * scale);
  ctx.stroke();

  // Dış sıcak hâle (screen)
  drawScreenGlow(ctx, lx, ly + 4 * scale, 4 * scale, 72 * scale * flicker, "#fef3c7", glowColor, 0.44 * flicker, 0.18 * flicker);

  // Pirinç kapak & fener gövdesi
  ctx.fillStyle = "#1c140d";
  ctx.strokeStyle = "rgba(245, 198, 92, 0.65)";
  ctx.lineWidth = 1.4 * scale;
  ctx.beginPath();
  ctx.moveTo(lx, ly - 18 * scale);
  ctx.lineTo(lx + 11 * scale, ly - 6 * scale);
  ctx.lineTo(lx + 9 * scale, ly + 18 * scale);
  ctx.lineTo(lx, ly + 25 * scale);
  ctx.lineTo(lx - 9 * scale, ly + 18 * scale);
  ctx.lineTo(lx - 11 * scale, ly - 6 * scale);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // İç cam sıcak alev
  ctx.fillStyle = withAlpha("#fef3c7", 0.85 * flicker);
  ctx.beginPath();
  ctx.ellipse(lx, ly + 5 * scale, 5.5 * scale, 9 * scale, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

// ============================================================================
// FAZ 1 · GÖREV #5: 3-NOKTA SİNEMA IŞIĞI, ATMOSFERİK DERİNLİK SİSİ,
// HAREKETLİ KUM/DUMAN VE ÖN-PLAN DOF SİLUET ÇERÇEVESİ
// ============================================================================

export interface ThreePointLightOptions {
  keyX: number;
  keyY: number;
  keyColor: string;
  keyRadius: number;
  keyAlpha?: number;
  fillX: number;
  fillY: number;
  fillColor: string;
  fillRadius: number;
  fillAlpha?: number;
  rimX: number;
  rimY: number;
  rimColor: string;
  rimRadius: number;
  rimAlpha?: number;
}

/** Gerçek sinematografik 3-nokta aydınlatma (Key + Fill + Rim, fotoğrafik "screen" harmanlama) */
export function drawThreePointLighting(
  ctx: CanvasRenderingContext2D,
  W: number,
  H: number,
  opts: ThreePointLightOptions
): void {
  ctx.save();
  ctx.globalCompositeOperation = "screen";

  // 1. Key Light (Ana yönlü sıcak/altın kaynak)
  const keyA = clamp(opts.keyAlpha ?? 0.28, 0, 0.48);
  const keyG = ctx.createRadialGradient(opts.keyX, opts.keyY, 18, opts.keyX, opts.keyY, Math.max(40, opts.keyRadius));
  keyG.addColorStop(0, withAlpha(opts.keyColor, keyA));
  keyG.addColorStop(0.52, withAlpha(opts.keyColor, keyA * 0.36));
  keyG.addColorStop(1, "transparent");
  ctx.fillStyle = keyG;
  ctx.fillRect(0, 0, W, H);

  // 2. Fill Light (Gölge derinliğini yumuşatan soğuk/atmosferik dolgu)
  const fillA = clamp(opts.fillAlpha ?? 0.14, 0, 0.32);
  const fillG = ctx.createRadialGradient(opts.fillX, opts.fillY, 24, opts.fillX, opts.fillY, Math.max(40, opts.fillRadius));
  fillG.addColorStop(0, withAlpha(opts.fillColor, fillA));
  fillG.addColorStop(0.6, withAlpha(opts.fillColor, fillA * 0.32));
  fillG.addColorStop(1, "transparent");
  ctx.fillStyle = fillG;
  ctx.fillRect(0, 0, W, H);

  // 3. Rim / Back Light (Mimari ve ufuk kontur ayrımı)
  const rimA = clamp(opts.rimAlpha ?? 0.24, 0, 0.44);
  const rimG = ctx.createRadialGradient(opts.rimX, opts.rimY, 10, opts.rimX, opts.rimY, Math.max(40, opts.rimRadius));
  rimG.addColorStop(0, withAlpha(opts.rimColor, rimA));
  rimG.addColorStop(0.45, withAlpha(opts.rimColor, rimA * 0.4));
  rimG.addColorStop(1, "transparent");
  ctx.fillStyle = rimG;
  ctx.fillRect(0, 0, W, H);

  ctx.restore();
}

/** Çok-bantlı atmosferik derinlik sisi (hava perspektifi + yatay süzülme) */
export function drawAtmosphericDepthHaze(
  ctx: CanvasRenderingContext2D,
  W: number,
  H: number,
  horizonY: number,
  hazeColor: string,
  density: number = 0.34,
  t: number = 0,
  driftSpeed: number = 14
): void {
  const safeDensity = clamp(density, 0.04, 0.65);
  ctx.save();
  // Dikey hava perspektifi perdesi
  const bandTop = Math.max(0, horizonY - H * 0.22);
  const bandBot = Math.min(H, horizonY + H * 0.24);
  const hazeG = ctx.createLinearGradient(0, bandTop, 0, bandBot);
  hazeG.addColorStop(0, "transparent");
  hazeG.addColorStop(0.46, withAlpha(hazeColor, safeDensity));
  hazeG.addColorStop(0.72, withAlpha(hazeColor, safeDensity * 0.62));
  hazeG.addColorStop(1, "transparent");
  ctx.fillStyle = hazeG;
  ctx.fillRect(0, bandTop, W, bandBot - bandTop);

  // Yatay akan 4 katmanlı sis şeritleri
  ctx.globalCompositeOperation = "screen";
  for (let b = 0; b < 4; b++) {
    const dir = b % 2 === 0 ? 1 : -1;
    const cx = (((b * 340 + dir * t * (driftSpeed + b * 4)) % (W + 420)) + (W + 420)) % (W + 420) - 210;
    const cy = horizonY - 58 + b * 44 + Math.sin(t * 0.5 + b) * 10;
    const rx = 250 + b * 55;
    const ry = 42 + b * 12;
    const wisp = ctx.createRadialGradient(cx, cy, 12, cx, cy, rx);
    wisp.addColorStop(0, withAlpha(hazeColor, safeDensity * 0.36));
    wisp.addColorStop(0.55, withAlpha(hazeColor, safeDensity * 0.14));
    wisp.addColorStop(1, "transparent");
    ctx.fillStyle = wisp;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(1, ry / rx);
    ctx.beginPath();
    ctx.arc(0, 0, rx, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }
  ctx.restore();
}

export interface DustAndSmokeOptions {
  mode: "desert_dust" | "incense_smoke" | "extinguished_fire_smoke" | "sacred_motes";
  color: string;
  secondaryColor?: string;
  density?: number;
  windX?: number;
  riseSpeed?: number;
  originX?: number;
  originY?: number;
}

/** Hareketli hacimsel kum, tütsü/ocak dumanı ve ışık yakalayan toz zerreleri */
export function drawDriftingDustAndSmoke(
  ctx: CanvasRenderingContext2D,
  W: number,
  H: number,
  t: number,
  seed: number,
  opts: DustAndSmokeOptions
): void {
  const rnd = prng(seed + 911);
  const dens = clamp(opts.density ?? 0.65, 0.1, 1.0);
  const wind = opts.windX ?? (opts.mode === "desert_dust" ? 42 : 12);
  const rise = opts.riseSpeed ?? (opts.mode === "desert_dust" ? 8 : 34);
  const sec = opts.secondaryColor || "#fde68a";

  ctx.save();
  // 1. Organik duman/kum bulutu lobları
  const lobeCount = opts.mode === "sacred_motes" ? 4 : 9;
  for (let i = 0; i < lobeCount; i++) {
    const u = rnd();
    const phase = rnd() * Math.PI * 2;
    const cycle = (t * (rise * 0.008 + 0.06) + u) % 1;
    let lx: number;
    let ly: number;
    if (opts.mode === "extinguished_fire_smoke" || opts.mode === "incense_smoke") {
      const ox = opts.originX ?? W * 0.5;
      const oy = opts.originY ?? H * 0.72;
      lx = ox + Math.sin(t * 0.9 + phase + cycle * 4.2) * (35 + cycle * 110) + wind * cycle * 0.9;
      ly = oy - cycle * (H * 0.48);
    } else {
      lx = (((rnd() * W + t * wind * (0.55 + (i % 3) * 0.25)) % (W + 260)) + (W + 260)) % (W + 260) - 130;
      ly = H * (0.35 + rnd() * 0.52) + Math.sin(t * 0.7 + phase) * 22;
    }
    const radius = (55 + rnd() * 95) * (0.7 + cycle * 0.8);
    const fade = Math.sin(cycle * Math.PI);
    const g = ctx.createRadialGradient(lx, ly, 4, lx, ly, radius);
    g.addColorStop(0, withAlpha(opts.color, fade * 0.16 * dens));
    g.addColorStop(0.55, withAlpha(opts.color, fade * 0.07 * dens));
    g.addColorStop(1, "transparent");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(lx, ly, radius, 0, Math.PI * 2);
    ctx.fill();
  }

  // 2. Işık hüzmesinde parıldayan ince toz / kum / kıvılcım zerreleri
  ctx.globalCompositeOperation = "screen";
  const moteCount = Math.round(38 * dens);
  for (let m = 0; m < moteCount; m++) {
    const bx = rnd() * W;
    const by = rnd() * H;
    const sp = 0.45 + rnd() * 1.1;
    const mx = (((bx + t * wind * sp + Math.sin(t * 1.1 + m) * 18) % W) + W) % W;
    const my = (((by - t * rise * sp + Math.cos(t * 0.9 + m * 1.7) * 12) % H) + H) % H;
    const rad = 0.9 + (m % 4) * 0.55;
    const shimmer = 0.32 + 0.68 * (0.5 + 0.5 * Math.sin(t * 2.4 + m * 1.3));
    ctx.fillStyle = withAlpha(m % 3 === 0 ? sec : opts.color, shimmer * 0.52 * dens);
    ctx.beginPath();
    ctx.arc(mx, my, rad, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
}

export type ForegroundFramingStyle =
  | "arch_frame"
  | "cave_mouth"
  | "palm_fronds"
  | "stone_parapet"
  | "courtyard_columns";

/** Ön-plan DOF (alan derinliği) siluet çerçevesi — figürsüz, güçlü 3B kamera derinliği sağlar */
export function drawForegroundFramingSilhouette(
  ctx: CanvasRenderingContext2D,
  W: number,
  H: number,
  style: ForegroundFramingStyle,
  parallaxX: number = 0,
  silhouetteColor: string = "#04060d",
  rimLightColor: string = "#f59e0b"
): void {
  const px = parallaxX * 1.28;
  ctx.save();

  if (style === "arch_frame") {
    // İki üst köşeyi zarifçe saran geniş taş kemer çerçevesi (yan sokak/ev mimarisini kapatmaz)
    ctx.fillStyle = silhouetteColor;
    ctx.beginPath();
    ctx.rect(0, 0, W, H);
    tracePointedArch(ctx, W * 0.5 + px * 0.25, H * 1.12, W * 1.16, H * 1.09);
    ctx.fill("evenodd");
    ctx.strokeStyle = withAlpha(rimLightColor, 0.24);
    ctx.lineWidth = 2.5;
    tracePointedArch(ctx, W * 0.5 + px * 0.25, H * 1.12, W * 1.16, H * 1.09);
    ctx.stroke();
  } else if (style === "cave_mouth") {
    // Hira / Sevr mağarası organik ön-plan kaya çerçevesi (sıfır figür)
    ctx.fillStyle = silhouetteColor;
    // Sol kaya duvarı
    ctx.beginPath();
    ctx.moveTo(-40, -20);
    ctx.lineTo(W * 0.26 + px, -20);
    ctx.bezierCurveTo(W * 0.14 + px, H * 0.24, W * 0.2 + px, H * 0.52, W * 0.15 + px, H * 0.78);
    ctx.lineTo(W * 0.28 + px, H + 20);
    ctx.lineTo(-40, H + 20);
    ctx.closePath();
    ctx.fill();
    // Sağ kaya duvarı
    ctx.beginPath();
    ctx.moveTo(W + 40, -20);
    ctx.lineTo(W * 0.74 + px, -20);
    ctx.bezierCurveTo(W * 0.86 + px, H * 0.26, W * 0.79 + px, H * 0.55, W * 0.85 + px, H * 0.8);
    ctx.lineTo(W * 0.72 + px, H + 20);
    ctx.lineTo(W + 40, H + 20);
    ctx.closePath();
    ctx.fill();
    // Üst kaya çıkıntısı & ince şafak kenar parıltısı
    ctx.beginPath();
    ctx.moveTo(-40, -20);
    ctx.lineTo(W + 40, -20);
    ctx.lineTo(W + 40, H * 0.14);
    ctx.quadraticCurveTo(W * 0.5 + px * 0.5, H * 0.04, -40, H * 0.15);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = withAlpha(rimLightColor, 0.22);
    ctx.lineWidth = 2.2;
    ctx.stroke();
  } else if (style === "palm_fronds") {
    // Medine / Vaha ön-plan hurma dalları (iki üst/alt köşeden kadraja giren derinlik silueti)
    ctx.fillStyle = silhouetteColor;
    ctx.strokeStyle = silhouetteColor;
    for (const side of [-1, 1]) {
      const ox = side === -1 ? -20 + px * 0.6 : W + 20 + px * 0.6;
      const oy = H * 0.12;
      for (let f = 0; f < 5; f++) {
        const ang = (side === -1 ? 0.18 : Math.PI - 0.18) + side * (f * 0.16 - 0.15);
        const len = 240 + f * 34;
        const ex = ox + Math.cos(ang) * len;
        const ey = oy + Math.sin(ang) * len + 65;
        ctx.lineWidth = 5;
        ctx.beginPath();
        ctx.moveTo(ox, oy);
        ctx.quadraticCurveTo((ox + ex) * 0.5, oy + 20, ex, ey);
        ctx.stroke();
        // Yaprak dilimleri
        for (let k = 1; k <= 8; k++) {
          const u = k / 9;
          const bx = ox + (ex - ox) * u;
          const by = oy + (ey - oy) * u + Math.sin(u * Math.PI) * -12;
          ctx.lineWidth = 2.6;
          ctx.beginPath();
          ctx.moveTo(bx, by);
          ctx.lineTo(bx + side * 12, by + 34 + (k % 3) * 8);
          ctx.stroke();
        }
      }
    }
  } else if (style === "stone_parapet") {
    // Alt ön-plan taş korkuluk / teras kenarı (şehre veya ufka tepeden bakış derinliği)
    const py = H * 0.88;
    const pGrad = ctx.createLinearGradient(0, py, 0, H);
    pGrad.addColorStop(0, silhouetteColor);
    pGrad.addColorStop(1, "#020308");
    ctx.fillStyle = pGrad;
    ctx.fillRect(0, py, W, H - py);
    ctx.strokeStyle = withAlpha(rimLightColor, 0.25);
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(0, py + 1);
    ctx.lineTo(W, py + 1);
    ctx.stroke();
  } else if (style === "courtyard_columns") {
    // Sol ve sağ ön-plan mermer revak sütunları
    const colW = 78;
    for (const cxPos of [24 + px * 0.7, W - 24 - colW + px * 0.7]) {
      const cGrad = ctx.createLinearGradient(cxPos, 0, cxPos + colW, 0);
      cGrad.addColorStop(0, "#02040a");
      cGrad.addColorStop(0.65, silhouetteColor);
      cGrad.addColorStop(1, withAlpha(rimLightColor, 0.16));
      ctx.fillStyle = cGrad;
      ctx.fillRect(cxPos, 0, colW, H);
    }
  }
  ctx.restore();
}

/** Filmik renk sıcaklığı yıkaması + organik sinema vinyeti (warmth: -1 soğuk gece .. +1 sıcak şafak) */
export function drawColorTempGrade(
  ctx: CanvasRenderingContext2D,
  W: number,
  H: number,
  warmth: number = 0.0,
  vignetteStrength: number = 0.42
): void {
  const w = clamp(warmth, -1, 1);
  ctx.save();
  if (Math.abs(w) > 0.02) {
    ctx.globalCompositeOperation = "screen";
    ctx.fillStyle =
      w > 0
        ? `rgba(245, 168, 72, ${(w * 0.08).toFixed(3)})`
        : `rgba(56, 118, 210, ${(-w * 0.08).toFixed(3)})`;
    ctx.fillRect(0, 0, W, H);
  }
  ctx.globalCompositeOperation = "source-over";
  const vig = ctx.createRadialGradient(W * 0.5, H * 0.48, W * 0.28, W * 0.5, H * 0.5, W * 0.86);
  vig.addColorStop(0, "transparent");
  vig.addColorStop(1, `rgba(2, 5, 12, ${clamp(vignetteStrength, 0.1, 0.72).toFixed(3)})`);
  ctx.fillStyle = vig;
  ctx.fillRect(0, 0, W, H);
  ctx.restore();
}

// ============================================================================
// FAZ 1 · GÖREV #6: 4-PERDELİ SAHNE İÇİ DRAMATİK AKIŞ & ARDIŞIK SAHNELER
// ARASI RENK SICAKLIĞI / IŞIK DEVAMLILIK KÖPRÜSÜ
// ============================================================================

export interface ContinuityBridgeState {
  acts: FourActCurve;
  /** Anlık harmanlanmış renk sıcaklığı [-1 soğuk gece .. +1 sıcak şafak] */
  effectiveWarmth: number;
  /** Önceki sahneden devralınan ışık devamlılık payı [0..1] (p < 0.22) */
  incomingBridge: number;
  /** Sonraki sahneye ön-ısınma / ışık hazırlık payı [0..1] (p > 0.78) */
  outgoingBridge: number;
  /** 4-perdeli dramatik ışık yoğunluğu çarpanı [0.78..1.18] */
  dramaticExposure: number;
}

function parseHexRgb(hex: string): [number, number, number] {
  const clean = (hex || "#d4af37").trim();
  if (/^#[0-9a-fA-F]{6}$/.test(clean)) {
    return [
      parseInt(clean.slice(1, 3), 16),
      parseInt(clean.slice(3, 5), 16),
      parseInt(clean.slice(5, 7), 16),
    ];
  }
  return [212, 175, 55];
}

/** 5-renkli sahne paletinden algısal renk sıcaklığı skoru üretir (-1 soğuk gece .. +1 sıcak şafak) */
export function inferPaletteWarmth(palette?: readonly string[]): number {
  if (!palette || palette.length < 5) return 0;
  const [rA, gA, bA] = parseHexRgb(palette[3]);
  const [rG, gG, bG] = parseHexRgb(palette[4]);
  const r = (rA + rG) * 0.5;
  const g = (gA + gG) * 0.5;
  const b = (bA + bG) * 0.5;
  const raw = (r - b) / 255 + (g - b) * 0.18 / 255;
  return clamp(raw * 1.15, -1, 1);
}

/** 4-perdeli sahne içi dramatik akış + ardışık sahneler arası renk sıcaklığı/ışık köprüsünü hesaplar */
export function computeContinuityBridge(
  p: number,
  prevWarmth: number | null,
  currWarmth: number,
  nextWarmth: number | null
): ContinuityBridgeState {
  const acts = sceneActs(p);
  const incomingBridge = prevWarmth === null ? 0 : 1 - smoothstep(0.0, 0.22, p);
  const outgoingBridge = nextWarmth === null ? 0 : smoothstep(0.78, 1.0, p);

  let effectiveWarmth = currWarmth;
  if (prevWarmth !== null && incomingBridge > 0.001) {
    effectiveWarmth = currWarmth * (1 - incomingBridge * 0.48) + prevWarmth * (incomingBridge * 0.48);
  }
  if (nextWarmth !== null && outgoingBridge > 0.001) {
    effectiveWarmth = effectiveWarmth * (1 - outgoingBridge * 0.48) + nextWarmth * (outgoingBridge * 0.48);
  }

  // 4-perde dramatik pozlama eğrisi: açılışta yumuşak uyanış -> gelişmede derinleşme -> zirvede parlama -> finalde dinginleşme
  const dramaticExposure =
    0.84 +
    acts.opening * 0.1 +
    acts.build * 0.12 +
    acts.climax * 0.12 -
    acts.settle * 0.1;

  return {
    acts,
    effectiveWarmth: clamp(effectiveWarmth, -1, 1),
    incomingBridge,
    outgoingBridge,
    dramaticExposure,
  };
}

/**
 * Sahne içi 4-perdeli dramatik ışık nefesi + ardışık sahneler arası renk sıcaklığı ve
 * ufuk ışık devamlılık köprüsünü fotoğrafik "screen" modunda uygular.
 */
export function drawCinemaContinuityOverlay(
  ctx: CanvasRenderingContext2D,
  W: number,
  H: number,
  p: number,
  prevPalette: readonly string[] | undefined,
  currPalette: readonly string[],
  nextPalette: readonly string[] | undefined,
  isCenterText: boolean = false
): ContinuityBridgeState {
  const prevW = prevPalette ? inferPaletteWarmth(prevPalette) : null;
  const currW = inferPaletteWarmth(currPalette);
  const nextW = nextPalette ? inferPaletteWarmth(nextPalette) : null;
  const state = computeContinuityBridge(p, prevW, currW, nextW);

  const dampen = isCenterText ? 0.5 : 1.0;
  ctx.save();
  ctx.globalCompositeOperation = "screen";

  // 1. Önceki sahneden gelen renk/ışık devamlılık köprüsü (ilk %22'lik açılış nefesi)
  if (prevPalette && prevPalette.length >= 5 && state.incomingBridge > 0.01) {
    const a = state.incomingBridge * 0.16 * dampen;
    const prevTint = prevPalette[3] || "#f59e0b";
    const prevGlow = prevPalette[4] || "#fde68a";
    const gIn = ctx.createRadialGradient(W * 0.5, H * 0.36, 40, W * 0.5, H * 0.36, W * 0.9);
    gIn.addColorStop(0, withAlpha(prevGlow, a));
    gIn.addColorStop(0.55, withAlpha(prevTint, a * 0.45));
    gIn.addColorStop(1, "transparent");
    ctx.fillStyle = gIn;
    ctx.fillRect(0, 0, W, H);
  }

  // 2. Sahne içi 4-perdeli dramatik zirve ışığı (p: 0.52 -> 0.88 arasında ufuk ve merkez nefesi)
  const climaxPulse = state.acts.climax * (1 - state.acts.settle * 0.55);
  if (climaxPulse > 0.01) {
    const cGlow = currPalette[4] || "#fde68a";
    const cAcc = currPalette[3] || "#f59e0b";
    const ca = climaxPulse * 0.13 * dampen;
    const gClimax = ctx.createRadialGradient(W * 0.5, H * 0.3, 30, W * 0.5, H * 0.3, W * 0.78);
    gClimax.addColorStop(0, withAlpha(cGlow, ca));
    gClimax.addColorStop(0.55, withAlpha(cAcc, ca * 0.42));
    gClimax.addColorStop(1, "transparent");
    ctx.fillStyle = gClimax;
    ctx.fillRect(0, 0, W, H);
  }

  // 3. Sonraki sahneye yumuşak renk sıcaklığı ön-köprüsü (son %22'de ton uyumu)
  if (nextPalette && nextPalette.length >= 5 && state.outgoingBridge > 0.01) {
    const a = state.outgoingBridge * 0.16 * dampen;
    const nextTint = nextPalette[3] || "#f59e0b";
    const nextGlow = nextPalette[4] || "#fde68a";
    const gOut = ctx.createRadialGradient(W * 0.5, H * 0.62, 40, W * 0.5, H * 0.62, W * 0.9);
    gOut.addColorStop(0, withAlpha(nextGlow, a));
    gOut.addColorStop(0.55, withAlpha(nextTint, a * 0.45));
    gOut.addColorStop(1, "transparent");
    ctx.fillStyle = gOut;
    ctx.fillRect(0, 0, W, H);
  }

  // 4. Sürekli film renk sıcaklığı dengeleyicisi (soğuk gece -> sıcak şafak akıcı köprü)
  if (Math.abs(state.effectiveWarmth) > 0.04) {
    const tw = state.effectiveWarmth;
    const wa = Math.abs(tw) * 0.055 * dampen;
    ctx.fillStyle =
      tw > 0
        ? `rgba(248, 180, 84, ${wa.toFixed(3)})`
        : `rgba(72, 134, 218, ${wa.toFixed(3)})`;
    ctx.fillRect(0, 0, W, H);
  }

  ctx.restore();
  return state;
}
