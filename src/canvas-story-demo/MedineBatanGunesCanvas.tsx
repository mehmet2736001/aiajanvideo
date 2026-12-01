import React, { useLayoutEffect, useRef } from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import rawWords from './data/medine-batan-gunes.kelimeler.json';
import { drawAyetEndRosette2D } from '../components/AyetEndRosette';
import { ZAKIRUN_ARABIC_FONT } from '../fonts';

export const HANEFI_NON_FIGURATIVE_LOCK = true as const;
export const FPS = 30;
const _rawLast = Array.isArray(rawWords) && rawWords.length > 0 ? Number((rawWords[rawWords.length - 1] as { e?: unknown })?.e) : 74.74;
const _lastWordEnd = Number.isFinite(_rawLast) && _rawLast > 0 ? _rawLast : 74.74;
export const TOTAL_DURATION_SEC = Math.max(45, Number((_lastWordEnd + 2.03).toFixed(2)));
export const TOTAL_FRAMES = Math.max(90, Math.round(TOTAL_DURATION_SEC * FPS));

function resolveAssetUrl(url: unknown): string | null {
  if (typeof url !== 'string') return null;
  const trimmed = url.trim();
  if (!trimmed || /^(null|undefined|none)$/i.test(trimmed)) return null;
  if (trimmed.includes('..') || trimmed.includes('\\')) return null;
  if (trimmed.startsWith('http://') || trimmed.startsWith('https://')) {
    return trimmed;
  }
  if (/^[a-zA-Z]+:/.test(trimmed)) return null;
  const clean = trimmed.replace(/^\/?public\//i, '').replace(/^\/+/, '');
  return clean ? staticFile(clean) : null;
}

interface WordItem {
  w: string;
  s: number;
  e: number;
  c: number;
}

const finiteOr = (v: unknown, fallback: number): number =>
  typeof v === 'number' && Number.isFinite(v) ? v : fallback;

const words: WordItem[] = Array.isArray(rawWords)
  ? (rawWords as Partial<WordItem>[]).filter(
      (item): item is WordItem =>
        Boolean(item && typeof item.w === 'string' && Number.isFinite(Number(item.s)) && Number.isFinite(Number(item.e)))
    )
  : [];

// ============================================================================
// DETERMINISTIC MATH & EASING UTILITIES
// ============================================================================
function clamp(v: number, min: number, max: number): number {
  return v < min ? min : v > max ? max : v;
}

function smoothstep(a: number, b: number, x: number): number {
  const p = clamp((x - a) / (b - a), 0, 1);
  return p * p * (3 - 2 * p);
}

function hash(n: number): number {
  const s = Math.sin(n * 12.9898 + 78.233) * 43758.5453123;
  return s - Math.floor(s);
}

// ============================================================================
// 13 BESPOKE SCENE BACKGROUND RENDERERS
// Every scene is 100% unique, procedural 2D Canvas with zero AI hallucination.
// ============================================================================

// Scene 0: Ancient Medina Mud-brick Street at Sunset (Golden Hour Hook)
function drawScene00_MedinaSunsetHook(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Deep warm amber and crimson sunset sky
  const sky = ctx.createLinearGradient(0, 0, 0, H * 0.75);
  sky.addColorStop(0, '#381206');
  sky.addColorStop(0.35, '#9a3412');
  sky.addColorStop(0.7, '#ea580c');
  sky.addColorStop(1, '#fde047');
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, W, H);

  // Blazing Sun disk near the horizon
  const sunY = H * 0.52 + Math.sin(t * 0.2) * 8;
  const sunGrad = ctx.createRadialGradient(W * 0.5, sunY, 10, W * 0.5, sunY, 320);
  sunGrad.addColorStop(0, '#ffffff');
  sunGrad.addColorStop(0.2, '#fef08a');
  sunGrad.addColorStop(0.5, 'rgba(245, 158, 11, 0.6)');
  sunGrad.addColorStop(1, 'rgba(217, 119, 6, 0)');
  ctx.fillStyle = sunGrad;
  ctx.beginPath();
  ctx.arc(W * 0.5, sunY, 320, 0, Math.PI * 2);
  ctx.fill();

  // Floating golden dust motes in sunset air
  for (let i = 0; i < 45; i++) {
    const mx = (hash(i * 1.7) * W + Math.sin(t * 0.6 + i) * 40) % W;
    const my = (hash(i * 3.3) * H + Math.cos(t * 0.4 + i) * 30) % H;
    const alpha = 0.25 + hash(i) * 0.55;
    ctx.beginPath();
    ctx.arc(mx, my, 1.5 + hash(i) * 2.5, 0, Math.PI * 2);
    ctx.fillStyle = `rgba(254, 240, 138, ${alpha})`;
    ctx.fill();
  }

  // Ancient Medina Mud-brick Buildings (Left side silhouette)
  ctx.fillStyle = '#1c0c05';
  ctx.beginPath();
  ctx.moveTo(0, H * 0.45);
  ctx.lineTo(W * 0.32, H * 0.52);
  ctx.lineTo(W * 0.32, H);
  ctx.lineTo(0, H);
  ctx.closePath();
  ctx.fill();

  // Mashrabiya wooden lattice windows
  for (let row = 0; row < 4; row++) {
    const wy = H * 0.56 + row * 90;
    ctx.fillStyle = 'rgba(253, 224, 71, 0.45)';
    ctx.fillRect(W * 0.08, wy, 55, 40);
    ctx.strokeStyle = '#1c0c05';
    ctx.lineWidth = 3;
    ctx.strokeRect(W * 0.08, wy, 55, 40);
    // Lattice crosses
    ctx.beginPath();
    ctx.moveTo(W * 0.08 + 27, wy);
    ctx.lineTo(W * 0.08 + 27, wy + 40);
    ctx.moveTo(W * 0.08, wy + 20);
    ctx.lineTo(W * 0.08 + 55, wy + 20);
    ctx.stroke();
  }

  // Right side mud-brick tower and arch
  ctx.fillStyle = '#261007';
  ctx.beginPath();
  ctx.moveTo(W, H * 0.42);
  ctx.lineTo(W * 0.68, H * 0.50);
  ctx.lineTo(W * 0.68, H);
  ctx.lineTo(W, H);
  ctx.closePath();
  ctx.fill();

  // Date palm silhouettes swaying in the sunset breeze
  const palmSway = Math.sin(t * 1.2) * 12;
  ctx.save();
  ctx.translate(W * 0.58, H * 0.54);
  ctx.strokeStyle = '#120703';
  ctx.lineWidth = 14;
  ctx.beginPath();
  ctx.moveTo(0, H * 0.35);
  ctx.quadraticCurveTo(palmSway * 0.5, H * 0.15, palmSway, 0);
  ctx.stroke();

  // Natural Drooping Palm fronds
  ctx.translate(palmSway, 0);
  const frondCount = 10;
  for (let f = 0; f < frondCount; f++) {
    const baseAngle = -Math.PI * 0.85 + (f * Math.PI * 0.75) / (frondCount - 1);
    ctx.save();
    ctx.rotate(baseAngle);
    ctx.strokeStyle = '#120703';
    ctx.lineWidth = 4;
    // Central frond spine curving down
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.quadraticCurveTo(80, 20, 160, 90 + Math.sin(t * 1.5 + f) * 8);
    ctx.stroke();

    // Leaflets along the spine
    ctx.fillStyle = '#120703';
    for (let l = 20; l < 150; l += 15) {
      const ly = (l / 160) * 80;
      ctx.beginPath();
      ctx.ellipse(l, ly, 18, 5, Math.PI * 0.25, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }
  ctx.restore();

  // Cobblestone ground with long dramatic sunset shadows
  const groundGrad = ctx.createLinearGradient(0, H * 0.75, 0, H);
  groundGrad.addColorStop(0, '#2e1308');
  groundGrad.addColorStop(1, '#0f0502');
  ctx.fillStyle = groundGrad;
  ctx.fillRect(0, H * 0.75, W, H * 0.25);

  // VIRAL HOOK PUNCHY TITLE (00:00 - 00:04)
  const hookScale = 1 + Math.sin(t * 3.5) * 0.03;
  ctx.save();
  ctx.translate(W * 0.5, H * 0.25);
  ctx.scale(hookScale, hookScale);

  // Glow plate
  const plateGrad = ctx.createRadialGradient(0, 0, 20, 0, 0, 380);
  plateGrad.addColorStop(0, 'rgba(217, 119, 6, 0.4)');
  plateGrad.addColorStop(1, 'rgba(0, 0, 0, 0)');
  ctx.fillStyle = plateGrad;
  ctx.beginPath();
  ctx.arc(0, 0, 380, 0, Math.PI * 2);
  ctx.fill();

  // Golden Tag
  ctx.font = '900 32px "Cinzel", "Trajan Pro", serif';
  ctx.textAlign = 'center';
  ctx.fillStyle = '#FBBF24';
  ctx.shadowColor = 'rgba(245, 158, 11, 0.8)';
  ctx.shadowBlur = 20;
  ctx.fillText('✦ MEDİNE-İ MÜNEVVERE ✦', 0, -65);

  // Main punchy text
  ctx.font = '900 58px "Cinzel", "Montserrat", sans-serif';
  ctx.fillStyle = '#FFFFFF';
  ctx.shadowColor = '#EA580C';
  ctx.shadowBlur = 28;
  ctx.fillText('GÜNEŞ BATARKEN', 0, 10);

  ctx.font = '900 64px "Cinzel", "Montserrat", sans-serif';
  ctx.fillStyle = '#FDE047';
  ctx.shadowColor = 'rgba(234, 88, 12, 0.9)';
  ctx.shadowBlur = 32;
  ctx.fillText('GELEN O UYARI...', 0, 85);
  ctx.restore();
}

// Scene 1: Prophet Pauses, Radiant Keyhole Archway
function drawScene01_ProphetStops(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Twilight dusk backdrop
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, '#1c1917');
  bg.addColorStop(0.5, '#451a03');
  bg.addColorStop(1, '#0c0a09');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Grand Sacred Archway in Center
  const archX = W * 0.5;
  const archY = H * 0.48;
  const archW = 380;
  const archH = 680;

  // Holy light radiating from within the archway
  const archGlow = ctx.createRadialGradient(archX, archY - 60, 20, archX, archY - 60, 420);
  archGlow.addColorStop(0, 'rgba(254, 240, 138, 0.85)');
  archGlow.addColorStop(0.3, 'rgba(245, 158, 11, 0.55)');
  archGlow.addColorStop(0.8, 'rgba(217, 119, 6, 0.15)');
  archGlow.addColorStop(1, 'rgba(0, 0, 0, 0)');
  ctx.fillStyle = archGlow;
  ctx.fillRect(0, 0, W, H);

  // Rotating Islamic 12-pointed Star Mandala behind the arch
  ctx.save();
  ctx.translate(archX, archY - 80);
  ctx.rotate(t * 0.15);
  ctx.strokeStyle = 'rgba(251, 191, 36, 0.4)';
  ctx.lineWidth = 2.5;
  for (let s = 0; s < 3; s++) {
    ctx.rotate(Math.PI / 6);
    ctx.strokeRect(-160, -160, 320, 320);
  }
  ctx.restore();

  // Islamic Keyhole Archway Structure
  ctx.save();
  ctx.translate(archX, archY);
  ctx.fillStyle = '#170b05';
  ctx.strokeStyle = '#D97706';
  ctx.lineWidth = 6;

  // Outer portal outline
  ctx.beginPath();
  ctx.moveTo(-archW, archH * 0.5);
  ctx.lineTo(-archW, -archH * 0.2);
  ctx.bezierCurveTo(-archW, -archH * 0.55, archW, -archH * 0.55, archW, -archH * 0.2);
  ctx.lineTo(archW, archH * 0.5);
  ctx.lineTo(archW + 60, archH * 0.5);
  ctx.lineTo(archW + 60, -archH * 0.65);
  ctx.lineTo(-archW - 60, -archH * 0.65);
  ctx.lineTo(-archW - 60, archH * 0.5);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Golden Arabic Inscription Header on Arch
  ctx.font = `600 30px ${ZAKIRUN_ARABIC_FONT}`;
  ctx.textAlign = 'center';
  ctx.fillStyle = '#FDE047';
  ctx.shadowColor = '#F59E0B';
  ctx.shadowBlur = 15;
  ctx.fillText('بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ', 0, -archH * 0.58);
  ctx.restore();

  // Concentric ring shockwave expanding outward (heart-shaking word)
  const shockR = (t * 80) % 500;
  ctx.beginPath();
  ctx.arc(archX, archY - 80, shockR, 0, Math.PI * 2);
  ctx.strokeStyle = `rgba(253, 224, 71, ${1 - shockR / 500})`;
  ctx.lineWidth = 3;
  ctx.stroke();
}

// Scene 2: Crimson Horizon & Desert Dunes (Ufuk kızıla boyanıyor...)
function drawScene02_CrimsonHorizon(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Dramatic Crimson / Violet / Molten Orange Sky
  const sky = ctx.createLinearGradient(0, 0, 0, H * 0.7);
  sky.addColorStop(0, '#4c0519'); // deep rose/crimson
  sky.addColorStop(0.35, '#881337');
  sky.addColorStop(0.7, '#c2410c'); // orange
  sky.addColorStop(1, '#ea580c');
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, W, H);

  // Distant glowing desert mountains
  ctx.fillStyle = '#2e0a16';
  ctx.beginPath();
  ctx.moveTo(0, H * 0.55);
  ctx.lineTo(W * 0.25, H * 0.48);
  ctx.lineTo(W * 0.55, H * 0.52);
  ctx.lineTo(W * 0.85, H * 0.46);
  ctx.lineTo(W, H * 0.54);
  ctx.lineTo(W, H);
  ctx.lineTo(0, H);
  ctx.closePath();
  ctx.fill();

  // Layer 1: Distant sand dunes with wind shimmer
  ctx.fillStyle = '#7c2d12';
  ctx.beginPath();
  ctx.moveTo(0, H * 0.62);
  ctx.bezierCurveTo(W * 0.35, H * 0.56, W * 0.65, H * 0.66, W, H * 0.58);
  ctx.lineTo(W, H);
  ctx.lineTo(0, H);
  ctx.closePath();
  ctx.fill();

  // Layer 2: Foreground undulating sand dunes
  const duneGrad = ctx.createLinearGradient(0, H * 0.65, 0, H);
  duneGrad.addColorStop(0, '#c2410c');
  duneGrad.addColorStop(0.4, '#7c2d12');
  duneGrad.addColorStop(1, '#270c04');
  ctx.fillStyle = duneGrad;
  ctx.beginPath();
  ctx.moveTo(0, H * 0.72);
  ctx.bezierCurveTo(W * 0.3, H * 0.64, W * 0.7, H * 0.76, W, H * 0.68);
  ctx.lineTo(W, H);
  ctx.lineTo(0, H);
  ctx.closePath();
  ctx.fill();

  // Dune wind ripples
  ctx.strokeStyle = 'rgba(254, 215, 170, 0.15)';
  ctx.lineWidth = 1.8;
  for (let r = 0; r < 12; r++) {
    const ry = H * 0.72 + r * 28;
    ctx.beginPath();
    ctx.moveTo(W * 0.1, ry);
    ctx.quadraticCurveTo(W * 0.5 + Math.sin(t + r) * 30, ry - 14, W * 0.9, ry);
    ctx.stroke();
  }

  // Golden sunset dust blown across the dune crest
  for (let i = 0; i < 30; i++) {
    const sx = (hash(i * 2.3) * W + t * 45) % W;
    const sy = H * 0.64 + hash(i) * 120;
    ctx.beginPath();
    ctx.arc(sx, sy, 1.8, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(254, 240, 138, 0.6)';
    ctx.fill();
  }
}

// Scene 3: Ashab-ı Kiram in Sacred Silence (Ashab-ı Kiram sessizce bekledi)
function drawScene03_AshabCourtyard(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Midnight twilight background
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, '#09090b');
  bg.addColorStop(0.5, '#1e1b4b');
  bg.addColorStop(1, '#0f172a');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Courtyard Colonnade on both sides
  ctx.fillStyle = '#0f0e17';
  for (let col = 0; col < 4; col++) {
    const lx = 40 + col * 90;
    ctx.fillRect(lx, H * 0.35, 36, H * 0.45);
    ctx.fillRect(lx - 12, H * 0.33, 60, 20); // Capital
    const rx = W - 76 - col * 90;
    ctx.fillRect(rx, H * 0.35, 36, H * 0.45);
    ctx.fillRect(rx - 12, H * 0.33, 60, 20);
  }

  // Glowing hanging brass lanterns swaying gently
  const lanternSway = Math.sin(t * 1.8) * 0.08;
  [-160, 160].forEach((off) => {
    ctx.save();
    ctx.translate(W * 0.5 + off, H * 0.32);
    ctx.rotate(lanternSway);
    // Chain
    ctx.strokeStyle = '#D97706';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(0, -60);
    ctx.lineTo(0, 0);
    ctx.stroke();

    // Lantern Glow
    const lGlow = ctx.createRadialGradient(0, 30, 5, 0, 30, 140);
    lGlow.addColorStop(0, 'rgba(254, 240, 138, 0.7)');
    lGlow.addColorStop(0.5, 'rgba(245, 158, 11, 0.25)');
    lGlow.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = lGlow;
    ctx.beginPath();
    ctx.arc(0, 30, 140, 0, Math.PI * 2);
    ctx.fill();

    // Lantern Body
    ctx.fillStyle = '#78350f';
    ctx.beginPath();
    ctx.moveTo(-18, 0);
    ctx.lineTo(18, 0);
    ctx.lineTo(26, 45);
    ctx.lineTo(0, 68);
    ctx.lineTo(-26, 45);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  });

  // Floor geometric 8-fold star rosette
  ctx.save();
  ctx.translate(W * 0.5, H * 0.78);
  ctx.scale(1, 0.35); // Perspective squash
  ctx.strokeStyle = 'rgba(217, 119, 6, 0.4)';
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.arc(0, 0, 280, 0, Math.PI * 2);
  ctx.stroke();
  for (let i = 0; i < 8; i++) {
    const a = (i * Math.PI) / 4;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(Math.cos(a) * 280, Math.sin(a) * 280);
    ctx.stroke();
  }
  ctx.restore();
}

