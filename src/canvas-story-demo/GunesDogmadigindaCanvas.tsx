import React, { useLayoutEffect, useRef } from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import rawWords from './data/gunes-dogmadiginda.kelimeler.json';

export const HANEFI_NON_FIGURATIVE_LOCK = true as const;
export const FPS = 30;
export const TOTAL_DURATION_SEC = 60.0;
export const TOTAL_FRAMES = Math.max(90, Math.round(TOTAL_DURATION_SEC * FPS)); // 1800 frames

export interface GunesProps {
  /** @deprecated Hanefî Fıkhı kalıcı kilidi: figür katmanı her zaman kapalıdır. */
  useCharacter?: boolean;
  /** @deprecated Hanefî Fıkhı kalıcı kilidi: görsel portre her zaman yok sayılır. */
  characterImageUrl?: string | null;
}

const finiteOr = (v: unknown, fallback: number): number =>
  typeof v === 'number' && Number.isFinite(v) ? v : fallback;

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
// 12 BESPOKE SCENE BACKGROUND RENDERERS
// Each scene is 100% unique, procedural, and narrative-driven.
// ============================================================================

// Scene 0: Cozy Dim Bedroom with Glowing Cyan Digital Alarm Clock (07:00 AM)
function drawScene00_BedroomClock(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Midnight teal/indigo bedroom wall
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, '#040711');
  bg.addColorStop(0.6, '#0B132B');
  bg.addColorStop(1, '#070B16');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Venetian blind moonlight shadows cutting diagonally
  ctx.save();
  ctx.rotate((-18 * Math.PI) / 180);
  for (let i = -10; i < 30; i++) {
    const y = i * 90 + Math.sin(t * 0.5) * 5;
    ctx.fillStyle = 'rgba(70, 110, 180, 0.06)';
    ctx.fillRect(-W, y, W * 3, 40);
  }
  ctx.restore();

  // Floating room dust motes
  for (let i = 0; i < 35; i++) {
    const mx = (hash(i * 3) * W + Math.sin(t * 0.4 + i) * 30) % W;
    const my = (hash(i * 7) * H + Math.cos(t * 0.3 + i) * 20) % H;
    const alpha = 0.15 + hash(i) * 0.25;
    ctx.beginPath();
    ctx.arc(mx, my, 1.2 + hash(i) * 1.5, 0, Math.PI * 2);
    ctx.fillStyle = `rgba(147, 197, 253, ${alpha})`;
    ctx.fill();
  }

  // Bedroom Bed & Headboard behind character
  ctx.fillStyle = '#0F172A';
  ctx.fillRect(W * 0.15, H * 0.55, W * 0.70, H * 0.35);
  ctx.fillStyle = '#1E293B';
  ctx.fillRect(W * 0.12, H * 0.52, W * 0.76, 24);

  // Nightstand table silhouette on the right
  ctx.fillStyle = '#090E1A';
  ctx.fillRect(W * 0.68, H * 0.64, W * 0.28, H * 0.36);
  ctx.fillStyle = '#1E293B';
  ctx.fillRect(W * 0.66, H * 0.63, W * 0.32, 14);

  // Glowing Digital Clock Body
  const clockX = W * 0.80;
  const clockY = H * 0.56;
  ctx.save();
  ctx.shadowColor = '#06B6D4';
  ctx.shadowBlur = 32 + Math.sin(t * 4) * 8;
  ctx.fillStyle = '#0F172A';
  ctx.strokeStyle = '#0891B2';
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.roundRect(clockX - 110, clockY - 45, 220, 90, 16);
  ctx.fill();
  ctx.stroke();

  // Digital 07:00 LED Display
  ctx.fillStyle = '#22D3EE';
  ctx.font = 'bold 50px monospace';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  const colon = Math.floor(t * 2) % 2 === 0 ? ':' : ' ';
  ctx.fillText(`07${colon}00`, clockX, clockY - 4);

  ctx.font = 'bold 12px sans-serif';
  ctx.fillStyle = '#38BDF8';
  ctx.fillText('AM · SABAH ALARMI', clockX, clockY + 28);
  ctx.restore();
}

// Scene 1: Window Frame with Draped Curtains looking onto Pitch-Black City
function drawScene01_WindowCurtains(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, p: number) {
  // Pitch-black city outside
  const sky = ctx.createLinearGradient(0, 0, 0, H);
  sky.addColorStop(0, '#010307');
  sky.addColorStop(0.7, '#050914');
  sky.addColorStop(1, '#020308');
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, W, H);

  // Distant Skyscraper Silhouettes (Completely blacked out, no electricity)
  ctx.fillStyle = '#070D1E';
  for (let i = 0; i < 9; i++) {
    const bx = (i * W) / 8 - 40;
    const bw = 90 + hash(i * 11) * 70;
    const bh = 400 + hash(i * 17) * 450;
    ctx.fillRect(bx, H * 0.65 - bh, bw, bh + H * 0.35);

    // Occasional tiny red aviation antenna beacon blinking
    if (i % 2 === 0) {
      const blink = Math.sin(t * 3 + i) > 0.3 ? 0.9 : 0.1;
      ctx.fillStyle = `rgba(239, 68, 68, ${blink})`;
      ctx.beginPath();
      ctx.arc(bx + bw * 0.5, H * 0.65 - bh - 6, 3, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#070D1E';
    }
  }

  // Fog creeping between skyscrapers
  for (let f = 0; f < 4; f++) {
    const fy = H * 0.55 + f * 50;
    const fog = ctx.createLinearGradient(0, fy, 0, fy + 80);
    fog.addColorStop(0, 'rgba(15, 23, 42, 0)');
    fog.addColorStop(0.5, 'rgba(30, 41, 59, 0.4)');
    fog.addColorStop(1, 'rgba(15, 23, 42, 0)');
    ctx.fillStyle = fog;
    ctx.fillRect(0, fy + Math.sin(t * 0.3 + f) * 15, W, 80);
  }

  // Large Arched Window Frame
  ctx.strokeStyle = '#1E293B';
  ctx.lineWidth = 28;
  ctx.strokeRect(60, 100, W - 120, H * 0.66);
  // Cross bars
  ctx.beginPath();
  ctx.moveTo(W * 0.5, 100);
  ctx.lineTo(W * 0.5, H * 0.76);
  ctx.moveTo(60, H * 0.38);
  ctx.lineTo(W - 60, H * 0.38);
  ctx.stroke();

  // Room Parquet Floor under the window
  const floor = ctx.createLinearGradient(0, H * 0.74, 0, H);
  floor.addColorStop(0, '#0F172A');
  floor.addColorStop(1, '#070C18');
  ctx.fillStyle = floor;
  ctx.fillRect(0, H * 0.74, W, H * 0.26);

  // Velvet Drapes (Curtain fold shadows sway gently with opening motion)
  const drapePull = smoothstep(0, 0.8, p);
  ctx.fillStyle = '#0B0F19';
  // Left curtain
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.lineTo(W * 0.38 - drapePull * 130, 0);
  ctx.quadraticCurveTo(W * 0.30 - drapePull * 100, H * 0.45, W * 0.22 - drapePull * 70, H * 0.78);
  ctx.lineTo(0, H * 0.78);
  ctx.closePath();
  ctx.fill();
  // Right curtain
  ctx.beginPath();
  ctx.moveTo(W, 0);
  ctx.lineTo(W * 0.62 + drapePull * 130, 0);
  ctx.quadraticCurveTo(W * 0.70 + drapePull * 100, H * 0.45, W * 0.78 + drapePull * 70, H * 0.78);
  ctx.lineTo(W, H * 0.78);
  ctx.closePath();
  ctx.fill();
}

