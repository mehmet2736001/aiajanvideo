import { clamp, finiteOr, withAlpha } from "./mathUtils";

export const PARTICLE_MODE_IDS = [
  "rising_sparks",
  "orbital_dust",
  "inward_shield",
  "outward_pulse",
  "falling_rain",
  "spiral_vortex",
  "nur_fireflies",
  "gentle_snow",
  "rose_petals_drift",
  "starlight_twinkle",
  "golden_embers",
  "ink_motes",
  "shooting_stars",
  "bokeh_spheres",
  "rising_bubbles",
  "sand_wind_grains",
  "prism_shards",
  "autumn_leaves_drift",
  "diamond_dust",
  "mist_wisps",
  "rune_glints",
  "cosmic_comets",
  "sunbeam_motes",
  "emerald_spores",
  "lantern_sparks",
  "feather_down",
  "wave_spray",
  "halo_rings_drift",
] as const;

export interface ParticleSeed {
  x: number;
  y: number;
  r: number;
  speed: number;
  phase: number;
  drift: number;
  alpha: number;
}

/**
 * 28 farklı prosedürel parçacık atmosfer motorunu çizer.
 */
export function renderParticleAtmosphere(
  ctx: CanvasRenderingContext2D,
  particleMode: string | undefined,
  rawW: number,
  rawH: number,
  rawT: number,
  _p: number,
  palette: [string, string, string, string, string],
  rawParticles: ParticleSeed[]
): void {
  if (!ctx || !Array.isArray(rawParticles) || rawParticles.length === 0) {
    return;
  }
  const mode = particleMode || "rising_sparks";
  const W = Math.max(1, finiteOr(rawW, 1080));
  const H = Math.max(1, finiteOr(rawH, 1920));
  const t = finiteOr(rawT, 0);
  const cMid = palette?.[1] || "#0d2a2f";
  const cAccent = palette?.[3] || "#d4af37";
  const cGlow = palette?.[4] || "#fef3c7";
  const particles: ParticleSeed[] = rawParticles.map((pt) => ({
    x: clamp(finiteOr(pt?.x, 0.5), 0, 1),
    y: clamp(finiteOr(pt?.y, 0.5), 0, 1),
    r: Math.max(0.8, finiteOr(pt?.r, 2.0)),
    speed: clamp(finiteOr(pt?.speed, 0.02), 0.001, 2.0),
    phase: finiteOr(pt?.phase, 0),
    drift: clamp(finiteOr(pt?.drift, 0.02), -1, 1),
    alpha: clamp(finiteOr(pt?.alpha, 0.6), 0, 1),
  }));
  const cx = W * 0.5;
  const cy = H * 0.45;

  ctx.save();
  try {
    switch (mode) {
      case "orbital_dust": {
        // Sinema Motoru Yükseltmesi #80D: 3-derinlikli yörünge bokeh hâlesi + optik parlama
        ctx.globalCompositeOperation = "lighter";
        particles.forEach((pt, idx) => {
          const rad = 110 + (idx / particles.length) * 480;
          const ang = pt.phase + t * (0.18 + pt.speed * 2.5) * (idx % 2 === 0 ? 1 : -0.7);
          const px = cx + Math.cos(ang) * rad;
          const py = cy + Math.sin(ang) * rad * 0.58 + pt.drift * 800;
          const tw = 0.45 + 0.55 * Math.sin(t * 2 + pt.phase);
          const col = idx % 3 === 0 ? cGlow : cAccent;
          if (idx % 4 === 0) {
            const halo = ctx.createRadialGradient(px, py, 0.5, px, py, pt.r * 3.8);
            halo.addColorStop(0, withAlpha("#ffffff", pt.alpha * tw * 0.85));
            halo.addColorStop(0.4, withAlpha(col, pt.alpha * tw * 0.42));
            halo.addColorStop(1, "transparent");
            ctx.fillStyle = halo;
            ctx.beginPath();
            ctx.arc(px, py, pt.r * 3.8, 0, Math.PI * 2);
            ctx.fill();
          } else {
            ctx.fillStyle = col;
            ctx.globalAlpha = pt.alpha * tw;
            ctx.beginPath();
            ctx.arc(px, py, pt.r, 0, Math.PI * 2);
            ctx.fill();
            ctx.globalAlpha = 1;
          }
        });
        break;
      }

      case "inward_shield": {
        ctx.globalCompositeOperation = "lighter";
        particles.forEach((pt, idx) => {
          const prog = (pt.y + t * pt.speed * 1.4) % 1;
          const dist = (1 - prog) * 620 + 70;
          const ang = pt.phase + prog * 1.2;
          const px = cx + Math.cos(ang) * dist;
          const py = cy + Math.sin(ang) * dist * 1.1;
          const al = pt.alpha * Math.sin(prog * Math.PI);
          const rad = pt.r * (0.6 + (1 - prog) * 0.85);
          const col = idx % 4 === 0 ? "#ffffff" : cAccent;
          ctx.strokeStyle = withAlpha(col, al * 0.38);
          ctx.lineWidth = Math.max(1, rad * 0.55);
          ctx.beginPath();
          ctx.moveTo(px, py);
          ctx.lineTo(cx + Math.cos(ang - 0.08) * (dist + 26), cy + Math.sin(ang - 0.08) * (dist + 26) * 1.1);
          ctx.stroke();
          ctx.fillStyle = withAlpha(col, al);
          ctx.beginPath();
          ctx.arc(px, py, rad, 0, Math.PI * 2);
          ctx.fill();
        });
        break;
      }

      case "outward_pulse": {
        ctx.globalCompositeOperation = "lighter";
        particles.forEach((pt, idx) => {
          const prog = (pt.x + t * pt.speed * 1.6) % 1;
          const dist = 30 + prog * 680;
          const ang = pt.phase;
          const px = cx + Math.cos(ang) * dist;
          const py = cy + Math.sin(ang) * dist * 1.25;
          const al = pt.alpha * (1 - prog);
          const rad = pt.r * (0.7 + prog * 1.2);
          const col = idx % 3 === 0 ? cGlow : cAccent;
          if (idx % 3 === 0) {
            const g = ctx.createRadialGradient(px, py, 0.5, px, py, rad * 3.2);
            g.addColorStop(0, withAlpha("#ffffff", al * 0.8));
            g.addColorStop(0.4, withAlpha(col, al * 0.4));
            g.addColorStop(1, "transparent");
            ctx.fillStyle = g;
            ctx.beginPath();
            ctx.arc(px, py, rad * 3.2, 0, Math.PI * 2);
            ctx.fill();
          } else {
            ctx.fillStyle = withAlpha(col, al);
            ctx.beginPath();
            ctx.arc(px, py, rad, 0, Math.PI * 2);
            ctx.fill();
          }
        });
        break;
      }

      case "falling_rain": {
        ctx.lineCap = "round";
        particles.forEach((pt, idx) => {
          const depthScale = idx % 3 === 0 ? 1.35 : idx % 3 === 1 ? 0.95 : 0.65;
          const px = ((pt.x + t * 0.03 * depthScale + Math.sin(pt.phase) * 0.02) % 1) * W;
          const py = ((pt.y + t * (0.35 + pt.speed * 4) * depthScale) % 1) * H;
          const len = (24 + pt.r * 7) * depthScale;
          const rGrad = ctx.createLinearGradient(px, py, px - 8 * depthScale, py + len);
          rGrad.addColorStop(0, "transparent");
          rGrad.addColorStop(1, withAlpha(idx % 3 === 0 ? cGlow : cAccent, pt.alpha * 0.65 * depthScale));
          ctx.strokeStyle = rGrad;
          ctx.lineWidth = Math.max(1, pt.r * 0.45 * depthScale);
          ctx.beginPath();
          ctx.moveTo(px, py);
          ctx.lineTo(px - 8 * depthScale, py + len);
          ctx.stroke();
        });
        break;
      }

      case "spiral_vortex": {
        // Sinema Motoru Yükseltmesi #81D: Sarmal ışık izleri + radyal bokeh parlaması
        ctx.globalCompositeOperation = "lighter";
        particles.forEach((pt, idx) => {
          const prog = (pt.y + t * pt.speed * 1.8) % 1;
          const rad = 55 + prog * 560;
          const ang = pt.phase + prog * Math.PI * 4 + t * 0.55;
          const px = cx + Math.cos(ang) * rad;
          const py = cy + Math.sin(ang) * rad * 0.72 - (prog - 0.5) * 260;
          const al = pt.alpha * Math.sin(prog * Math.PI);
          const col = idx % 4 === 0 ? "#ffffff" : cAccent;
          if (idx % 4 === 0) {
            const g = ctx.createRadialGradient(px, py, 0.5, px, py, pt.r * 3.4);
            g.addColorStop(0, withAlpha("#ffffff", al * 0.85));
            g.addColorStop(0.45, withAlpha(col, al * 0.42));
            g.addColorStop(1, "transparent");
            ctx.fillStyle = g;
            ctx.beginPath();
            ctx.arc(px, py, pt.r * 3.4, 0, Math.PI * 2);
            ctx.fill();
          } else {
            ctx.fillStyle = withAlpha(col, al);
            ctx.beginPath();
            ctx.arc(px, py, pt.r, 0, Math.PI * 2);
            ctx.fill();
          }
        });
        break;
      }

      case "nur_fireflies": {
        ctx.globalCompositeOperation = "lighter";
        particles.forEach((pt, idx) => {
          const px = ((pt.x + Math.sin(t * 0.65 + pt.phase) * 0.06 + 1) % 1) * W;
          const py = ((pt.y + Math.cos(t * 0.52 + pt.phase * 1.3) * 0.05 + 1) % 1) * H;
          const pulse = 0.25 + 0.75 * Math.pow(0.5 + 0.5 * Math.sin(t * 3.1 + pt.phase), 2);
          const rad = pt.r * 3.4 * pulse;
          const g = ctx.createRadialGradient(px, py, 0, px, py, Math.max(2, rad * 2.6));
          g.addColorStop(0, withAlpha(idx % 3 === 0 ? "#ffffff" : cGlow, pt.alpha * pulse));
          g.addColorStop(0.5, withAlpha(cAccent, pt.alpha * pulse * 0.48));
          g.addColorStop(1, "transparent");
          ctx.fillStyle = g;
          ctx.globalAlpha = 1;
          ctx.beginPath();
          ctx.arc(px, py, Math.max(2, rad * 2.6), 0, Math.PI * 2);
          ctx.fill();
        });
        break;
      }

      case "gentle_snow": {
        particles.forEach((pt, idx) => {
          const depth = idx % 3 === 0 ? 1.45 : idx % 3 === 1 ? 0.95 : 0.6;
          const px = ((pt.x + Math.sin(t * 0.9 * depth + pt.phase) * 0.045 + 1) % 1) * W;
          const py = ((pt.y + t * (pt.speed * 0.7 + 0.015) * depth) % 1) * H;
          const r = pt.r * 1.25 * depth;
          const g = ctx.createRadialGradient(px, py, 0, px, py, r * 2.1);
          g.addColorStop(0, withAlpha(idx % 3 === 0 ? "#ffffff" : cGlow, pt.alpha * 0.75 * depth));
          g.addColorStop(1, "transparent");
          ctx.fillStyle = g;
          ctx.beginPath();
          ctx.arc(px, py, r * 2.1, 0, Math.PI * 2);
          ctx.fill();
        });
        break;
      }

      case "rose_petals_drift":
      case "autumn_leaves_drift": {
        const isAutumn = mode === "autumn_leaves_drift";
        particles.slice(0, 42).forEach((pt, idx) => {
          const depth = idx % 3 === 0 ? 1.35 : idx % 3 === 1 ? 0.95 : 0.65;
          const px = ((pt.x + Math.sin(t * 1.1 + pt.phase) * 0.08 + t * 0.02 * depth + 1) % 1) * W;
          const py = ((pt.y + t * (pt.speed * 0.9 + 0.025) * depth) % 1) * H;
          const rot = t * 1.6 + pt.phase;
          const scaleX = 0.55 + 0.45 * Math.abs(Math.cos(t * 1.9 + pt.phase));
          ctx.save();
          ctx.translate(px, py);
          ctx.rotate(rot);
          ctx.scale(scaleX * depth, depth);
          ctx.globalAlpha = pt.alpha * 0.76;
          const baseCol = isAutumn
            ? (idx % 2 === 0 ? "#d97706" : "#b45309")
            : (idx % 2 === 0 ? "#fb7185" : cGlow);
          ctx.fillStyle = baseCol;
          ctx.beginPath();
          ctx.moveTo(-pt.r * 2.5, 0);
          ctx.quadraticCurveTo(0, -pt.r * 1.7, pt.r * 2.5, 0);
          ctx.quadraticCurveTo(0, pt.r * 1.7, -pt.r * 2.5, 0);
          ctx.fill();
          ctx.strokeStyle = withAlpha("#ffffff", 0.26);
          ctx.lineWidth = 0.8;
          ctx.beginPath();
          ctx.moveTo(-pt.r * 2.1, 0);
          ctx.lineTo(pt.r * 2.1, 0);
          ctx.stroke();
          ctx.restore();
        });
        break;
      }

      case "starlight_twinkle":
      case "diamond_dust": {
        ctx.globalCompositeOperation = "lighter";
        const flares = mode === "diamond_dust" ? 28 : 44;
        particles.slice(0, flares).forEach((pt, idx) => {
          const px = pt.x * W;
          const py = pt.y * H * 0.88;
          const tw = Math.pow(0.5 + 0.5 * Math.sin(t * (2.5 + pt.speed * 20) + pt.phase), 3);
          const arm = (3.5 + pt.r * 3.8) * tw;
          const col = idx % 2 === 0 ? "#ffffff" : cAccent;
          const sg = ctx.createRadialGradient(px, py, 0, px, py, Math.max(2, arm * 0.9));
          sg.addColorStop(0, withAlpha("#ffffff", pt.alpha * tw * 0.9));
          sg.addColorStop(0.5, withAlpha(col, pt.alpha * tw * 0.35));
          sg.addColorStop(1, "transparent");
          ctx.fillStyle = sg;
          ctx.beginPath();
          ctx.arc(px, py, Math.max(2, arm * 0.9), 0, Math.PI * 2);
          ctx.fill();
          ctx.strokeStyle = withAlpha(col, pt.alpha * tw);
          ctx.lineWidth = 1.4;
          ctx.beginPath();
          ctx.moveTo(px - arm, py);
          ctx.lineTo(px + arm, py);
          ctx.moveTo(px, py - arm);
          ctx.lineTo(px, py + arm);
          ctx.stroke();
        });
        break;
      }

      case "golden_embers":
      case "lantern_sparks": {
        // Sinema Motoru Yükseltmesi #82D: Kor alev parlaması + yumuşak bokeh hâlesi
        ctx.globalCompositeOperation = "lighter";
        particles.forEach((pt, idx) => {
          const prog = (pt.y + t * (pt.speed * 1.6 + 0.04)) % 1;
          const px = ((pt.x + Math.sin(t * 2.4 + pt.phase) * 0.035 + 1) % 1) * W;
          const py = (1 - prog) * H;
          const flicker = 0.4 + 0.6 * Math.sin(t * 8 + pt.phase);
          const al = pt.alpha * flicker * (1 - prog * 0.48);
          const col = idx % 3 === 0 ? "#fde047" : idx % 2 === 0 ? "#fb923c" : cAccent;
          if (idx % 3 === 0) {
            const eg = ctx.createRadialGradient(px, py, 0.5, px, py, pt.r * 3.8);
            eg.addColorStop(0, withAlpha("#ffffff", al * 0.88));
            eg.addColorStop(0.4, withAlpha(col, al * 0.48));
            eg.addColorStop(1, "transparent");
            ctx.fillStyle = eg;
            ctx.beginPath();
            ctx.arc(px, py, pt.r * 3.8, 0, Math.PI * 2);
            ctx.fill();
          } else {
            ctx.fillStyle = withAlpha(col, al);
            ctx.beginPath();
            ctx.ellipse(px, py, pt.r * 0.9, pt.r * 1.6, Math.sin(t + pt.phase) * 0.3, 0, Math.PI * 2);
            ctx.fill();
          }
        });
        break;
      }

      case "ink_motes": {
        // Yükseltme #114: 3-derinlikli altın varak tezhip yayları & yumuşak nur hâlesi
        ctx.globalCompositeOperation = "lighter";
        particles.slice(0, 40).forEach((pt, idx) => {
          const depth = idx % 3 === 0 ? 1.35 : idx % 3 === 1 ? 0.95 : 0.65;
          const px = ((pt.x + Math.cos(t * 0.32 * depth + pt.phase) * 0.045 + 1) % 1) * W;
          const py = ((pt.y - t * pt.speed * 0.48 * depth + 10) % 1) * H;
          const col = idx % 2 === 0 ? cAccent : cGlow;
          const rad = pt.r * 2.8 * depth;
          const ig = ctx.createRadialGradient(px, py, 0.4, px, py, rad * 1.4);
          ig.addColorStop(0, withAlpha(col, pt.alpha * 0.34));
          ig.addColorStop(1, "transparent");
          ctx.fillStyle = ig;
          ctx.beginPath();
          ctx.arc(px, py, rad * 1.4, 0, Math.PI * 2);
          ctx.fill();
          ctx.strokeStyle = withAlpha(idx % 3 === 0 ? "#fef3c7" : col, pt.alpha * 0.56);
          ctx.lineWidth = 1.45 * depth;
          ctx.beginPath();
          ctx.arc(px, py, rad, t * 0.4 + pt.phase, t * 0.4 + pt.phase + Math.PI * 1.55);
          ctx.stroke();
        });
        break;
      }

      case "shooting_stars":
      case "cosmic_comets": {
        ctx.globalCompositeOperation = "lighter";
        const count = Math.min(particles.length, mode === "cosmic_comets" ? 10 : 14);
        for (let i = 0; i < count; i++) {
          const pt = particles[i];
          const cycle = (t * (0.28 + pt.speed * 3) + pt.phase) % 1;
          const px = (pt.x * 0.7 + cycle * 0.5) * W;
          const py = (pt.y * 0.55 + cycle * 0.38) * H;
          const al = Math.sin(cycle * Math.PI);
          const tail = 62 + pt.r * 20;
          const g = ctx.createLinearGradient(px, py, px - tail, py - tail * 0.65);
          g.addColorStop(0, withAlpha("#ffffff", 0.92 * al));
          g.addColorStop(0.35, withAlpha(i % 2 === 0 ? cGlow : cAccent, 0.55 * al));
          g.addColorStop(1, "transparent");
          ctx.strokeStyle = g;
          ctx.lineWidth = 2.4;
          ctx.beginPath();
          ctx.moveTo(px, py);
          ctx.lineTo(px - tail, py - tail * 0.65);
          ctx.stroke();
          ctx.fillStyle = withAlpha("#ffffff", 0.85 * al);
          ctx.beginPath();
          ctx.arc(px, py, 2.2, 0, Math.PI * 2);
          ctx.fill();
        }
        break;
      }

      case "bokeh_spheres":
      case "halo_rings_drift": {
        // Yükseltme #114: Çift konsantrik parıltı + 3-katmanlı derinlik bokeh'i
        ctx.globalCompositeOperation = "lighter";
        const isRing = mode === "halo_rings_drift";
        particles.slice(0, 26).forEach((pt, idx) => {
          const depth = idx % 3 === 0 ? 1.35 : idx % 3 === 1 ? 0.95 : 0.65;
          const px = ((pt.x + Math.sin(t * 0.25 * depth + pt.phase) * 0.045 + 1) % 1) * W;
          const py = ((pt.y - t * pt.speed * 0.48 * depth + 10) % 1) * H;
          const r = (12 + pt.r * 10) * depth;
          const col = idx % 2 === 0 ? cAccent : cGlow;
          if (isRing) {
            // Yükseltme #151: Halkaların içine soft optik bokeh hâlesi ekle
            const rg = ctx.createRadialGradient(px, py, 0.5, px, py, r * 1.15);
            rg.addColorStop(0, withAlpha("#ffffff", pt.alpha * 0.22));
            rg.addColorStop(0.55, withAlpha(col, pt.alpha * 0.16));
            rg.addColorStop(1, "transparent");
            ctx.fillStyle = rg;
            ctx.beginPath();
            ctx.arc(px, py, r * 1.15, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = withAlpha(col, pt.alpha * 0.44);
            ctx.lineWidth = 1.8;
            ctx.beginPath();
            ctx.arc(px, py, r, 0, Math.PI * 2);
            ctx.stroke();
            ctx.strokeStyle = withAlpha("#ffffff", pt.alpha * 0.24);
            ctx.lineWidth = 1.0;
            ctx.beginPath();
            ctx.arc(px, py, r * 0.58, 0, Math.PI * 2);
            ctx.stroke();
          } else {
            const bg = ctx.createRadialGradient(px, py, r * 0.12, px, py, r * 1.15);
            bg.addColorStop(0, withAlpha("#ffffff", pt.alpha * 0.28));
            bg.addColorStop(0.55, withAlpha(col, pt.alpha * 0.34));
            bg.addColorStop(0.88, withAlpha(col, pt.alpha * 0.14));
            bg.addColorStop(1, "transparent");
            ctx.fillStyle = bg;
            ctx.beginPath();
            ctx.arc(px, py, r * 1.15, 0, Math.PI * 2);
            ctx.fill();
          }
        });
        break;
      }

      case "rising_bubbles": {
        // Yükseltme #114: Additive su kostik parıltılı yükselen rahmet kabarcıkları
        ctx.globalCompositeOperation = "lighter";
        particles.slice(0, 40).forEach((pt, idx) => {
          const depth = idx % 3 === 0 ? 1.3 : idx % 3 === 1 ? 0.95 : 0.65;
          const px = ((pt.x + Math.sin(t * 1.4 + pt.phase) * 0.025 + 1) % 1) * W;
          const py = ((pt.y - t * (pt.speed * 1.4 + 0.03) * depth + 10) % 1) * H;
          const r = (3.4 + pt.r * 2.5) * depth;
          const bGrad = ctx.createRadialGradient(px - r * 0.3, py - r * 0.3, 0.3, px, py, r * 1.3);
          bGrad.addColorStop(0, withAlpha("#ffffff", pt.alpha * 0.45));
          bGrad.addColorStop(0.6, withAlpha(cGlow, pt.alpha * 0.25));
          bGrad.addColorStop(1, "transparent");
          ctx.fillStyle = bGrad;
          ctx.beginPath();
          ctx.arc(px, py, r * 1.3, 0, Math.PI * 2);
          ctx.fill();
          ctx.strokeStyle = withAlpha(cGlow, pt.alpha * 0.68);
          ctx.lineWidth = 1.4;
          ctx.beginPath();
          ctx.arc(px, py, r, 0, Math.PI * 2);
          ctx.stroke();
        });
        break;
      }

      case "sand_wind_grains": {
        // Yükseltme #151: Düz dikdörtgen çubuklar yerine rüzgârla kavislenen aerodinamik çöl kum esintileri
        ctx.lineCap = "round";
        particles.forEach((pt, idx) => {
          const depth = idx % 3 === 0 ? 1.4 : idx % 3 === 1 ? 0.95 : 0.6;
          const px = ((pt.x + t * (0.18 + pt.speed * 3.5) * depth) % 1) * W;
          const py = ((pt.y + Math.sin(t * 1.5 + pt.phase) * 0.025 + 1) % 1) * H;
          const len = pt.r * 5.2 * depth;
          const lift = Math.sin(t * 2.2 + pt.phase) * 6 * depth;
          const sg = ctx.createLinearGradient(px - len, py + lift, px, py);
          sg.addColorStop(0, "transparent");
          sg.addColorStop(1, withAlpha(idx % 2 === 0 ? cAccent : cGlow, pt.alpha * 0.68 * depth));
          ctx.strokeStyle = sg;
          ctx.lineWidth = Math.max(1.1, 1.65 * depth);
          ctx.beginPath();
          ctx.moveTo(px - len, py + lift);
          ctx.quadraticCurveTo(px - len * 0.45, py - lift * 0.6, px, py);
          ctx.stroke();
        });
        break;
      }

      case "prism_shards":
      case "rune_glints": {
        ctx.globalCompositeOperation = "lighter";
        particles.slice(0, 32).forEach((pt, idx) => {
          const px = ((pt.x + pt.drift * t + 10) % 1) * W;
          const py = ((pt.y - t * pt.speed * 0.7 + 10) % 1) * H;
          const rot = t * 1.2 + pt.phase;
          const al = pt.alpha * (0.45 + 0.45 * Math.sin(t * 2 + pt.phase));
          const col = idx % 3 === 0 ? "#67e8f9" : idx % 2 === 0 ? cGlow : cAccent;
          ctx.save();
          ctx.translate(px, py);
          ctx.rotate(rot);
          ctx.fillStyle = withAlpha(col, al * 0.28);
          ctx.strokeStyle = withAlpha(col, al);
          ctx.lineWidth = 1.4;
          const s = pt.r * 2.8;
          ctx.beginPath();
          ctx.moveTo(0, -s * 0.8);
          ctx.lineTo(s * 0.55, 0);
          ctx.lineTo(0, s * 0.8);
          ctx.lineTo(-s * 0.55, 0);
          ctx.closePath();
          ctx.fill();
          ctx.stroke();
          ctx.restore();
        });
        break;
      }

      case "mist_wisps": {
        // Yükseltme #151: 3-derinlikli yatay paralaks sis kümeleri (kare fillRect yerine yumuşak dairesel/eliptik duman hâlesi)
        particles.slice(0, 16).forEach((pt, idx) => {
          const depth = idx % 3 === 0 ? 1.35 : idx % 3 === 1 ? 0.95 : 0.65;
          const px = ((pt.x + t * 0.024 * depth + Math.sin(pt.phase) * 0.05) % 1) * W;
          const py = H * (0.24 + pt.y * 0.62) + Math.sin(t * 0.65 + pt.phase) * 14 * depth;
          const r = (122 + pt.r * 38) * depth;
          const g = ctx.createRadialGradient(px, py, 0, px, py, r);
          g.addColorStop(0, withAlpha(idx % 2 === 0 ? cGlow : cAccent, 0.08 * depth));
          g.addColorStop(0.55, withAlpha(cMid, 0.04));
          g.addColorStop(1, "transparent");
          ctx.fillStyle = g;
          ctx.globalAlpha = 1;
          ctx.beginPath();
          ctx.ellipse(px, py, r * 1.45, r * 0.72, 0, 0, Math.PI * 2);
          ctx.fill();
        });
        break;
      }

      case "sunbeam_motes": {
        ctx.globalCompositeOperation = "lighter";
        particles.forEach((pt, idx) => {
          const bandX = 0.25 + ((pt.x + pt.y * 0.35) % 0.55);
          const px = bandX * W + Math.sin(t * 0.6 + pt.phase) * 18;
          const py = ((pt.y + t * pt.speed * 0.45) % 1) * H;
          const al = pt.alpha * 0.72 * (0.45 + 0.55 * Math.sin(t * 2 + pt.phase));
          const col = idx % 2 === 0 ? cGlow : cAccent;
          if (idx % 3 === 0) {
            const g = ctx.createRadialGradient(px, py, 0.4, px, py, pt.r * 3.4);
            g.addColorStop(0, withAlpha("#ffffff", al * 0.88));
            g.addColorStop(0.45, withAlpha(col, al * 0.42));
            g.addColorStop(1, "transparent");
            ctx.fillStyle = g;
            ctx.beginPath();
            ctx.arc(px, py, pt.r * 3.4, 0, Math.PI * 2);
            ctx.fill();
          } else {
            ctx.fillStyle = withAlpha(col, al);
            ctx.beginPath();
            ctx.arc(px, py, pt.r * 1.1, 0, Math.PI * 2);
            ctx.fill();
          }
        });
        break;
      }

      case "emerald_spores": {
        ctx.globalCompositeOperation = "lighter";
        particles.forEach((pt, idx) => {
          const px = ((pt.x + Math.sin(t * 0.75 + pt.phase) * 0.04 + 1) % 1) * W;
          const py = ((pt.y - t * pt.speed * 0.8 + 10) % 1) * H;
          const col = idx % 3 === 0 ? "#34d399" : idx % 2 === 0 ? "#6ee7b7" : cAccent;
          const g = ctx.createRadialGradient(px, py, 0.4, px, py, pt.r * 2.8);
          g.addColorStop(0, withAlpha("#ffffff", pt.alpha * 0.75));
          g.addColorStop(0.45, withAlpha(col, pt.alpha * 0.5));
          g.addColorStop(1, "transparent");
          ctx.fillStyle = g;
          ctx.beginPath();
          ctx.arc(px, py, pt.r * 2.8, 0, Math.PI * 2);
          ctx.fill();
        });
        break;
      }

      case "feather_down": {
        // Yükseltme #114: Süzülen ipeksi nur şeritleri + yumuşak parıltı (Hanefî estetiği)
        ctx.globalCompositeOperation = "lighter";
        particles.slice(0, 28).forEach((pt, idx) => {
          const depth = idx % 3 === 0 ? 1.3 : idx % 3 === 1 ? 0.95 : 0.65;
          const px = ((pt.x + Math.sin(t * 0.85 + pt.phase) * 0.09 + 1) % 1) * W;
          const py = ((pt.y + t * (pt.speed * 0.55 + 0.014) * depth) % 1) * H;
          ctx.save();
          ctx.translate(px, py);
          ctx.rotate(Math.sin(t * 0.9 + pt.phase) * 0.6);
          ctx.scale(depth, depth);
          const col = idx % 2 === 0 ? "#ffffff" : cGlow;
          const fg = ctx.createRadialGradient(0, 0, 1, 0, 0, pt.r * 3.8);
          fg.addColorStop(0, withAlpha(col, pt.alpha * 0.38));
          fg.addColorStop(1, "transparent");
          ctx.fillStyle = fg;
          ctx.beginPath();
          ctx.arc(0, 0, pt.r * 3.8, 0, Math.PI * 2);
          ctx.fill();
          ctx.strokeStyle = withAlpha(col, pt.alpha * 0.72);
          ctx.lineWidth = 1.8;
          ctx.beginPath();
          ctx.moveTo(-pt.r * 3.2, 0);
          ctx.quadraticCurveTo(0, -pt.r * 1.7, pt.r * 3.2, 0);
          ctx.stroke();
          ctx.restore();
        });
        break;
      }

      case "wave_spray": {
        // Yükseltme #114: 3-derinlikli hacimsel deniz serpintisi & parlak yakamoz damlacıkları
        ctx.globalCompositeOperation = "lighter";
        particles.forEach((pt, idx) => {
          const depth = idx % 3 === 0 ? 1.35 : idx % 3 === 1 ? 0.95 : 0.65;
          const px = ((pt.x + t * 0.09 * depth + Math.sin(pt.phase) * 0.04) % 1) * W;
          const base = H * 0.62 + Math.sin(px * 0.01 + t * 1.8) * 35;
          const py = base + (pt.y - 0.5) * 420;
          const col = idx % 3 === 0 ? "#ffffff" : idx % 2 === 0 ? "#93c5fd" : cAccent;
          const rad = pt.r * 2.8 * depth;
          const wg = ctx.createRadialGradient(px, py, 0.3, px, py, rad);
          wg.addColorStop(0, withAlpha(col, pt.alpha * 0.75));
          wg.addColorStop(0.5, withAlpha(cGlow, pt.alpha * 0.32));
          wg.addColorStop(1, "transparent");
          ctx.fillStyle = wg;
          ctx.beginPath();
          ctx.arc(px, py, rad, 0, Math.PI * 2);
          ctx.fill();
        });
        break;
      }

      case "rising_sparks":
      default: {
        ctx.globalCompositeOperation = "lighter";
        particles.forEach((pt, idx) => {
          const depth = idx % 3 === 0 ? 1.35 : idx % 3 === 1 ? 0.95 : 0.65;
          const px = ((pt.x + Math.sin(t * 0.5 + pt.phase) * pt.drift + 1) % 1) * W;
          const py = ((pt.y - t * pt.speed * depth + 10) % 1) * H;
          const al = pt.alpha * (0.5 + 0.5 * Math.sin(t * 2.4 + pt.phase));
          const col = idx % 4 === 0 ? "#ffffff" : cAccent;
          if (idx % 4 === 0) {
            const g = ctx.createRadialGradient(px, py, 0.5, px, py, pt.r * 3.6 * depth);
            g.addColorStop(0, withAlpha("#ffffff", al * 0.88));
            g.addColorStop(0.42, withAlpha(col, al * 0.42));
            g.addColorStop(1, "transparent");
            ctx.fillStyle = g;
            ctx.beginPath();
            ctx.arc(px, py, pt.r * 3.6 * depth, 0, Math.PI * 2);
            ctx.fill();
          } else {
            ctx.fillStyle = withAlpha(col, al);
            ctx.beginPath();
            ctx.arc(px, py, pt.r * depth, 0, Math.PI * 2);
            ctx.fill();
          }
        });
      }
    }
  } finally {
    ctx.restore();
  }
}