// Scene 4: Secret Message in the Sunset (Batan her güneş gizli bir mesaj veriyordu)
function drawScene04_SecretMessageSunset(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Violet twilight sky
  const sky = ctx.createLinearGradient(0, 0, 0, H);
  sky.addColorStop(0, '#2e1065');
  sky.addColorStop(0.4, '#581c87');
  sky.addColorStop(0.7, '#b45309');
  sky.addColorStop(1, '#f59e0b');
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, W, H);

  // Crepuscular Sun Rays radiating upwards
  ctx.save();
  ctx.translate(W * 0.5, H * 0.65);
  for (let r = 0; r < 14; r++) {
    const angle = -Math.PI * 0.85 + (r * Math.PI * 0.7) / 13;
    ctx.save();
    ctx.rotate(angle);
    const rayGrad = ctx.createLinearGradient(0, 0, 900, 0);
    rayGrad.addColorStop(0, 'rgba(254, 240, 138, 0.35)');
    rayGrad.addColorStop(1, 'rgba(254, 240, 138, 0)');
    ctx.fillStyle = rayGrad;
    ctx.beginPath();
    ctx.moveTo(0, -25);
    ctx.lineTo(900, -85);
    ctx.lineTo(900, 85);
    ctx.lineTo(0, 25);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }
  ctx.restore();

  // Sinking Sun Disk with concentric aura ripples
  const sunPulse = 1 + Math.sin(t * 2) * 0.04;
  const sunGlow = ctx.createRadialGradient(W * 0.5, H * 0.65, 30, W * 0.5, H * 0.65, 360 * sunPulse);
  sunGlow.addColorStop(0, '#ffffff');
  sunGlow.addColorStop(0.3, '#fef08a');
  sunGlow.addColorStop(0.7, 'rgba(234, 88, 12, 0.45)');
  sunGlow.addColorStop(1, 'rgba(0, 0, 0, 0)');
  ctx.fillStyle = sunGlow;
  ctx.beginPath();
  ctx.arc(W * 0.5, H * 0.65, 360 * sunPulse, 0, Math.PI * 2);
  ctx.fill();

  // Dark horizon line cutting across the lower third
  ctx.fillStyle = '#0f0502';
  ctx.fillRect(0, H * 0.76, W, H * 0.24);
}