// Scene 2: Foggy Dark Asphalt Street with Cone Streetlamps
function drawScene02_FoggyStreet(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Midnight Street Sky
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, '#020617');
  bg.addColorStop(0.5, '#0B1120');
  bg.addColorStop(1, '#050811');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Wet Asphalt Ground with Perspective Lines
  const horizonY = H * 0.48;
  const ground = ctx.createLinearGradient(0, horizonY, 0, H);
  ground.addColorStop(0, '#0A0F1D');
  ground.addColorStop(1, '#030712');
  ctx.fillStyle = ground;
  ctx.fillRect(0, horizonY, W, H - horizonY);

  // 3 Curved Iron Streetlamps casting Volumetric Cones
  const lamps = [
    { x: W * 0.22, y: horizonY - 140, h: 360, coneW: 240 },
    { x: W * 0.78, y: horizonY - 180, h: 420, coneW: 280 },
    { x: W * 0.5, y: horizonY - 80, h: 260, coneW: 170 },
  ];

  lamps.forEach((lamp, _idx) => {
    // Volumetric Cone of light
    const cone = ctx.createRadialGradient(lamp.x, lamp.y, 10, lamp.x, lamp.y + lamp.h, lamp.coneW);
    cone.addColorStop(0, 'rgba(251, 191, 36, 0.45)');
    cone.addColorStop(0.4, 'rgba(245, 158, 11, 0.15)');
    cone.addColorStop(1, 'rgba(245, 158, 11, 0)');
    ctx.fillStyle = cone;
    ctx.beginPath();
    ctx.moveTo(lamp.x - 8, lamp.y);
    ctx.lineTo(lamp.x + 8, lamp.y);
    ctx.lineTo(lamp.x + lamp.coneW * 0.7, lamp.y + lamp.h);
    ctx.lineTo(lamp.x - lamp.coneW * 0.7, lamp.y + lamp.h);
    ctx.closePath();
    ctx.fill();

    // Lamp Pole & Fixture
    ctx.strokeStyle = '#334155';
    ctx.lineWidth = 7;
    ctx.beginPath();
    ctx.moveTo(lamp.x - 30, lamp.y + lamp.h);
    ctx.lineTo(lamp.x, lamp.y + 20);
    ctx.quadraticCurveTo(lamp.x + 20, lamp.y - 15, lamp.x, lamp.y);
    ctx.stroke();

    // Glowing Lamp Bulb
    ctx.fillStyle = '#FEF08A';
    ctx.beginPath();
    ctx.arc(lamp.x, lamp.y, 9, 0, Math.PI * 2);
    ctx.fill();
  });

  // Street Puddle Reflections
  for (let i = 0; i < 5; i++) {
    const px = W * (0.2 + hash(i * 5) * 0.6);
    const py = horizonY + 120 + i * 85;
    const pw = 140 + hash(i) * 110;
    const grad = ctx.createRadialGradient(px, py, 5, px, py, pw * 0.5);
    grad.addColorStop(0, 'rgba(245, 158, 11, 0.25)');
    grad.addColorStop(1, 'rgba(245, 158, 11, 0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.ellipse(px, py, pw * 0.5, 14, 0, 0, Math.PI * 2);
    ctx.fill();
  }

  // Drifting volumetric mist
  for (let m = 0; m < 6; m++) {
    const my = horizonY + m * 65 + Math.sin(t * 0.7 + m) * 10;
    const mx = ((t * 25 * (m % 2 === 0 ? 1 : -1) + m * 200) % (W + 300)) - 150;
    const mist = ctx.createRadialGradient(mx, my, 20, mx, my, 220);
    mist.addColorStop(0, 'rgba(148, 163, 184, 0.12)');
    mist.addColorStop(1, 'rgba(15, 23, 42, 0)');
    ctx.fillStyle = mist;
    ctx.fillRect(0, horizonY, W, H - horizonY);
  }
}

