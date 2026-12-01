export function finiteOr(v: number, fallback: number): number {
  return Number.isFinite(v) ? v : fallback;
}

export function clamp(v: number, min: number, max: number): number {
  const sMin = finiteOr(min, 0);
  const sMax = finiteOr(max, 1);
  const lo = Math.min(sMin, sMax);
  const hi = Math.max(sMin, sMax);
  if (!Number.isFinite(v)) return lo;
  return v < lo ? lo : v > hi ? hi : v;
}

export function smoothstep(edge0: number, edge1: number, x: number): number {
  const e0 = finiteOr(edge0, 0);
  const e1 = finiteOr(edge1, 1);
  const sx = finiteOr(x, e0);
  if (e1 === e0) return sx >= e1 ? 1 : 0;
  const t = clamp((sx - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
}

export function smootherstep(edge0: number, edge1: number, x: number): number {
  const e0 = finiteOr(edge0, 0);
  const e1 = finiteOr(edge1, 1);
  const sx = finiteOr(x, e0);
  if (e1 === e0) return sx >= e1 ? 1 : 0;
  const t = clamp((sx - e0) / (e1 - e0), 0, 1);
  return t * t * t * (t * (t * 6 - 15) + 10);
}

export function prng(seed: number): () => number {
  let s = (Math.floor(finiteOr(seed, 123456789)) >>> 0) || 123456789;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

export function withAlpha(hex: string, alpha: number): string {
  const clean = (hex || "#d4af37").trim();
  const a = clamp(alpha, 0, 1);
  if (/^#[0-9a-fA-F]{6}$/.test(clean) || /^#[0-9a-fA-F]{8}$/.test(clean)) {
    const r = parseInt(clean.slice(1, 3), 16);
    const g = parseInt(clean.slice(3, 5), 16);
    const b = parseInt(clean.slice(5, 7), 16);
    return `rgba(${r}, ${g}, ${b}, ${a.toFixed(3)})`;
  }
  if (/^#[0-9a-fA-F]{3}$/.test(clean)) {
    const r = parseInt(clean[1] + clean[1], 16);
    const g = parseInt(clean[2] + clean[2], 16);
    const b = parseInt(clean[3] + clean[3], 16);
    return `rgba(${r}, ${g}, ${b}, ${a.toFixed(3)})`;
  }
  return clean;
}

export function traceStarPolygon(
  ctx: CanvasRenderingContext2D,
  cx: number,
  cy: number,
  outerR: number,
  innerR: number,
  points: number,
  rot: number = -Math.PI / 2
): void {
  const scx = finiteOr(cx, 0);
  const scy = finiteOr(cy, 0);
  const so = Math.max(0, finiteOr(outerR, 0));
  const si = Math.max(0, finiteOr(innerR, 0));
  const sp = Math.max(2, Math.floor(finiteOr(points, 5)));
  const srot = finiteOr(rot, -Math.PI / 2);
  const step = Math.PI / sp;
  ctx.beginPath();
  for (let i = 0; i < sp * 2; i++) {
    const r = i % 2 === 0 ? so : si;
    const ang = srot + i * step;
    const x = scx + Math.cos(ang) * r;
    const y = scy + Math.sin(ang) * r;
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.closePath();
}

export interface CanvasSceneContext {
  ctx: CanvasRenderingContext2D;
  W: number;
  H: number;
  p: number; // sceneProgress [0..1]
  t: number; // globalSec
  seed: number;
  palette: [string, string, string, string, string];
  cTop: string;
  cMid: string;
  cBot: string;
  cAccent: string;
  cGlow: string;
  horizonY: number;
  speakBoost: number;
  symmetry: number;
  ringCount: number;
}

const DEFAULT_CANVAS_PALETTE: [string, string, string, string, string] = [
  "#050a18",
  "#0d1b38",
  "#102a43",
  "#d4af37",
  "#fef3c7",
];

export function sanitizeSceneContext(sc: CanvasSceneContext): CanvasSceneContext {
  const safeW = Math.max(1, finiteOr(sc?.W, 1080));
  const safeH = Math.max(1, finiteOr(sc?.H, 1920));
  const rawPal = Array.isArray(sc?.palette) ? sc.palette : DEFAULT_CANVAS_PALETTE;
  const safePal: [string, string, string, string, string] = [
    rawPal[0] || sc?.cTop || DEFAULT_CANVAS_PALETTE[0],
    rawPal[1] || sc?.cMid || DEFAULT_CANVAS_PALETTE[1],
    rawPal[2] || sc?.cBot || DEFAULT_CANVAS_PALETTE[2],
    rawPal[3] || sc?.cAccent || DEFAULT_CANVAS_PALETTE[3],
    rawPal[4] || sc?.cGlow || DEFAULT_CANVAS_PALETTE[4],
  ];
  return {
    ctx: sc.ctx,
    W: safeW,
    H: safeH,
    p: clamp(sc?.p, 0, 1),
    t: Math.max(0, finiteOr(sc?.t, 0)),
    seed: Math.floor(finiteOr(sc?.seed, 42)),
    palette: safePal,
    cTop: sc?.cTop || safePal[0],
    cMid: sc?.cMid || safePal[1],
    cBot: sc?.cBot || safePal[2],
    cAccent: sc?.cAccent || safePal[3],
    cGlow: sc?.cGlow || safePal[4],
    horizonY: clamp(finiteOr(sc?.horizonY, safeH * 0.58), 1, safeH),
    speakBoost: clamp(sc?.speakBoost, 0, 2),
    symmetry: Math.max(1, Math.floor(finiteOr(sc?.symmetry, 8))),
    ringCount: Math.max(1, Math.floor(finiteOr(sc?.ringCount, 5))),
  };
}