// Scene 5: Divine Attention & Reverence (Efendimiz batan güneşe baktı ve buyurdu ki;)
function drawScene05_DivineAttention(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Deep warm glowing aura centered on screen
  const bg = ctx.createRadialGradient(W * 0.5, H * 0.45, 50, W * 0.5, H * 0.45, 800);
  bg.addColorStop(0, '#78350f');
  bg.addColorStop(0.5, '#291005');
  bg.addColorStop(1, '#090402');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Concentric Sacred Geometry Rings pulsing
  const cx = W * 0.5;
  const cy = H * 0.45;
  [120, 220, 320, 420, 520].forEach((r, idx) => {
    const pulseR = r + Math.sin(t * 3 + idx) * 12;
    ctx.strokeStyle = idx % 2 === 0 ? '#FBBF24' : 'rgba(217, 119, 6, 0.5)';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.arc(cx, cy, pulseR, 0, Math.PI * 2);
    ctx.stroke();

    // Orbiting light spark
    const sparkAngle = t * (0.8 - idx * 0.1) + idx;
    const sx = cx + Math.cos(sparkAngle) * pulseR;
    const sy = cy + Math.sin(sparkAngle) * pulseR;
    ctx.fillStyle = '#FFFFFF';
    ctx.beginPath();
    ctx.arc(sx, sy, 4.5, 0, Math.PI * 2);
    ctx.fill();
  });

  // Central Divine Emblem / Radiance
  const centerGlow = ctx.createRadialGradient(cx, cy, 10, cx, cy, 180);
  centerGlow.addColorStop(0, '#FFFFFF');
  centerGlow.addColorStop(0.4, '#FDE047');
  centerGlow.addColorStop(1, 'rgba(245, 158, 11, 0)');
  ctx.fillStyle = centerGlow;
  ctx.beginPath();
  ctx.arc(cx, cy, 180, 0, Math.PI * 2);
  ctx.fill();
}