// Scene 3: Cybernetic Blue Matrix Screen with Glowing Telemetry Glitches
function drawScene03_CyberMatrix(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Deep obsidian cyberspace
  ctx.fillStyle = '#020617';
  ctx.fillRect(0, 0, W, H);

  // Orthogonal perspective cyan matrix grid
  const cy = H * 0.5;
  ctx.strokeStyle = 'rgba(6, 182, 212, 0.28)';
  ctx.lineWidth = 1.5;

  // Horizon lines
  for (let y = cy; y < H; y += Math.pow((y - cy + 40) / 20, 1.45)) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(W, y);
    ctx.stroke();
  }

  // Radiating vertical grid lines
  for (let x = -W * 0.5; x < W * 1.5; x += 110) {
    ctx.beginPath();
    ctx.moveTo(W * 0.5, cy);
    ctx.lineTo(x + Math.sin(t + x) * 10, H);
    ctx.stroke();
  }

  // Floating Holographic Screens / Notification Windows
  const screens = [
    { x: W * 0.2, y: H * 0.28, w: 220, h: 140, title: 'UYARI: GÜNEŞ BELİRTİSİ YOK' },
    { x: W * 0.75, y: H * 0.32, w: 240, h: 160, title: 'KÜRESEL ŞEBEKE ÇÖKTÜ' },
    { x: W * 0.32, y: H * 0.45, w: 190, h: 110, title: '07:30 · KARANLIK SÜRÜYOR' },
  ];

  screens.forEach((sc, idx) => {
    ctx.save();
    const floatY = sc.y + Math.sin(t * 1.5 + idx * 2) * 12;
    ctx.fillStyle = 'rgba(8, 47, 73, 0.65)';
    ctx.strokeStyle = 'rgba(34, 211, 238, 0.7)';
    ctx.lineWidth = 2;
    ctx.shadowColor = '#06B6D4';
    ctx.shadowBlur = 18;
    ctx.beginPath();
    ctx.roundRect(sc.x - sc.w * 0.5, floatY - sc.h * 0.5, sc.w, sc.h, 12);
    ctx.fill();
    ctx.stroke();

    // Title & Glitch Bars
    ctx.fillStyle = '#E0F2FE';
    ctx.font = 'bold 12px monospace';
    ctx.textAlign = 'center';
    ctx.fillText(sc.title, sc.x, floatY - sc.h * 0.25);

    for (let l = 0; l < 4; l++) {
      const barW = (sc.w * 0.75) * hash(idx * 7 + l);
      ctx.fillStyle = l === 0 ? '#EF4444' : 'rgba(56, 189, 248, 0.6)';
      ctx.fillRect(sc.x - sc.w * 0.38, floatY - sc.h * 0.05 + l * 18, barW, 6);
    }
    ctx.restore();
  });

  // Rising binary telemetry streams
  ctx.fillStyle = 'rgba(56, 189, 248, 0.75)';
  ctx.font = '11px monospace';
  for (let i = 0; i < 22; i++) {
    const bx = (hash(i * 13) * W) | 0;
    const speed = 120 + hash(i) * 180;
    const by = (H - ((t * speed + hash(i * 3) * H) % H)) | 0;
    const bit = hash(i + (t * 5 | 0)) > 0.5 ? '1' : '0';
    ctx.fillText(bit, bx, by);
  }
}

// Scene 4: Sirens & Panic Waves with Red & Blue Emergency Beams
function drawScene04_SirensPanic(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Ominous deep charcoal city
  ctx.fillStyle = '#09090B';
  ctx.fillRect(0, 0, W, H);

  // Severe Emergency Dual Beams (Red & Blue 360 rotating beams)
  const sirenAngle = t * 3.5;
  const sx = W * 0.5;
  const sy = H * 0.42;

  // Blue Searchlight Beam
  ctx.save();
  ctx.translate(sx, sy);
  ctx.rotate(sirenAngle);
  const blueBeam = ctx.createRadialGradient(0, 0, 20, 0, 800, 450);
  blueBeam.addColorStop(0, 'rgba(59, 130, 246, 0.75)');
  blueBeam.addColorStop(0.5, 'rgba(37, 99, 235, 0.2)');
  blueBeam.addColorStop(1, 'rgba(37, 99, 235, 0)');
  ctx.fillStyle = blueBeam;
  ctx.beginPath();
  ctx.moveTo(-15, 0);
  ctx.lineTo(15, 0);
  ctx.lineTo(400, 950);
  ctx.lineTo(-400, 950);
  ctx.closePath();
  ctx.fill();
  ctx.restore();

  // Red Searchlight Beam (Opposite 180 deg)
  ctx.save();
  ctx.translate(sx, sy);
  ctx.rotate(sirenAngle + Math.PI);
  const redBeam = ctx.createRadialGradient(0, 0, 20, 0, 800, 450);
  redBeam.addColorStop(0, 'rgba(239, 68, 68, 0.85)');
  redBeam.addColorStop(0.5, 'rgba(220, 38, 38, 0.25)');
  redBeam.addColorStop(1, 'rgba(220, 38, 38, 0)');
  ctx.fillStyle = redBeam;
  ctx.beginPath();
  ctx.moveTo(-15, 0);
  ctx.lineTo(15, 0);
  ctx.lineTo(400, 950);
  ctx.lineTo(-400, 950);
  ctx.closePath();
  ctx.fill();
  ctx.restore();

  // High-contrast City Skyline Backdrop illuminated by the sirens
  ctx.fillStyle = '#0F172A';
  for (let i = 0; i < 11; i++) {
    const bw = 85 + hash(i * 3) * 60;
    const bx = i * 105 - 30;
    const bh = 500 + hash(i * 7) * 450;
    ctx.fillRect(bx, H - bh, bw, bh);
  }

  // Panic Shockwave Rings expanding outward
  for (let r = 0; r < 4; r++) {
    const ringRadius = ((t * 220 + r * 180) % 800) + 50;
    const ringAlpha = (1 - ringRadius / 850) * 0.45;
    ctx.strokeStyle = r % 2 === 0 ? `rgba(239, 68, 68, ${ringAlpha})` : `rgba(59, 130, 246, ${ringAlpha})`;
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.arc(sx, sy, ringRadius, 0, Math.PI * 2);
    ctx.stroke();
  }
}