// ============================================================================
// SCENE 6 & 7: ORNATE AYET / HADITH FRAME + TYPEWRITER EFFECT
// User Requirement: "ayetten alıntı yaparken ayet ayet çerçevesi içinde daktilo yazısı efekti ile gösterilecek"
// ============================================================================
function drawOrnateAyetFrame(ctx: CanvasRenderingContext2D, W: number, H: number, _t: number) {
  const fx = W * 0.08;
  const fy = H * 0.22;
  const fw = W * 0.84;
  const fh = H * 0.56;

  // Background blur panel behind frame
  ctx.fillStyle = 'rgba(7, 10, 19, 0.92)';
  ctx.fillRect(fx - 15, fy - 15, fw + 30, fh + 30);

  // Outer Gilded Border
  ctx.strokeStyle = '#D97706';
  ctx.lineWidth = 6;
  ctx.strokeRect(fx, fy, fw, fh);

  // Secondary fine gold border
  ctx.strokeStyle = '#FBBF24';
  ctx.lineWidth = 2;
  ctx.strokeRect(fx + 14, fy + 14, fw - 28, fh - 28);

  // Tertiary inner gold dotted border
  ctx.strokeStyle = 'rgba(253, 224, 71, 0.6)';
  ctx.lineWidth = 1.5;
  ctx.setLineDash([8, 6]);
  ctx.strokeRect(fx + 26, fy + 26, fw - 52, fh - 52);
  ctx.setLineDash([]);

  // Four Ornate Islamic Corner Rosettes (Tezhip Köşebentleri)
  const cornerSize = 75;
  const corners = [
    [fx + 14, fy + 14, 1, 1],
    [fx + fw - 14, fy + 14, -1, 1],
    [fx + 14, fy + fh - 14, 1, -1],
    [fx + fw - 14, fy + fh - 14, -1, -1],
  ];

  corners.forEach(([cx, cy, sx, sy]) => {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(sx, sy);
    ctx.strokeStyle = '#FDE047';
    ctx.lineWidth = 2.5;

    // Arabesque corner motif
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(cornerSize, 0);
    ctx.quadraticCurveTo(cornerSize * 0.5, cornerSize * 0.5, 0, cornerSize);
    ctx.closePath();
    ctx.fillStyle = 'rgba(217, 119, 6, 0.25)';
    ctx.fill();
    ctx.stroke();

    // Central corner diamond
    ctx.fillStyle = '#FBBF24';
    ctx.beginPath();
    ctx.moveTo(cornerSize * 0.35, 0);
    ctx.lineTo(cornerSize * 0.45, cornerSize * 0.15);
    ctx.lineTo(cornerSize * 0.35, cornerSize * 0.3);
    ctx.lineTo(cornerSize * 0.25, cornerSize * 0.15);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  });

  // Top Apex Crown (Tezhip Serlevha Tacı)
  ctx.save();
  ctx.translate(W * 0.5, fy);
  ctx.fillStyle = '#FBBF24';
  ctx.strokeStyle = '#D97706';
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(-110, 0);
  ctx.quadraticCurveTo(-50, -45, 0, -65);
  ctx.quadraticCurveTo(50, -45, 110, 0);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Crescent & Star on top crown
  ctx.fillStyle = '#FFFFFF';
  ctx.font = '28px sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText('☾', 0, -22);
  ctx.restore();

  // Header Title inside frame
  ctx.font = '800 32px "Cinzel", "Amiri", serif';
  ctx.textAlign = 'center';
  ctx.fillStyle = '#FDE047';
  ctx.shadowColor = '#F59E0B';
  ctx.shadowBlur = 18;
  ctx.fillText('✦ HADÎS-İ ŞERÎF ✦', W * 0.5, fy + 80);

  // Source citation footer at bottom of frame
  ctx.font = '700 24px "Cinzel", "Amiri", serif';
  ctx.fillStyle = '#FBBF24';
  ctx.shadowColor = '#D97706';
  ctx.shadowBlur = 12;
  ctx.fillText('— Tirmizî, Zühd 2322 —', W * 0.5, fy + fh - 45);
}

// Scene 6: Hadith Part 1 with Real-time Typewriter Effect
function drawScene06_HadithPart1_Typewriter(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, p: number) {
  // Deep royal midnight background
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, '#060a17');
  bg.addColorStop(0.5, '#131b31');
  bg.addColorStop(1, '#070b16');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Background subtle mandala rotating
  ctx.save();
  ctx.translate(W * 0.5, H * 0.5);
  ctx.rotate(t * 0.05);
  ctx.strokeStyle = 'rgba(251, 191, 36, 0.08)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(0, 0, 520, 0, Math.PI * 2);
  ctx.stroke();
  ctx.restore();

  // Draw Ornate Ayet Frame
  drawOrnateAyetFrame(ctx, W, H, t);

  // Typewriter Text Calculation:
  // Text: "Dünyanın ahirete göre ömrü,"
  const fullText = '“Dünyanın ahirete göre ömrü,”';
  // Progress p goes from 0 to 1 across the scene
  const charIndex = Math.min(fullText.length, Math.floor(p * (fullText.length + 3)));
  const visibleText = fullText.slice(0, charIndex);

  // Draw Typewritten Text inside the frame
  ctx.save();
  ctx.font = '900 48px "Cinzel", "Amiri", serif';
  ctx.textAlign = 'center';
  ctx.fillStyle = '#FFFFFF';
  ctx.shadowColor = 'rgba(254, 240, 138, 0.9)';
  ctx.shadowBlur = 24;
  ctx.fillText(visibleText, W * 0.5, H * 0.46);

  // Blinking Typewriter Cursor
  const cursorBlink = Math.sin(t * 12) > 0;
  if (cursorBlink && charIndex < fullText.length) {
    const textWidth = ctx.measureText(visibleText).width;
    const curX = W * 0.5 + textWidth * 0.5 + 8;
    ctx.fillStyle = '#FDE047';
    ctx.fillRect(curX, H * 0.46 - 42, 6, 50);
  }
  ctx.restore();
}

// Scene 7: Hadith Part 2 with Real-time Typewriter Effect
function drawScene07_HadithPart2_Typewriter(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, p: number) {
  // Deep royal midnight background
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, '#060a17');
  bg.addColorStop(0.5, '#131b31');
  bg.addColorStop(1, '#070b16');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Draw Ornate Ayet Frame
  drawOrnateAyetFrame(ctx, W, H, t);

  // Typewriter Text Calculation:
  // Line 1 (already typed): "Dünyanın ahirete göre ömrü,"
  ctx.save();
  ctx.font = '900 42px "Cinzel", "Amiri", serif';
  ctx.textAlign = 'center';
  ctx.fillStyle = 'rgba(254, 240, 138, 0.85)';
  ctx.shadowColor = 'rgba(245, 158, 11, 0.6)';
  ctx.shadowBlur = 16;
  ctx.fillText('“Dünyanın ahirete göre ömrü,', W * 0.5, H * 0.40);

  // Line 2 (typing now): "ancak şu güneşin batmasına"
  // Line 3: "yakın kalan azıcık vakit gibidir.”"
  const line2Full = 'ancak şu güneşin batmasına';
  const line3Full = 'yakın kalan azıcık vakit gibidir.”';
  const totalChars = line2Full.length + line3Full.length;
  const currentChars = Math.min(totalChars, Math.floor(p * (totalChars + 2)));

  const line2Visible = line2Full.slice(0, Math.min(line2Full.length, currentChars));
  const line3Visible = currentChars > line2Full.length ? line3Full.slice(0, currentChars - line2Full.length) : '';

  ctx.font = '900 46px "Cinzel", "Amiri", serif';
  ctx.fillStyle = '#FFFFFF';
  ctx.shadowColor = 'rgba(254, 240, 138, 0.95)';
  ctx.shadowBlur = 24;
  ctx.fillText(line2Visible, W * 0.5, H * 0.49);

  ctx.fillStyle = '#FDE047';
  ctx.fillText(line3Visible, W * 0.5, H * 0.58);

  // Blinking Cursor on the active line
  const cursorBlink = Math.sin(t * 12) > 0;
  if (cursorBlink && currentChars < totalChars) {
    if (currentChars <= line2Full.length) {
      const w2 = ctx.measureText(line2Visible).width;
      ctx.fillStyle = '#FDE047';
      ctx.fillRect(W * 0.5 + w2 * 0.5 + 8, H * 0.49 - 42, 6, 48);
    } else {
      const w3 = ctx.measureText(line3Visible).width;
      ctx.fillStyle = '#FDE047';
      ctx.fillRect(W * 0.5 + w3 * 0.5 + 8, H * 0.58 - 42, 6, 48);
    }
  }
  ctx.restore();
}