// Scene 5: Cosmic Clockwork & Gears Mechanism with Golden Sand of Time
function drawScene05_CosmicClockwork(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Antique bronze/obsidian void
  const bg = ctx.createRadialGradient(W * 0.5, H * 0.45, 50, W * 0.5, H * 0.45, 800);
  bg.addColorStop(0, '#1C1305');
  bg.addColorStop(0.6, '#0B0703');
  bg.addColorStop(1, '#020101');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  const cx = W * 0.5;
  const cy = H * 0.42;

  // Function to draw an interlocking brass gear
  const drawGear = (gx: number, gy: number, radius: number, teeth: number, speed: number, color: string) => {
    ctx.save();
    ctx.translate(gx, gy);
    ctx.rotate(t * speed);
    ctx.fillStyle = color;
    ctx.strokeStyle = '#FDE047';
    ctx.lineWidth = 2.5;

    ctx.beginPath();
    for (let i = 0; i < teeth; i++) {
      const a1 = (i / teeth) * Math.PI * 2;
      const a2 = ((i + 0.35) / teeth) * Math.PI * 2;
      const a3 = ((i + 0.65) / teeth) * Math.PI * 2;
      const a4 = ((i + 1.0) / teeth) * Math.PI * 2;
      const rOuter = radius + 18;
      const rInner = radius;

      if (i === 0) ctx.moveTo(Math.cos(a1) * rInner, Math.sin(a1) * rInner);
      else ctx.lineTo(Math.cos(a1) * rInner, Math.sin(a1) * rInner);
      ctx.lineTo(Math.cos(a2) * rOuter, Math.sin(a2) * rOuter);
      ctx.lineTo(Math.cos(a3) * rOuter, Math.sin(a3) * rOuter);
      ctx.lineTo(Math.cos(a4) * rInner, Math.sin(a4) * rInner);
    }
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Center axle & spokes
    ctx.beginPath();
    ctx.arc(0, 0, radius * 0.35, 0, Math.PI * 2);
    ctx.fillStyle = '#0F0903';
    ctx.fill();
    ctx.stroke();

    for (let s = 0; s < 6; s++) {
      const sa = (s / 6) * Math.PI * 2;
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(Math.cos(sa) * radius * 0.85, Math.sin(sa) * radius * 0.85);
      ctx.stroke();
    }
    ctx.restore();
  };

  // Main interlocking gear train
  drawGear(cx, cy, 260, 24, 0.4, 'rgba(217, 119, 6, 0.35)');
  drawGear(cx - 280, cy - 140, 160, 16, -0.65, 'rgba(180, 83, 9, 0.45)');
  drawGear(cx + 270, cy + 120, 180, 18, -0.58, 'rgba(245, 158, 11, 0.4)');

  // Roman Numeral Dial Ring
  ctx.save();
  ctx.strokeStyle = 'rgba(253, 224, 71, 0.35)';
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.arc(cx, cy, 330, 0, Math.PI * 2);
  ctx.stroke();

  const numerals = ['XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI'];
  ctx.font = 'bold 22px serif';
  ctx.fillStyle = '#FDE047';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  numerals.forEach((num, idx) => {
    const na = (idx / 12) * Math.PI * 2 - Math.PI / 2;
    ctx.fillText(num, cx + Math.cos(na) * 365, cy + Math.sin(na) * 365);
  });
  ctx.restore();

  // Golden Sand of Time trickling vertically (reverse stardust)
  for (let i = 0; i < 90; i++) {
    const sx = cx + (hash(i * 19) - 0.5) * 80;
    const sy = ((t * 160 + hash(i * 7) * 600) % 600) + (cy - 300);
    ctx.fillStyle = 'rgba(254, 240, 138, 0.85)';
    ctx.beginPath();
    ctx.arc(sx, sy, 1.2 + hash(i) * 2, 0, Math.PI * 2);
    ctx.fill();
  }
}

// Scene 6: Western Horizon Fissure with Incandescent Violet-Crimson Fracture
function drawScene06_WesternRift(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Deep plum/indigo pre-cataclysm sky
  const sky = ctx.createLinearGradient(0, 0, 0, H);
  sky.addColorStop(0, '#10031E');
  sky.addColorStop(0.5, '#280638');
  sky.addColorStop(0.75, '#5B1148');
  sky.addColorStop(1, '#1A0410');
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, W, H);

  const horizonY = H * 0.74;
  const riftX = W * 0.5;
  const riftY = horizonY - 180;

  // Incandescent glowing tear in the western sky
  ctx.save();
  const riftGlow = ctx.createRadialGradient(riftX, riftY, 15, riftX, riftY, 450);
  riftGlow.addColorStop(0, 'rgba(255, 255, 255, 0.95)');
  riftGlow.addColorStop(0.2, 'rgba(244, 63, 94, 0.85)');
  riftGlow.addColorStop(0.5, 'rgba(168, 85, 247, 0.55)');
  riftGlow.addColorStop(1, 'rgba(79, 70, 229, 0)');
  ctx.fillStyle = riftGlow;
  ctx.beginPath();
  ctx.arc(riftX, riftY, 450, 0, Math.PI * 2);
  ctx.fill();

  // Jagged lightning-like energy rift branches
  ctx.strokeStyle = '#FFFFFF';
  ctx.lineWidth = 4;
  ctx.shadowColor = '#EC4899';
  ctx.shadowBlur = 25;
  ctx.beginPath();
  ctx.moveTo(riftX, horizonY);
  let curX = riftX;
  let curY = horizonY;
  for (let s = 0; s < 12; s++) {
    curX += (hash(s * 13 + (t * 6 | 0)) - 0.5) * 55;
    curY -= 28;
    ctx.lineTo(curX, curY);
  }
  ctx.stroke();

  // Secondary fracture branches
  ctx.strokeStyle = '#F43F5E';
  ctx.lineWidth = 2.5;
  for (let b = 0; b < 4; b++) {
    ctx.beginPath();
    ctx.moveTo(riftX, riftY + b * 20);
    const dir = b % 2 === 0 ? 1 : -1;
    ctx.lineTo(riftX + dir * 140, riftY - 60 + b * 40);
    ctx.lineTo(riftX + dir * 210, riftY - 110 + b * 35);
    ctx.stroke();
  }
  ctx.restore();

  // Mountain Ridge Silhouettes cutting the horizon
  ctx.fillStyle = '#0A020E';
  ctx.beginPath();
  ctx.moveTo(0, H);
  ctx.lineTo(0, horizonY);
  for (let x = 0; x <= W; x += 30) {
    const peak = Math.sin(x * 0.008) * 60 + Math.cos(x * 0.02) * 25;
    ctx.lineTo(x, horizonY - peak);
  }
  ctx.lineTo(W, H);
  ctx.closePath();
  ctx.fill();
}