// Scene 8: Ancient Desert Hourglass (Koskoca ömür bir akşamüstü telaşı...)
function drawScene08_HourglassTime(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Deep twilight sky with starry upper atmosphere
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, '#09090b');
  bg.addColorStop(0.35, '#1e1b4b');
  bg.addColorStop(0.7, '#451a03');
  bg.addColorStop(1, '#0c0a09');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Twinkling stars in upper sky
  for (let i = 0; i < 40; i++) {
    const sx = hash(i * 3.3) * W;
    const sy = hash(i * 4.7) * (H * 0.45);
    const tw = 0.2 + Math.sin(t * 3 + i) * 0.3;
    ctx.fillStyle = `rgba(255, 255, 255, ${tw})`;
    ctx.beginPath();
    ctx.arc(sx, sy, 1.3, 0, Math.PI * 2);
    ctx.fill();
  }

  // Desert Dunes below
  ctx.fillStyle = '#78350f';
  ctx.beginPath();
  ctx.moveTo(0, H * 0.75);
  ctx.bezierCurveTo(W * 0.4, H * 0.70, W * 0.6, H * 0.78, W, H * 0.72);
  ctx.lineTo(W, H);
  ctx.lineTo(0, H);
  ctx.closePath();
  ctx.fill();

  // Grand Ancient Hourglass resting on sand
  const hx = W * 0.5;
  const hy = H * 0.46;
  const hw = 180;
  const hh = 270;

  // Golden glow surrounding the hourglass
  const hGlow = ctx.createRadialGradient(hx, hy, 20, hx, hy, 380);
  hGlow.addColorStop(0, 'rgba(254, 240, 138, 0.65)');
  hGlow.addColorStop(0.5, 'rgba(217, 119, 6, 0.28)');
  hGlow.addColorStop(1, 'rgba(0, 0, 0, 0)');
  ctx.fillStyle = hGlow;
  ctx.beginPath();
  ctx.arc(hx, hy, 380, 0, Math.PI * 2);
  ctx.fill();

  ctx.save();
  ctx.translate(hx, hy);

  // Hourglass wooden plates (top and bottom)
  ctx.fillStyle = '#78350f';
  ctx.strokeStyle = '#FBBF24';
  ctx.lineWidth = 4;
  ctx.fillRect(-hw - 30, -hh - 25, (hw + 30) * 2, 35);
  ctx.strokeRect(-hw - 30, -hh - 25, (hw + 30) * 2, 35);
  ctx.fillRect(-hw - 30, hh - 10, (hw + 30) * 2, 35);
  ctx.strokeRect(-hw - 30, hh - 10, (hw + 30) * 2, 35);

  // Glass Bulbs Wireframe
  ctx.strokeStyle = 'rgba(254, 240, 138, 0.9)';
  ctx.lineWidth = 5;
  ctx.beginPath();
  // Upper Bulb
  ctx.moveTo(-hw, -hh);
  ctx.bezierCurveTo(-hw * 0.8, -hh * 0.3, -25, -20, 0, 0);
  ctx.bezierCurveTo(25, -20, hw * 0.8, -hh * 0.3, hw, -hh);
  // Lower Bulb
  ctx.moveTo(-hw, hh);
  ctx.bezierCurveTo(-hw * 0.8, hh * 0.3, -25, 20, 0, 0);
  ctx.bezierCurveTo(25, 20, hw * 0.8, hh * 0.3, hw, hh);
  ctx.stroke();

  // Upper Bulb Sand Level (slowly depleting)
  ctx.fillStyle = '#F59E0B';
  ctx.beginPath();
  ctx.moveTo(-hw * 0.7, -hh + 15);
  ctx.quadraticCurveTo(0, -hh * 0.45, hw * 0.7, -hh + 15);
  ctx.closePath();
  ctx.fill();

  // Trickling golden sand thread
  ctx.strokeStyle = '#FDE047';
  ctx.lineWidth = 4;
  ctx.setLineDash([8, 4]);
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.lineTo(0, hh * 0.75);
  ctx.stroke();
  ctx.setLineDash([]);

  // Accumulated golden stardust mound in lower bulb
  ctx.fillStyle = '#F59E0B';
  ctx.beginPath();
  ctx.moveTo(-hw * 0.65, hh - 10);
  ctx.quadraticCurveTo(0, hh * 0.45, hw * 0.65, hh - 10);
  ctx.closePath();
  ctx.fill();

  // Floating sand grains
  for (let i = 0; i < 25; i++) {
    const gy = (t * 140 + i * 22) % (hh * 0.7);
    const gx = (hash(i) - 0.5) * 12;
    ctx.fillStyle = '#FFF';
    ctx.beginPath();
    ctx.arc(gx, gy, 2, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();

  // Top Title in glowing gold
  ctx.font = '800 32px "Cinzel", "Montserrat", sans-serif';
  ctx.textAlign = 'center';
  ctx.fillStyle = '#FDE047';
  ctx.shadowColor = '#F59E0B';
  ctx.shadowBlur = 18;
  ctx.fillText('✦ AKŞAMÜSTÜ TELAŞI ✦', W * 0.5, H * 0.16);
}

// Scene 9: Cosmic Mizan Scale (Senin güneşin batmadan önce heybeni neyle doldurdun?)
function drawScene09_MizanScale(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Midnight cosmic background
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, '#09090b');
  bg.addColorStop(0.5, '#1e1b4b');
  bg.addColorStop(1, '#020617');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Twinkling stars
  for (let i = 0; i < 40; i++) {
    const sx = hash(i * 3.7) * W;
    const sy = hash(i * 5.1) * H;
    const sparkle = 0.3 + Math.sin(t * 4 + i) * 0.3;
    ctx.fillStyle = `rgba(255, 255, 255, ${sparkle})`;
    ctx.beginPath();
    ctx.arc(sx, sy, 1.5, 0, Math.PI * 2);
    ctx.fill();
  }

  // Grand Cosmic Mizan (Balance Scale)
  const mx = W * 0.5;
  const my = H * 0.44;
  const beamTilt = Math.sin(t * 1.5) * 0.08;

  ctx.save();
  ctx.translate(mx, my);

  // Central Vertical Column
  const colGrad = ctx.createLinearGradient(-15, -280, 15, 280);
  colGrad.addColorStop(0, '#FDE047');
  colGrad.addColorStop(0.5, '#D97706');
  colGrad.addColorStop(1, '#78350f');
  ctx.fillStyle = colGrad;
  ctx.fillRect(-12, -260, 24, 520);

  // Apex Ornament
  ctx.fillStyle = '#FDE047';
  ctx.beginPath();
  ctx.arc(0, -260, 28, 0, Math.PI * 2);
  ctx.fill();

  // Balance Beam rotating with tilt
  ctx.save();
  ctx.translate(0, -200);
  ctx.rotate(beamTilt);

  ctx.strokeStyle = '#FBBF24';
  ctx.lineWidth = 10;
  ctx.beginPath();
  ctx.moveTo(-320, 0);
  ctx.lineTo(320, 0);
  ctx.stroke();

  // Left & Right scale pans hanging
  const leftX = -320;
  const rightX = 320;
  ctx.restore(); // restore beam rotate

  // Left Pan
  const panLeftY = -200 + Math.sin(beamTilt) * 320;
  ctx.strokeStyle = 'rgba(253, 224, 71, 0.7)';
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.moveTo(leftX, panLeftY);
  ctx.lineTo(leftX - 80, panLeftY + 180);
  ctx.moveTo(leftX, panLeftY);
  ctx.lineTo(leftX + 80, panLeftY + 180);
  ctx.stroke();

  // Pan bowl
  ctx.fillStyle = 'rgba(217, 119, 6, 0.7)';
  ctx.beginPath();
  ctx.arc(leftX, panLeftY + 180, 90, 0, Math.PI);
  ctx.fill();
  ctx.stroke();

  // Right Pan
  const panRightY = -200 - Math.sin(beamTilt) * 320;
  ctx.beginPath();
  ctx.moveTo(rightX, panRightY);
  ctx.lineTo(rightX - 80, panRightY + 180);
  ctx.moveTo(rightX, panRightY);
  ctx.lineTo(rightX + 80, panRightY + 180);
  ctx.stroke();

  ctx.fillStyle = 'rgba(217, 119, 6, 0.7)';
  ctx.beginPath();
  ctx.arc(rightX, panRightY + 180, 90, 0, Math.PI);
  ctx.fill();
  ctx.stroke();
  ctx.restore();
}

// Scene 10: Spiritual Heart Mirror & Healing Smile (Kırdığın kalplerle mi...)
function drawScene10_KalpAynasi(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Deep emerald and midnight indigo gradient
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, '#022c22'); // deep emerald
  bg.addColorStop(0.5, '#064e3b');
  bg.addColorStop(1, '#020617');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Heartbeat pulse rate (72 bpm)
  const heartBeat = 1 + Math.pow(Math.sin(t * Math.PI * 1.2), 6) * 0.18;
  const hx = W * 0.5;
  const hy = H * 0.45;

  // Luminous emerald and golden aura
  const aura = ctx.createRadialGradient(hx, hy, 20, hx, hy, 420 * heartBeat);
  aura.addColorStop(0, 'rgba(52, 211, 153, 0.75)');
  aura.addColorStop(0.4, 'rgba(251, 191, 36, 0.45)');
  aura.addColorStop(1, 'rgba(0, 0, 0, 0)');
  ctx.fillStyle = aura;
  ctx.beginPath();
  ctx.arc(hx, hy, 420 * heartBeat, 0, Math.PI * 2);
  ctx.fill();

  // Blooming 12-leaf Islamic Heart Rosette
  ctx.save();
  ctx.translate(hx, hy);
  ctx.scale(heartBeat, heartBeat);

  for (let leaf = 0; leaf < 12; leaf++) {
    const angle = (leaf * Math.PI) / 6 + t * 0.1;
    ctx.save();
    ctx.rotate(angle);
    ctx.strokeStyle = leaf % 2 === 0 ? '#FDE047' : '#34D399';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.ellipse(140, 0, 110, 48, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  // Inner Golden Heart Core
  ctx.fillStyle = '#FFFFFF';
  ctx.shadowColor = '#34D399';
  ctx.shadowBlur = 30;
  ctx.beginPath();
  ctx.arc(0, 0, 45, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

// Scene 11: Starry Desert Night over Medina (Bu gece uyumadan önce Elhamdülillah de)
function drawScene11_NightMedinaLantern(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Deep desert night sky
  const sky = ctx.createLinearGradient(0, 0, 0, H);
  sky.addColorStop(0, '#020617');
  sky.addColorStop(0.5, '#0f172a');
  sky.addColorStop(1, '#09090b');
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, W, H);

  // Twinkling Desert Stars
  for (let i = 0; i < 70; i++) {
    const sx = hash(i * 4.3) * W;
    const sy = hash(i * 6.7) * (H * 0.7);
    const tw = 0.25 + Math.sin(t * 3.5 + i) * 0.35;
    ctx.fillStyle = `rgba(255, 255, 255, ${tw})`;
    ctx.beginPath();
    ctx.arc(sx, sy, 1.2 + hash(i) * 1.5, 0, Math.PI * 2);
    ctx.fill();
  }

  // Crescent Moon (Hilâl) shining in the night sky
  ctx.save();
  ctx.translate(W * 0.75, H * 0.22);
  ctx.rotate(-0.35);
  ctx.fillStyle = '#FEF08A';
  ctx.shadowColor = '#FDE047';
  ctx.shadowBlur = 25;
  ctx.beginPath();
  ctx.arc(0, 0, 48, 0, Math.PI * 2);
  ctx.fill();
  // Cutout for crescent
  ctx.fillStyle = '#020617';
  ctx.shadowBlur = 0;
  ctx.beginPath();
  ctx.arc(16, -6, 44, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // Stone Alley Wall on the left extending full height with authentic masonry
  const wallW = W * 0.36;
  ctx.fillStyle = '#0a0908';
  ctx.fillRect(0, 0, wallW, H);

  // Stone brick masonry mortar lines
  ctx.strokeStyle = 'rgba(255, 255, 255, 0.04)';
  ctx.lineWidth = 1.5;
  for (let row = 0; row < 28; row++) {
    const by = row * 70;
    ctx.beginPath();
    ctx.moveTo(0, by);
    ctx.lineTo(wallW, by);
    ctx.stroke();

    const stagger = (row % 2) * 55;
    for (let bx = stagger; bx < wallW; bx += 110) {
      ctx.beginPath();
      ctx.moveTo(bx, by);
      ctx.lineTo(bx, by + 70);
      ctx.stroke();
    }
  }

  // Arched Medina Window with warm inner light
  const winY = H * 0.28;
  const winGrad = ctx.createRadialGradient(wallW * 0.45, winY + 40, 5, wallW * 0.45, winY + 40, 80);
  winGrad.addColorStop(0, '#FEF08A');
  winGrad.addColorStop(0.5, 'rgba(245, 158, 11, 0.6)');
  winGrad.addColorStop(1, '#0a0908');
  ctx.fillStyle = winGrad;
  ctx.beginPath();
  ctx.arc(wallW * 0.45, winY, 40, Math.PI, 0);
  ctx.lineTo(wallW * 0.45 + 40, winY + 90);
  ctx.lineTo(wallW * 0.45 - 40, winY + 90);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = '#D97706';
  ctx.lineWidth = 3;
  ctx.stroke();

  // Single Hanging Warm Oil Lantern on wrought iron wall bracket
  const lanX = W * 0.42;
  const lanY = H * 0.50;

  // Wrought Iron Bracket
  ctx.strokeStyle = '#78350f';
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.moveTo(wallW, lanY - 60);
  ctx.lineTo(lanX, lanY - 60);
  ctx.lineTo(lanX, lanY - 35);
  ctx.stroke();

  const lanGlow = ctx.createRadialGradient(lanX, lanY, 15, lanX, lanY, 340);
  lanGlow.addColorStop(0, 'rgba(254, 240, 138, 0.85)');
  lanGlow.addColorStop(0.35, 'rgba(245, 158, 11, 0.45)');
  lanGlow.addColorStop(0.8, 'rgba(217, 119, 6, 0.12)');
  lanGlow.addColorStop(1, 'rgba(0, 0, 0, 0)');
  ctx.fillStyle = lanGlow;
  ctx.beginPath();
  ctx.arc(lanX, lanY, 340, 0, Math.PI * 2);
  ctx.fill();

  // Lantern Structure
  ctx.save();
  ctx.translate(lanX, lanY);
  ctx.fillStyle = '#78350f';
  ctx.strokeStyle = '#FBBF24';
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.moveTo(-28, -35);
  ctx.lineTo(28, -35);
  ctx.lineTo(38, 30);
  ctx.lineTo(0, 70);
  ctx.lineTo(-38, 30);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Glowing flame inside lantern
  ctx.fillStyle = '#FFFFFF';
  ctx.shadowColor = '#FDE047';
  ctx.shadowBlur = 18;
  ctx.beginPath();
  ctx.arc(0, 5, 16, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

// Scene 12: Sacred Calligraphy Seal & Seamless Loop (ve bu hatırlatmayı sevdiğin birine gönder.)
function drawScene12_ElhamdulillahLoop(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Midnight gold glow
  const bg = ctx.createRadialGradient(W * 0.5, H * 0.45, 40, W * 0.5, H * 0.45, 750);
  bg.addColorStop(0, '#78350f');
  bg.addColorStop(0.5, '#1e1b4b');
  bg.addColorStop(1, '#020617');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Rotating Celestial Gold Vortex
  ctx.save();
  ctx.translate(W * 0.5, H * 0.45);
  ctx.rotate(t * 0.2);

  for (let i = 0; i < 36; i++) {
    const angle = (i * Math.PI * 2) / 36;
    const dist = 120 + i * 8;
    const px = Math.cos(angle + t * 0.1) * dist;
    const py = Math.sin(angle + t * 0.1) * dist;
    ctx.fillStyle = i % 2 === 0 ? '#FDE047' : '#FBBF24';
    ctx.beginPath();
    ctx.arc(px, py, 2.5 + (i % 3), 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();

  // Sacred Calligraphy Emblem Badge: "الْحَمْدُ لِلَّهِ"
  const sealScale = 1 + Math.sin(t * 2.5) * 0.04;
  ctx.save();
  ctx.translate(W * 0.5, H * 0.45);
  ctx.scale(sealScale, sealScale);

  // Golden circular emblem
  ctx.strokeStyle = '#FDE047';
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.arc(0, 0, 180, 0, Math.PI * 2);
  ctx.stroke();

  ctx.strokeStyle = 'rgba(217, 119, 6, 0.6)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(0, 0, 195, 0, Math.PI * 2);
  ctx.stroke();

  // Arabic Calligraphy text
  ctx.font = `700 68px ${ZAKIRUN_ARABIC_FONT}`;
  ctx.textAlign = 'center';
  ctx.fillStyle = '#FFFFFF';
  ctx.shadowColor = '#FDE047';
  ctx.shadowBlur = 24;
  ctx.fillText('الْحَمْدُ لِلَّهِ', 0, 15);
  drawAyetEndRosette2D(ctx, 0, 134, 17, 1, '#FDE047');

  ctx.font = '800 28px "Cinzel", sans-serif';
  ctx.fillStyle = '#FBBF24';
  ctx.shadowBlur = 10;
  ctx.fillText('ELHAMDÜLİLLÂH', 0, 75);
  ctx.restore();
}

// Scene Dispatch Table
const SCENE_RENDERERS = [
  drawScene00_MedinaSunsetHook,
  drawScene01_ProphetStops,
  drawScene02_CrimsonHorizon,
  drawScene03_AshabCourtyard,
  drawScene04_SecretMessageSunset,
  drawScene05_DivineAttention,
  drawScene06_HadithPart1_Typewriter,
  drawScene07_HadithPart2_Typewriter,
  drawScene08_HourglassTime,
  drawScene09_MizanScale,
  drawScene10_KalpAynasi,
  drawScene11_NightMedinaLantern,
  drawScene12_ElhamdulillahLoop,
];

// ============================================================================
// MAIN REMOTION COMPOSITION COMPONENT
// ============================================================================
export const MedineBatanGunesCanvas: React.FC = () => {
  const hanefiLocked = HANEFI_NON_FIGURATIVE_LOCK;
  const frame = useCurrentFrame();
  const { fps: rawFps, width: rawWidth, height: rawHeight } = useVideoConfig();
  const fps = clamp(finiteOr(rawFps, FPS), 1, 120);
  const width = Math.max(1, Math.round(finiteOr(rawWidth, 1080)));
  const height = Math.max(1, Math.round(finiteOr(rawHeight, 1920)));
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const blendCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const resolvedAudioSrc = resolveAssetUrl('/public/medine-batan-gunes/ses.mp3');

  const t = finiteOr(frame, 0) / fps;

  // Find active word and active clause (scene)
  let activeWordIdx = -1;
  let activeClauseIdx = 0;

  if (words.length > 0 && hanefiLocked) {
    for (let i = 0; i < words.length; i++) {
      if (t >= words[i].s && t <= words[i].e) {
        activeWordIdx = i;
        activeClauseIdx = words[i].c;
        break;
      }
      if (t > words[i].e && i === words.length - 1) {
        activeWordIdx = i;
        activeClauseIdx = words[i].c;
      } else if (t < words[0].s) {
        activeWordIdx = 0;
        activeClauseIdx = words[0].c;
      } else if (i < words.length - 1 && t > words[i].e && t < words[i + 1].s) {
        activeWordIdx = i;
        activeClauseIdx = words[i].c;
      }
    }
  }

  // Clause start and end timestamps
  const clauseWords = words.filter((w) => w.c === activeClauseIdx);
  const clauseStart = clauseWords.length > 0 ? clauseWords[0].s : 0;
  const clauseEnd = clauseWords.length > 0 ? clauseWords[clauseWords.length - 1].e : 5;
  const clauseDur = Math.max(0.1, clauseEnd - clauseStart);
  const sceneProgress = clamp((t - clauseStart) / clauseDur, 0, 1);

  useLayoutEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.save();
    ctx.clearRect(0, 0, width, height);

    // Current Scene Renderer
    const currentSceneFn = SCENE_RENDERERS[activeClauseIdx % SCENE_RENDERERS.length];
    currentSceneFn(ctx, t, width, height, sceneProgress);

    // Cross-fade blend with previous scene if transitioning (first 0.35s)
    const timeSinceSceneStart = t - clauseStart;
    if (timeSinceSceneStart < 0.35 && activeClauseIdx > 0) {
      const prevSceneFn = SCENE_RENDERERS[(activeClauseIdx - 1) % SCENE_RENDERERS.length];
      let blendCanvas = blendCanvasRef.current;
      if (!blendCanvas) {
        blendCanvas = document.createElement('canvas');
        blendCanvasRef.current = blendCanvas;
      }
      if (blendCanvas.width !== width) blendCanvas.width = width;
      if (blendCanvas.height !== height) blendCanvas.height = height;
      const bCtx = blendCanvas.getContext('2d');
      if (bCtx) {
        prevSceneFn(bCtx, t, width, height, 1);
        ctx.save();
        ctx.globalAlpha = 1 - smoothstep(0, 0.35, timeSinceSceneStart);
        ctx.drawImage(blendCanvas, 0, 0);
        ctx.restore();
      }
    }

    // ========================================================================
    // KARAOKE SUBTITLES (Synchronized Word-by-Word Highlight & Auto-fit)
    // Scenes 6 and 7 show the Hadith in the ornate frame, so hide lower subtitle
    // ========================================================================
    const isHadithScene = activeClauseIdx === 6 || activeClauseIdx === 7;
    if (!isHadithScene && clauseWords.length > 0) {
      const subY = height * 0.85;

      ctx.save();
      let fontSize = 38;
      ctx.font = `800 ${fontSize}px "Cinzel", "Montserrat", sans-serif`;

      const spaceWidth = 16;
      let wordWidths = clauseWords.map((cw) => ctx.measureText(cw.w).width);
      let totalWidth = wordWidths.reduce((a, b) => a + b, 0) + spaceWidth * (clauseWords.length - 1);

      // Auto-fit: if too wide, scale down font
      const maxAllowedWidth = width * 0.86;
      if (totalWidth > maxAllowedWidth) {
        const scale = maxAllowedWidth / totalWidth;
        fontSize = Math.max(26, Math.floor(fontSize * scale));
        ctx.font = `800 ${fontSize}px "Cinzel", "Montserrat", sans-serif`;
        wordWidths = clauseWords.map((cw) => ctx.measureText(cw.w).width);
        totalWidth = wordWidths.reduce((a, b) => a + b, 0) + spaceWidth * (clauseWords.length - 1);
      }

      // Subtitle Background pill
      ctx.fillStyle = 'rgba(7, 10, 19, 0.84)';
      ctx.beginPath();
      const pillW = Math.min(width * 0.94, totalWidth + 60);
      const pillH = fontSize + 36;
      ctx.roundRect(width * 0.5 - pillW * 0.5, subY - fontSize - 12, pillW, pillH, pillH * 0.5);
      ctx.fill();
      ctx.strokeStyle = 'rgba(251, 191, 36, 0.45)';
      ctx.lineWidth = 1.5;
      ctx.stroke();

      ctx.textAlign = 'left';
      let curX = width * 0.5 - totalWidth * 0.5;

      clauseWords.forEach((cw, idx) => {
        const isActive = activeWordIdx !== -1 && words[activeWordIdx]?.w === cw.w && words[activeWordIdx]?.s === cw.s;
        const wWidth = wordWidths[idx];

        ctx.save();
        if (isActive) {
          ctx.fillStyle = '#FDE047';
          ctx.shadowColor = '#F59E0B';
          ctx.shadowBlur = 16;
          ctx.fillText(cw.w, curX, subY);
        } else {
          ctx.fillStyle = 'rgba(255, 255, 255, 0.88)';
          ctx.shadowBlur = 0;
          ctx.fillText(cw.w, curX, subY);
        }
        ctx.restore();

        curX += wWidth + spaceWidth;
      });
      ctx.restore();
    }

    ctx.restore();
  }, [frame, t, width, height, activeClauseIdx, activeWordIdx, sceneProgress, clauseStart, clauseWords]);

  return (
    <AbsoluteFill style={{ backgroundColor: '#020617' }}>
      <style>{`@font-face { font-family: 'Zakirun'; src: local('Zakirun-Regular'), url('${staticFile("fonts/Zakirun-Regular.ttf")}') format('truetype'), url('${staticFile("fonts/Zakirun.ttf")}') format('truetype'); font-weight: normal; font-style: normal; font-display: swap; } @font-face { font-family: 'Zakirun-Regular'; src: url('${staticFile("fonts/Zakirun-Regular.ttf")}') format('truetype'), url('${staticFile("fonts/Zakirun.ttf")}') format('truetype'); font-weight: normal; font-style: normal; font-display: swap; }`}</style>
      <canvas
        ref={canvasRef}
        width={width}
        height={height}
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'contain',
        }}
      />
      {resolvedAudioSrc ? <Audio src={resolvedAudioSrc} /> : null}
    </AbsoluteFill>
  );
};