// Scene 7: Colossal Crimson Sun Rising in the West (Güneş Batıdan Doğuyor!)
function drawScene07_CrimsonSunRising(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, p: number) {
  // Apocalyptic blood crimson sky
  const sky = ctx.createLinearGradient(0, 0, 0, H);
  sky.addColorStop(0, '#190305');
  sky.addColorStop(0.35, '#570D0E');
  sky.addColorStop(0.65, '#991B1B');
  sky.addColorStop(0.85, '#DC2626');
  sky.addColorStop(1, '#450A0A');
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, W, H);

  const sunX = W * 0.5;
  // Colossal Sun ascends from the horizon
  const sunY = H * 0.52 - p * 80;
  const sunRadius = 240 + Math.sin(t * 2) * 12;

  // Massive Multi-Layered Solar Corona
  ctx.save();
  const corona = ctx.createRadialGradient(sunX, sunY, sunRadius * 0.5, sunX, sunY, sunRadius * 2.8);
  corona.addColorStop(0, 'rgba(254, 240, 138, 0.95)');
  corona.addColorStop(0.25, 'rgba(249, 115, 22, 0.85)');
  corona.addColorStop(0.6, 'rgba(220, 38, 38, 0.55)');
  corona.addColorStop(1, 'rgba(153, 27, 27, 0)');
  ctx.fillStyle = corona;
  ctx.beginPath();
  ctx.arc(sunX, sunY, sunRadius * 2.8, 0, Math.PI * 2);
  ctx.fill();

  // Fiery Solar Prominences / Flares arching off the rim
  for (let f = 0; f < 18; f++) {
    const fa = (f / 18) * Math.PI * 2 + t * 0.15;
    const flareLen = 45 + Math.sin(t * 3 + f) * 35;
    const fx1 = sunX + Math.cos(fa) * sunRadius;
    const fy1 = sunY + Math.sin(fa) * sunRadius;
    const fx2 = sunX + Math.cos(fa) * (sunRadius + flareLen);
    const fy2 = sunY + Math.sin(fa) * (sunRadius + flareLen);

    ctx.strokeStyle = f % 2 === 0 ? '#FDE047' : '#F97316';
    ctx.lineWidth = 4 + Math.sin(t + f) * 2;
    ctx.beginPath();
    ctx.moveTo(fx1, fy1);
    ctx.quadraticCurveTo(fx1 + Math.sin(t * 2 + f) * 30, fy1 + Math.cos(t * 2 + f) * 30, fx2, fy2);
    ctx.stroke();
  }

  // Core Incandescent Solar Disc
  const core = ctx.createRadialGradient(sunX, sunY, 10, sunX, sunY, sunRadius);
  core.addColorStop(0, '#FFFFFF');
  core.addColorStop(0.3, '#FEF08A');
  core.addColorStop(0.7, '#EA580C');
  core.addColorStop(1, '#B91C1C');
  ctx.fillStyle = core;
  ctx.beginPath();
  ctx.arc(sunX, sunY, sunRadius, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // Dark Terrain Ridge casting dramatic inverted long shadows forward
  ctx.fillStyle = '#110203';
  ctx.beginPath();
  ctx.moveTo(0, H);
  ctx.lineTo(0, H * 0.77);
  for (let x = 0; x <= W; x += 40) {
    ctx.lineTo(x, H * 0.77 - Math.sin(x * 0.015) * 30);
  }
  ctx.lineTo(W, H);
  ctx.closePath();
  ctx.fill();
}

// Scene 8: Cracked Barren Wasteland & Parched Earth
function drawScene08_BarrenWasteland(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Scorched sepia/copper sky
  const sky = ctx.createLinearGradient(0, 0, 0, H);
  sky.addColorStop(0, '#1C0C04');
  sky.addColorStop(0.5, '#451A03');
  sky.addColorStop(0.7, '#78350F');
  sky.addColorStop(1, '#2E0F04');
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, W, H);

  const horizonY = H * 0.52;

  // Parched Cracked Earth Floor
  const ground = ctx.createLinearGradient(0, horizonY, 0, H);
  ground.addColorStop(0, '#260F06');
  ground.addColorStop(1, '#0C0401');
  ctx.fillStyle = ground;
  ctx.fillRect(0, horizonY, W, H - horizonY);

  // Intricate polygonal crack fissure network
  ctx.strokeStyle = '#D97706';
  ctx.lineWidth = 3;
  ctx.shadowColor = '#F59E0B';
  ctx.shadowBlur = 8;

  // Crack nodes
  for (let row = 0; row < 7; row++) {
    const cy = horizonY + 40 + row * 85;
    for (let col = 0; col < 6; col++) {
      const cx = col * 200 + (hash(row * 7 + col) - 0.5) * 70;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      // Radiating fissure branches
      for (let b = 0; b < 3; b++) {
        const bx = cx + (hash(row * 3 + b + col) - 0.5) * 90;
        const by = cy + 30 + hash(b * 11) * 50;
        ctx.lineTo(bx, by);
      }
      ctx.stroke();
    }
  }

  // Desolate wind / dust squalls blowing horizontally
  ctx.shadowBlur = 0;
  for (let s = 0; s < 12; s++) {
    const sy = horizonY + s * 45 + Math.sin(t * 2 + s) * 8;
    const sx = ((t * 260 + s * 160) % (W + 400)) - 200;
    const dust = ctx.createLinearGradient(sx, sy, sx + 280, sy);
    dust.addColorStop(0, 'rgba(217, 119, 6, 0)');
    dust.addColorStop(0.5, 'rgba(245, 158, 11, 0.25)');
    dust.addColorStop(1, 'rgba(217, 119, 6, 0)');
    ctx.fillStyle = dust;
    ctx.fillRect(sx, sy, 280, 16);
  }
}

// Scene 9: Swirling Fire Embers & Ash Storm (Kor Pişmanlık)
function drawScene09_EmberAshStorm(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Smoky Charred Atmosphere
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, '#0A0303');
  bg.addColorStop(0.6, '#200707');
  bg.addColorStop(0.9, '#450A0A');
  bg.addColorStop(1, '#7F1D1D');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Turbulent volumetric smoke plumes
  for (let sm = 0; sm < 8; sm++) {
    const smY = H - ((t * 80 + sm * 240) % (H + 300));
    const smX = W * 0.5 + Math.sin(t * 0.8 + sm) * 280;
    const smoke = ctx.createRadialGradient(smX, smY, 30, smX, smY, 260);
    smoke.addColorStop(0, 'rgba(30, 10, 10, 0.45)');
    smoke.addColorStop(0.6, 'rgba(15, 5, 5, 0.2)');
    smoke.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = smoke;
    ctx.beginPath();
    ctx.arc(smX, smY, 260, 0, Math.PI * 2);
    ctx.fill();
  }

  // 140+ Rising Burning Embers and Sparks
  for (let e = 0; e < 140; e++) {
    const speed = 90 + hash(e * 3) * 180;
    const ey = H - ((t * speed + hash(e * 7) * H) % H);
    const drift = Math.sin(t * 2 + e) * 45;
    const ex = (hash(e * 17) * W + drift) % W;
    const size = 1.5 + hash(e * 5) * 3.5;

    ctx.save();
    ctx.shadowColor = '#F97316';
    ctx.shadowBlur = 12;
    ctx.fillStyle = e % 3 === 0 ? '#FEF08A' : e % 2 === 0 ? '#F97316' : '#EF4444';
    ctx.beginPath();
    ctx.arc(ex, ey, size, 0, Math.PI * 2);
    ctx.fill();

    // Ember spark trail
    ctx.strokeStyle = 'rgba(249, 115, 22, 0.4)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(ex, ey);
    ctx.lineTo(ex - drift * 0.2, ey + size * 4);
    ctx.stroke();
    ctx.restore();
  }
}

// Scene 10: Descending Heavenly Pillar of Light (Vuslat Nuru)
function drawScene10_DivinePillarOfLight(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Deep emerald/celestial midnight sky
  const sky = ctx.createLinearGradient(0, 0, 0, H);
  sky.addColorStop(0, '#02120C');
  sky.addColorStop(0.45, '#062E20');
  sky.addColorStop(0.8, '#064E3B');
  sky.addColorStop(1, '#021B12');
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, W, H);

  const beamX = W * 0.5;

  // Magnificent Vertical Pillar of Light (God Ray)
  ctx.save();
  const godRay = ctx.createLinearGradient(beamX - 250, 0, beamX + 250, 0);
  godRay.addColorStop(0, 'rgba(16, 185, 129, 0)');
  godRay.addColorStop(0.2, 'rgba(52, 211, 153, 0.35)');
  godRay.addColorStop(0.5, 'rgba(254, 240, 138, 0.85)');
  godRay.addColorStop(0.8, 'rgba(52, 211, 153, 0.35)');
  godRay.addColorStop(1, 'rgba(16, 185, 129, 0)');

  ctx.fillStyle = godRay;
  ctx.beginPath();
  // Conical ray expanding downward
  ctx.moveTo(beamX - 70, 0);
  ctx.lineTo(beamX + 70, 0);
  ctx.lineTo(beamX + 320, H);
  ctx.lineTo(beamX - 320, H);
  ctx.closePath();
  ctx.fill();

  // Floor impact pool of divine light
  const pool = ctx.createRadialGradient(beamX, H * 0.85, 20, beamX, H * 0.85, 340);
  pool.addColorStop(0, 'rgba(254, 240, 138, 0.85)');
  pool.addColorStop(0.4, 'rgba(16, 185, 129, 0.45)');
  pool.addColorStop(1, 'rgba(6, 78, 59, 0)');
  ctx.fillStyle = pool;
  ctx.beginPath();
  ctx.ellipse(beamX, H * 0.85, 340, 90, 0, 0, Math.PI * 2);
  ctx.fill();

  // Ascending Motes of Mercy (Gentle luminous orbs)
  for (let m = 0; m < 55; m++) {
    const mx = beamX + (hash(m * 13) - 0.5) * (180 + (H - m * 15) * 0.15);
    const speed = 40 + hash(m * 7) * 60;
    const my = H - ((t * speed + hash(m * 19) * H) % H);
    const glow = ctx.createRadialGradient(mx, my, 1, mx, my, 10);
    glow.addColorStop(0, '#FFFFFF');
    glow.addColorStop(0.4, '#FEF08A');
    glow.addColorStop(1, 'rgba(16, 185, 129, 0)');
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(mx, my, 8, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
}

// Scene 11: Sacred Islamic Mihrab & Seljuk 8-Pointed Star Halo in Secde
function drawScene11_SacredSecdeMihrab(ctx: CanvasRenderingContext2D, t: number, W: number, H: number, _p: number) {
  // Sacred Emerald & Golden Sanctuary Background
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, '#04140F');
  bg.addColorStop(0.5, '#06291E');
  bg.addColorStop(0.85, '#083E2D');
  bg.addColorStop(1, '#03140E');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  const cx = W * 0.5;
  const archY = H * 0.38;

  // Architectural Golden Mihrab Arch
  ctx.save();
  ctx.strokeStyle = '#FDE047';
  ctx.lineWidth = 4;
  ctx.shadowColor = '#F59E0B';
  ctx.shadowBlur = 20;

  // Outer pointed arch
  ctx.beginPath();
  ctx.moveTo(cx - 360, H * 0.75);
  ctx.lineTo(cx - 360, archY);
  ctx.quadraticCurveTo(cx - 360, archY - 240, cx, archY - 320);
  ctx.quadraticCurveTo(cx + 360, archY - 240, cx + 360, archY);
  ctx.lineTo(cx + 360, H * 0.75);
  ctx.stroke();

  // Inner decorative arch
  ctx.strokeStyle = 'rgba(253, 224, 71, 0.45)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(cx - 320, H * 0.75);
  ctx.lineTo(cx - 320, archY + 20);
  ctx.quadraticCurveTo(cx - 320, archY - 200, cx, archY - 280);
  ctx.quadraticCurveTo(cx + 320, archY - 200, cx + 320, archY + 20);
  ctx.lineTo(cx + 320, H * 0.75);
  ctx.stroke();

  // Slow-Rotating Sacred Seljuk 8-Pointed Star (Selçuklu Yıldızı)
  ctx.translate(cx, archY - 80);
  ctx.rotate(t * 0.08);
  const draw8Star = (rad: number, starColor: string, starWidth: number) => {
    ctx.strokeStyle = starColor;
    ctx.lineWidth = starWidth;
    for (let s = 0; s < 2; s++) {
      ctx.save();
      ctx.rotate((s * Math.PI) / 4);
      ctx.strokeRect(-rad, -rad, rad * 2, rad * 2);
      ctx.restore();
    }
  };

  draw8Star(120, 'rgba(253, 224, 71, 0.65)', 3);
  draw8Star(75, 'rgba(52, 211, 153, 0.55)', 2);
  draw8Star(35, '#FEF08A', 2);
  ctx.restore();

  // Sacred Prayer Rug (Seccade) on Floor
  const rugY = H * 0.72;
  ctx.fillStyle = '#064E3B';
  ctx.beginPath();
  ctx.ellipse(cx, rugY + 120, 420, 150, 0, 0, Math.PI * 2);
  ctx.fill();

  ctx.strokeStyle = '#D4AF37';
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.ellipse(cx, rugY + 120, 390, 135, 0, 0, Math.PI * 2);
  ctx.stroke();

  // Pulsating Halo of Divine Huşu
  const haloR = 260 + Math.sin(t * 1.5) * 20;
  const halo = ctx.createRadialGradient(cx, rugY + 40, 20, cx, rugY + 40, haloR);
  halo.addColorStop(0, 'rgba(253, 224, 71, 0.45)');
  halo.addColorStop(0.5, 'rgba(16, 185, 129, 0.25)');
  halo.addColorStop(1, 'rgba(4, 20, 15, 0)');
  ctx.fillStyle = halo;
  ctx.beginPath();
  ctx.arc(cx, rugY + 40, haloR, 0, Math.PI * 2);
  ctx.fill();
}

// ============================================================================
// 12 SCENE METADATA DEFINITION (STRICT SYNC WITH WHISPER KELIMELER.JSON)
// ============================================================================
interface SceneDef {
  id: number;
  start: number;
  end: number;
  title: string;
  badge: string;
  rimColor: string;
  renderBg: (ctx: CanvasRenderingContext2D, t: number, W: number, H: number, progress: number) => void;
}

const SCENES: SceneDef[] = [
  {
    id: 0,
    start: 0.0,
    end: 4.21,
    title: 'Gözlerini Açtığında Sıradan Bir Sabah',
    badge: '07:00 AM · ALARM',
    rimColor: 'rgba(56, 189, 248, 0.75)',
    renderBg: drawScene00_BedroomClock,
  },
  {
    id: 1,
    start: 4.21,
    end: 9.22,
    title: 'Perdeyi Araladığında Şehrin Karanlığı',
    badge: 'ZİFİRİ KARANLIK',
    rimColor: 'rgba(147, 197, 253, 0.65)',
    renderBg: drawScene01_WindowCurtains,
  },
  {
    id: 2,
    start: 9.22,
    end: 13.87,
    title: 'Sokaklara Dökülen Çaresiz Adımlar',
    badge: 'GÖKYÜZÜ ARAYIŞI',
    rimColor: 'rgba(251, 191, 36, 0.8)',
    renderBg: drawScene02_FoggyStreet,
  },
  {
    id: 3,
    start: 13.87,
    end: 19.02,
    title: 'Mavi Ekranlardan Yayılan Çığlıklar',
    badge: 'DİJİTAL SİNYAL ÇÖKÜŞÜ',
    rimColor: 'rgba(34, 211, 238, 0.85)',
    renderBg: drawScene03_CyberMatrix,
  },
  {
    id: 4,
    start: 19.02,
    end: 22.99,
    title: 'Siren Sesleri ve Panik Dalgaları',
    badge: 'KIRMIZI ALARM',
    rimColor: 'rgba(239, 68, 68, 0.85)',
    renderBg: drawScene04_SirensPanic,
  },
  {
    id: 5,
    start: 22.99,
    end: 27.76,
    title: 'Zamanın Çarkları Artık Geriye Akmıyor',
    badge: 'KOZMİK MİZAN & ZAMAN',
    rimColor: 'rgba(253, 224, 71, 0.85)',
    renderBg: drawScene05_CosmicClockwork,
  },
  {
    id: 6,
    start: 27.76,
    end: 31.97,
    title: 'Ufukta Beklenen O Sarsıcı Hakikat',
    badge: 'BATI UFUK YARIĞI',
    rimColor: 'rgba(236, 72, 153, 0.85)',
    renderBg: drawScene06_WesternRift,
  },
  {
    id: 7,
    start: 31.97,
    end: 36.38,
    title: 'Kızıl Gökyüzü: Güneş Batıdan Doğuyor!',
    badge: 'BÜYÜK ALAMET',
    rimColor: 'rgba(239, 68, 68, 0.95)',
    renderBg: drawScene07_CrimsonSunRising,
  },
  {
    id: 8,
    start: 36.38,
    end: 41.03,
    title: 'Kibirle Dikilen Başlar Toprağa Eğildi',
    badge: 'ÇARE GİTTİ',
    rimColor: 'rgba(245, 158, 11, 0.85)',
    renderBg: drawScene08_BarrenWasteland,
  },
  {
    id: 9,
    start: 41.03,
    end: 45.80,
    title: 'Yılların Gafleti Kor Bir Pişmanlık',
    badge: 'KOR PİŞMANLIK',
    rimColor: 'rgba(239, 68, 68, 0.85)',
    renderBg: drawScene09_EmberAshStorm,
  },
  {
    id: 10,
    start: 45.80,
    end: 49.97,
    title: 'Tövbe Kapısı Kapanmadan Bir Vuslat Nuru',
    badge: 'VUSLAT NURU',
    rimColor: 'rgba(52, 211, 153, 0.9)',
    renderBg: drawScene10_DivinePillarOfLight,
  },
  {
    id: 11,
    start: 49.97,
    end: 60.00,
    title: 'Rabbine Sığınarak Huşu İçinde Secdeye Vardın',
    badge: 'EBEDİ HUŞU & SECDE',
    rimColor: 'rgba(253, 224, 71, 0.95)',
    renderBg: drawScene11_SacredSecdeMihrab,
  },
];

// ============================================================================
// MAIN COMPOSITION
// ============================================================================
export const GunesDogmadigindaCanvas: React.FC<GunesProps> = () => {
  const hanefiLocked = HANEFI_NON_FIGURATIVE_LOCK;

  const frame = useCurrentFrame();
  const { fps: rawFps, width: rawWidth, height: rawHeight } = useVideoConfig();
  const fps = clamp(finiteOr(rawFps, FPS), 1, 120);
  const width = Math.max(1, Math.round(finiteOr(rawWidth, 1080)));
  const height = Math.max(1, Math.round(finiteOr(rawHeight, 1920)));
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const resolvedAudioSrc = resolveAssetUrl('gunes-dogmadiginda/ses.mp3');

  const t = finiteOr(frame, 0) / fps;

  // Active scene lookup
  let activeScene = SCENES[0];
  for (const s of SCENES) {
    if (t >= s.start && t < s.end) {
      activeScene = s;
      break;
    }
  }
  if (t >= SCENES[SCENES.length - 1].end) {
    activeScene = SCENES[SCENES.length - 1];
  }

  const sceneProgress = clamp(
    (t - activeScene.start) / Math.max(0.1, activeScene.end - activeScene.start),
    0,
    1
  );

  // Active subtitle words
  const currentWords = words.filter((w) => w.c === activeScene.id);
  const activeWordIdx = currentWords.findIndex((w) => t >= w.s && t <= w.e);

  useLayoutEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    activeScene.renderBg(ctx, t, width, height, sceneProgress);
  }, [t, width, height, activeScene, sceneProgress]);

  return (
    <AbsoluteFill style={{ backgroundColor: '#020617', overflow: 'hidden' }}>
      {/* 1. Procedural Bespoke Canvas Background */}
      <canvas
        ref={canvasRef}
        width={width}
        height={height}
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          width: '100%',
          height: '100%',
        }}
      />

      {/* 2. Top Header Pill: Story & Bespoke Scene Indicator */}
      <div
        style={{
          position: 'absolute',
          top: '56px',
          left: '48px',
          right: '48px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          zIndex: 40,
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
            background: 'rgba(15, 23, 42, 0.82)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(253, 224, 71, 0.35)',
            borderRadius: '9999px',
            padding: '10px 24px',
            boxShadow: '0 8px 32px rgba(0, 0, 0, 0.5)',
          }}
        >
          <span
            style={{
              width: '10px',
              height: '10px',
              borderRadius: '50%',
              backgroundColor: '#FDE047',
              boxShadow: '0 0 10px #FDE047',
            }}
          />
          <span
            style={{
              fontSize: '15px',
              fontWeight: 800,
              color: '#F8FAFC',
              letterSpacing: '0.04em',
              fontFamily: "'Plus Jakarta Sans', sans-serif",
            }}
          >
            {'Güneş Doğmadığında'.toLocaleUpperCase('tr-TR')}
          </span>
        </div>

        {/* Scene Indicator & Badge */}
        <div
          style={{
            background: 'rgba(15, 23, 42, 0.82)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.15)',
            borderRadius: '9999px',
            padding: '8px 20px',
            fontSize: '13px',
            fontWeight: 700,
            color: '#CBD5E1',
            letterSpacing: '0.05em',
            boxShadow: '0 8px 32px rgba(0, 0, 0, 0.5)',
          }}
        >
          <span style={{ color: '#FDE047' }}>{activeScene.id + 1}</span> / 12 · {activeScene.badge}
        </div>
      </div>

      {/* 3. Pure Aniconic Celestial Compass Crest (Hanefi Non-Figurative Lock) */}
      {hanefiLocked && (
        <svg
          viewBox="0 0 1080 1920"
          style={{
            position: 'absolute',
            top: 0,
            left: 0,
            width: '100%',
            height: '100%',
            pointerEvents: 'none',
            zIndex: 25,
          }}
        >
          <g
            transform={`translate(540, 1450) rotate(${(t * 10).toFixed(2)})`}
            opacity={0.72}
          >
            <circle cx={0} cy={0} r={88} fill="none" stroke={activeScene.rimColor} strokeWidth={2} />
            <rect
              x={-50}
              y={-50}
              width={100}
              height={100}
              fill="none"
              stroke={activeScene.rimColor}
              strokeWidth={1.8}
            />
            <rect
              x={-50}
              y={-50}
              width={100}
              height={100}
              transform="rotate(45)"
              fill="none"
              stroke={activeScene.rimColor}
              strokeWidth={1.8}
            />
          </g>
        </svg>
      )}

      {/* 4. Lower-Third Frosted Glass Subtitles Capsule */}
      <div
        style={{
          position: 'absolute',
          bottom: '80px',
          left: '48px',
          right: '48px',
          padding: '24px 32px',
          borderRadius: '24px',
          background: 'rgba(11, 17, 26, 0.85)',
          backdropFilter: 'blur(24px)',
          border: '1px solid rgba(253, 224, 71, 0.3)',
          boxShadow: '0 20px 50px rgba(0, 0, 0, 0.7)',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 35,
        }}
      >
        <p
          style={{
            margin: 0,
            fontSize: '28px',
            lineHeight: 1.45,
            fontWeight: 600,
            textAlign: 'center',
            color: '#CBD5E1',
            fontFamily: "'Plus Jakarta Sans', sans-serif",
            letterSpacing: '-0.01em',
            unicodeBidi: 'plaintext',
            overflowWrap: 'anywhere',
          }}
        >
          {currentWords.map((item, idx) => {
            const isHighlighted = idx === activeWordIdx;
            const isPast = t > item.e;
            return (
              <span
                key={idx}
                style={{
                  color: isHighlighted ? '#FFDF73' : isPast ? '#FFFFFF' : '#94A3B8',
                  textShadow: isHighlighted ? '0 0 16px rgba(255, 223, 115, 0.9)' : 'none',
                  fontWeight: isHighlighted ? 800 : 600,
                  transition: 'all 0.1s ease',
                  marginRight: '6px',
                  display: 'inline-block',
                  unicodeBidi: 'plaintext',
                  overflowWrap: 'anywhere',
                }}
              >
                {item.w}
              </span>
            );
          })}
        </p>

        {/* Voiceover Seal Badge */}
        <div
          style={{
            marginTop: '12px',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            fontSize: '11px',
            color: '#10B981',
            fontWeight: 700,
            letterSpacing: '0.08em',
          }}
        >
          <span style={{ width: '6px', height: '6px', borderRadius: '50%', backgroundColor: '#10B981' }} />
          <span>{'Turso Derviş (#0001, 114 Hz) · 12 Sahne 60s Sinematik Canvas'.toLocaleUpperCase('tr-TR')}</span>
        </div>
      </div>

      {/* 5. Master Voiceover Audio Track */}
      {resolvedAudioSrc ? <Audio src={resolvedAudioSrc} /> : null}
    </AbsoluteFill>
  );
};
