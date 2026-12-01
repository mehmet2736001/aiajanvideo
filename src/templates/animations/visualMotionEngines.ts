import {
  CanvasSceneContext,
  clamp,
  finiteOr,
  prng,
  sanitizeSceneContext,
  smootherstep,
  traceStarPolygon,
  withAlpha,
} from "./mathUtils";

export const EXTRA_ANIMATION_IDS = [
  "anim_big_bang_expansion",
  "anim_black_hole_accretion",
  "anim_supernova_remnant",
  "anim_binary_star_dance",
  "anim_planetary_conjunction",
  "anim_zodiac_wheel_spin",
  "anim_solar_eclipse_diamond",
  "anim_lunar_phases_cycle",
  "anim_comet_tail_arc",
  "anim_magnetic_field_lines",
  "anim_gravitational_lensing",
  "anim_nebula_pillars_rise",
  "anim_saturn_rings_tilt",
  "anim_star_birth_collapse",
  "anim_cosmic_web_filaments",
  "anim_meteors_radiant_shower",
  "anim_aurora_magnetic_curtain",
  "anim_pulsar_lighthouse_beam",
  "anim_girih_tenfold_star",
  "anim_seljuk_eight_star_bloom",
  "anim_kufic_maze_construct",
  "anim_flower_of_life_unfold",
  "anim_fibonacci_nautilus_spiral",
  "anim_metatron_cube_rotate",
  "anim_arabesque_vine_trace",
  "anim_muqarnas_tiers_project",
  "anim_shamsa_sunburst_rotate",
  "anim_icosahedron_wireframe_spin",
  "anim_penrose_tiling_morph",
  "anim_spirograph_rose_curve",
  "anim_lissajous_harmony_knot",
  "anim_sacred_vesica_piscis",
  "anim_tesseract_4d_projection",
  "anim_mandala_petal_breathing",
  "anim_zellij_mosaic_assemble",
  "anim_octagram_interlock_spin",
  "anim_caustic_light_web",
  "anim_double_slit_interference",
  "anim_laser_crystal_bounce",
  "anim_diffraction_rings",
  "anim_kaleidoscope_facets",
  "anim_chladni_cymatics_plate",
  "anim_standing_wave_harmonics",
  "anim_doppler_shift_rings",
  "anim_hologram_scan_sphere",
  "anim_bioluminescent_spores",
  "anim_halo_coronas_stack",
  "anim_fresnel_lens_focus",
  "anim_aurora_ribbon_weave",
  "anim_ember_tornado_rise",
  "anim_plasma_arc_discharge",
  "anim_polarized_light_cross",
  "anim_escapement_gear_train",
  "anim_pendulum_metronome",
  "anim_foucalt_pendulum_arc",
  "anim_water_clock_clepsydra",
  "anim_pocket_watch_tourbillon",
  "anim_calendar_pages_flutter",
  "anim_seasonal_wheel_turn",
  "anim_candle_time_marks",
  "anim_orrery_clockwork_planets",
  "anim_sand_dune_ripple_shift",
  "anim_tree_rings_growth",
  "anim_hourglass_flip_eternal",
  "anim_dhikr_ring_pulse",
  "anim_breathing_tori_sphere",
  "anim_heart_aura_petals",
  "anim_circular_audio_radar",
  "anim_freq_ribbon_mesh",
  "anim_ney_flute_soundwaves",
  "anim_whisper_echo_dissolve",
  "anim_tear_drop_shimmer",
  "anim_veiled_truth_reveal",
  "anim_inner_mirror_reflection",
  "anim_soul_ascension_stream",
  "anim_calm_pulse_horizon",
  "anim_harmonic_chord_strings",
  "anim_voice_waveform_silk",
  "anim_ink_drop_bloom_paper",
  "anim_reed_pen_bismillah_arc",
  "anim_scroll_unfurl_seal",
  "anim_key_unlock_light_gate",
  "anim_lantern_caravan_row",
  "anim_bridge_arch_build",
  "anim_scales_feather_vs_gold",
  "anim_anchor_deep_sea",
  "anim_lighthouse_rotating_beam",
  "anim_qibla_mihrab_projection",
  "anim_magnifying_truth_glass",
  "anim_quill_signature_flourish",
  "anim_crown_of_wisdom_rays",
  "anim_wax_seal_stamp_glow",
  "anim_butterfly_metamorphosis",
  "anim_migrating_v_flock",
  "anim_ocean_swell_layers",
  "anim_whirlpool_vortex_pull",
  "anim_raindrops_on_window",
  "anim_lightning_branch_fork",
  "anim_snow_crystal_dendrite",
  "anim_wheat_stalks_sway",
  "anim_olive_branch_growth",
  "anim_mountain_mist_drift",
  "anim_river_meander_flow",
  "anim_dome_blueprint_draft",
  "anim_minaret_rise_light",
  "anim_phoenix_ember_rise",
  "anim_roots_mycelium_network",
  "anim_waterfall_mist_veil",
] as const;

export type ExtraAnimationId = (typeof EXTRA_ANIMATION_IDS)[number];

function drawGlowHalo(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  r: number,
  cAccent: string,
  cGlow: string,
  alpha = 0.75
) {
  const sx = finiteOr(x, 0);
  const sy = finiteOr(y, 0);
  const sr = Math.max(0.5, finiteOr(r, 1));
  const sa = clamp(alpha, 0, 1);
  const g = ctx.createRadialGradient(sx, sy, 0, sx, sy, sr);
  g.addColorStop(0, withAlpha("#ffffff", sa));
  g.addColorStop(0.28, withAlpha(cGlow, sa * 0.8));
  g.addColorStop(0.62, withAlpha(cAccent, sa * 0.35));
  g.addColorStop(1, "transparent");
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(sx, sy, sr, 0, Math.PI * 2);
  ctx.fill();
}

function drawGear(
  ctx: CanvasRenderingContext2D,
  cx: number,
  cy: number,
  r: number,
  teeth: number,
  rot: number,
  color: string
) {
  const scx = finiteOr(cx, 0);
  const scy = finiteOr(cy, 0);
  const sr = Math.max(1, finiteOr(r, 10));
  const sTeeth = Math.max(2, Math.floor(finiteOr(teeth, 8)));
  const sRot = finiteOr(rot, 0);
  ctx.save();
  ctx.translate(scx, scy);
  ctx.rotate(sRot);
  ctx.strokeStyle = color;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.arc(0, 0, sr * 0.78, 0, Math.PI * 2);
  ctx.arc(0, 0, sr * 0.25, 0, Math.PI * 2);
  for (let i = 0; i < sTeeth; i++) {
    const a = (i / sTeeth) * Math.PI * 2;
    const x0 = Math.cos(a) * sr * 0.78;
    const y0 = Math.sin(a) * sr * 0.78;
    const x1 = Math.cos(a) * sr;
    const y1 = Math.sin(a) * sr;
    ctx.moveTo(x0, y0);
    ctx.lineTo(x1, y1);
  }
  ctx.stroke();
  ctx.restore();
}

/**
 * 108 benzersiz 2D Canvas görsel animasyon motorunun tamamını çizer.
 */
export function renderExtraVisualAnimation(
  ctx: CanvasRenderingContext2D,
  animId: string,
  sc: CanvasSceneContext
): boolean {
  if (!ctx || !animId || !sc) return false;
  const safeSc = sanitizeSceneContext(sc);
  const { p, t, seed, cAccent, cGlow, cMid, speakBoost } = safeSc;
  const rand = prng(seed + 773);
  const pulse = 1 + 0.08 * speakBoost + 0.04 * Math.sin(t * 2.5);

  ctx.save();
  try {
    switch (animId) {
    // ------------------------------------------------------------------------
    // ------------------------------------------------------------------------
    // 7. KOZMOLOJİ & ASTROFİZİK (18 MOTOR — SİNEMA KALİTESİ · 108/108 %100 TAMAMLANDI!)
    // ------------------------------------------------------------------------
    case "anim_big_bang_expansion": {
      const wave = smootherstep(0, 1, p);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, (110 + wave * 185) * pulse, cAccent, cGlow, 0.94);
      for (let i = 0; i < 56; i++) {
        const ang = (i / 56) * Math.PI * 2 + (rand() - 0.5) * 0.14;
        const speed = 95 + rand() * 270;
        const dist = (0.14 + wave * 0.92) * speed;
        const x = Math.cos(ang) * dist;
        const y = Math.sin(ang) * dist;
        const tailG = ctx.createLinearGradient(x * 0.55, y * 0.55, x, y);
        tailG.addColorStop(0, "transparent");
        tailG.addColorStop(1, withAlpha(i % 2 === 0 ? cGlow : cAccent, 0.84 * (1 - wave * 0.3)));
        ctx.strokeStyle = tailG;
        ctx.lineWidth = i % 3 === 0 ? 3.2 : 2;
        ctx.beginPath();
        ctx.moveTo(x * 0.55, y * 0.55);
        ctx.lineTo(x, y);
        ctx.stroke();
        ctx.fillStyle = "#ffffff";
        ctx.beginPath();
        ctx.arc(x, y, i % 4 === 0 ? 3.2 : 2.1, 0, Math.PI * 2);
        ctx.fill();
      }
      for (let r = 1; r <= 5; r++) {
        const rad = ((p * 270 + r * 62) % 320) + 28;
        ctx.strokeStyle = withAlpha(r % 2 === 0 ? cGlow : cAccent, 0.42 * (1 - rad / 350));
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.arc(0, 0, rad, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.restore();
      return true;
    }

    case "anim_black_hole_accretion": {
      // Yükseltme #168: 3-Geçişli Rölativistik Yığılma Diski (arka kemerler -> foton ufku çekirdeği -> önde parlayan ön-disk yayı)
      ctx.save();
      ctx.rotate(-0.22);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, 185 * pulse, cAccent, cGlow, 0.72);
      for (let r = 0; r < 8; r++) {
        const rx = 132 + r * 28;
        const ry = 38 + r * 11;
        ctx.strokeStyle = withAlpha(r % 2 === 0 ? cAccent : cGlow, 0.62 - r * 0.05);
        ctx.lineWidth = 5.6 - r * 0.45;
        ctx.beginPath();
        ctx.ellipse(0, 0, rx, ry, 0, Math.PI, Math.PI * 2);
        ctx.stroke();
      }
      ctx.restore();
      const bhCore = ctx.createRadialGradient(-10, -10, 12, 0, 0, 80);
      bhCore.addColorStop(0, "#010205");
      bhCore.addColorStop(0.84, "#020308");
      bhCore.addColorStop(1, "rgba(254, 243, 199, 0.25)");
      ctx.fillStyle = bhCore;
      ctx.beginPath();
      ctx.arc(0, 0, 74, 0, Math.PI * 2);
      ctx.fill();
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.strokeStyle = withAlpha("#ffffff", 0.92);
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.arc(0, 0, 75, 0, Math.PI * 2);
      ctx.stroke();
      for (let r = 0; r < 8; r++) {
        const rx = 132 + r * 28;
        const ry = 38 + r * 11;
        ctx.strokeStyle = withAlpha(r < 2 ? "#ffffff" : r % 2 === 0 ? cGlow : cAccent, 0.88 - r * 0.08);
        ctx.lineWidth = 6.2 - r * 0.5;
        ctx.beginPath();
        ctx.ellipse(0, 0, rx, ry, 0, 0, Math.PI);
        ctx.stroke();
      }
      ctx.restore();
      ctx.restore();
      return true;
    }

    case "anim_supernova_remnant": {
      const exp = 0.4 + 0.6 * smootherstep(0, 1, p);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, 145 * exp * pulse, cGlow, "#ffffff", 0.94);
      for (let f = 0; f < 36; f++) {
        const a = (f / 36) * Math.PI * 2 + Math.sin(f) * 0.2;
        const len = (135 + (f % 4) * 48) * exp;
        const ex = Math.cos(a) * len;
        const ey = Math.sin(a) * len;
        const fg = ctx.createLinearGradient(0, 0, ex, ey);
        fg.addColorStop(0, "#ffffff");
        fg.addColorStop(0.45, withAlpha(f % 2 === 0 ? cGlow : cAccent, 0.72));
        fg.addColorStop(1, "transparent");
        ctx.strokeStyle = fg;
        ctx.lineWidth = f % 3 === 0 ? 3.5 : 2.2;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * 16, Math.sin(a) * 16);
        ctx.quadraticCurveTo(Math.cos(a + 0.25) * len * 0.55, Math.sin(a + 0.25) * len * 0.55, ex, ey);
        ctx.stroke();
      }
      ctx.restore();
      return true;
    }

    case "anim_binary_star_dance": {
      const ang = t * 1.1;
      const rx = 148;
      const ry = 80;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.strokeStyle = withAlpha(cAccent, 0.34);
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.ellipse(0, 0, rx, ry, 0.2, 0, Math.PI * 2);
      ctx.stroke();
      const x1 = Math.cos(ang) * rx;
      const y1 = Math.sin(ang) * ry;
      const x2 = -x1;
      const y2 = -y1;
      const bridge = ctx.createLinearGradient(x1, y1, x2, y2);
      bridge.addColorStop(0, cAccent);
      bridge.addColorStop(0.5, "#ffffff");
      bridge.addColorStop(1, "#7dd3fc");
      ctx.strokeStyle = bridge;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
      drawGlowHalo(ctx, x1, y1, 86 * pulse, cAccent, "#ffffff", 0.95);
      drawGlowHalo(ctx, x2, y2, 74 * pulse, cGlow, "#7dd3fc", 0.92);
      ctx.restore();
      return true;
    }

    case "anim_planetary_conjunction": {
      const align = smootherstep(0, 0.86, p);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      if (align > 0.45) {
        const beamG = ctx.createLinearGradient(-260, 0, 260, 0);
        beamG.addColorStop(0, "transparent");
        beamG.addColorStop(0.5, withAlpha("#ffffff", (align - 0.45) * 1.65));
        beamG.addColorStop(1, "transparent");
        ctx.strokeStyle = beamG;
        ctx.lineWidth = 6;
        ctx.beginPath();
        ctx.moveTo(-260, 0);
        ctx.lineTo(260, 0);
        ctx.stroke();
      }
      ctx.restore();
      for (let k = -2; k <= 2; k++) {
        const px = k * 78;
        const py = (1 - align) * (k % 2 === 0 ? -78 : 88) + Math.sin(t + k) * 4;
        const pr = k === 0 ? 36 : 18 + Math.abs(k) * 4;
        drawGlowHalo(ctx, px, py, pr * 2.6 * pulse, cAccent, cGlow, 0.68);
        const sg = ctx.createRadialGradient(px - pr * 0.3, py - pr * 0.3, 2, px, py, pr);
        sg.addColorStop(0, "#ffffff");
        sg.addColorStop(0.5, k === 0 ? cGlow : cAccent);
        sg.addColorStop(1, "#090d18");
        ctx.fillStyle = sg;
        ctx.beginPath();
        ctx.arc(px, py, pr, 0, Math.PI * 2);
        ctx.fill();
      }
      return true;
    }

    case "anim_zodiac_wheel_spin": {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.rotate(t * 0.14);
      ctx.strokeStyle = withAlpha(cAccent, 0.76);
      ctx.lineWidth = 2.8;
      [108, 184, 246].forEach((r, idx) => {
        ctx.strokeStyle = withAlpha(idx === 1 ? cGlow : cAccent, 0.72 - idx * 0.12);
        ctx.beginPath();
        ctx.arc(0, 0, r, 0, Math.PI * 2);
        ctx.stroke();
      });
      for (let i = 0; i < 12; i++) {
        const a = (i / 12) * Math.PI * 2;
        ctx.strokeStyle = withAlpha(i % 3 === 0 ? "#ffffff" : cAccent, 0.55);
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * 108, Math.sin(a) * 108);
        ctx.lineTo(Math.cos(a) * 246, Math.sin(a) * 246);
        ctx.stroke();
        drawGlowHalo(ctx, Math.cos(a + 0.13) * 215, Math.sin(a + 0.13) * 215, 16, cAccent, "#ffffff", 0.82);
      }
      drawGlowHalo(ctx, 0, 0, 96 * pulse, cAccent, "#ffffff", 0.88);
      ctx.restore();
      return true;
    }

    case "anim_solar_eclipse_diamond": {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, 225 * pulse, cAccent, cGlow, 0.82);
      ctx.restore();
      const offset = (1 - smootherstep(0.1, 0.82, p)) * 20;
      ctx.fillStyle = "#03050c";
      ctx.beginPath();
      ctx.arc(offset, 0, 98, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = cGlow;
      ctx.lineWidth = 3.2;
      ctx.stroke();
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 94, -18, 78 * pulse, "#ffffff", cGlow, 0.98);
      ctx.restore();
      return true;
    }

    case "anim_lunar_phases_cycle": {
      // Yükseltme #169: Mat siyah disk kesiti yerine ctx.clip() içinde küresel ay gölgelendirme gradyanı & parlayan hilâl kenarı
      for (let i = -2; i <= 2; i++) {
        const cx = i * 104;
        const r = i === 0 ? 46 : 30;
        ctx.save();
        ctx.translate(cx, 0);
        drawGlowHalo(ctx, 0, 0, r * 1.95, cAccent, cGlow, i === 0 ? 0.68 : 0.4);
        ctx.save();
        ctx.beginPath();
        ctx.arc(0, 0, r, 0, Math.PI * 2);
        ctx.clip();
        const moonFace = ctx.createRadialGradient(-r * 0.25, -r * 0.25, 2, 0, 0, r);
        moonFace.addColorStop(0, "#ffffff");
        moonFace.addColorStop(0.55, cGlow);
        moonFace.addColorStop(1, cAccent);
        ctx.fillStyle = moonFace;
        ctx.fillRect(-r, -r, r * 2, r * 2);
        const shadowShift = Math.sin(p * Math.PI * 1.4 + i * 0.55) * r * 1.4;
        if (Math.abs(shadowShift) < r * 1.9) {
          const umbra = ctx.createRadialGradient(shadowShift, 0, r * 0.2, shadowShift, 0, r * 1.05);
          umbra.addColorStop(0, "rgba(4, 7, 16, 0.94)");
          umbra.addColorStop(0.82, "rgba(4, 7, 16, 0.86)");
          umbra.addColorStop(1, "rgba(4, 7, 16, 0.15)");
          ctx.fillStyle = umbra;
          ctx.fillRect(-r, -r, r * 2, r * 2);
        }
        ctx.restore();
        ctx.strokeStyle = withAlpha("#ffffff", 0.58);
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.arc(0, 0, r, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }
      return true;
    }

    case "anim_comet_tail_arc": {
      const e = smootherstep(0, 1, p);
      const x = -235 + e * 470;
      const y = -82 + Math.sin(e * Math.PI) * -92 + e * 120;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (const pass of [0, 1]) {
        const g = ctx.createLinearGradient(x, y, x - 275, y - 95);
        g.addColorStop(0, pass === 0 ? withAlpha(cGlow, 0.55) : "#ffffff");
        g.addColorStop(0.35, withAlpha(pass === 0 ? cAccent : cGlow, 0.65));
        g.addColorStop(1, "transparent");
        ctx.strokeStyle = g;
        ctx.lineWidth = pass === 0 ? 28 : 10;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.quadraticCurveTo(x - 135, y - 22, x - 275, y - 98);
        ctx.stroke();
      }
      drawGlowHalo(ctx, x, y, 68 * pulse, cGlow, "#ffffff", 0.98);
      ctx.restore();
      return true;
    }

    case "anim_magnetic_field_lines": {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, 86 * pulse, cAccent, "#ffffff", 0.94);
      for (const side of [-1, 1]) {
        for (let loop = 1; loop <= 6; loop++) {
          ctx.strokeStyle = withAlpha(loop % 2 === 0 ? cGlow : cAccent, 0.72 - loop * 0.08);
          ctx.lineWidth = 2.8 - loop * 0.2;
          ctx.beginPath();
          ctx.ellipse(side * loop * 30 * pulse, 0, loop * 30 * pulse, loop * 46 * pulse, 0, 0, Math.PI * 2);
          ctx.stroke();
        }
      }
      ctx.restore();
      return true;
    }

    case "anim_gravitational_lensing": {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let i = 1; i <= 8; i++) {
        const rad = 68 + i * 24;
        const gap = Math.sin(t + i) * 0.4;
        ctx.strokeStyle = withAlpha(i % 2 === 0 ? cGlow : cAccent, 0.78 - i * 0.07);
        ctx.lineWidth = 3.8 - i * 0.25;
        ctx.beginPath();
        ctx.arc(0, 0, rad, gap, Math.PI * 1.68 + gap);
        ctx.stroke();
      }
      drawGlowHalo(ctx, 0, 0, 82 * pulse, cGlow, "#ffffff", 0.92);
      ctx.restore();
      return true;
    }

    case "anim_nebula_pillars_rise": {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let col = -1; col <= 1; col++) {
        const bx = col * 118;
        const topY = -188 + Math.abs(col) * 46 - Math.sin(t * 0.7 + col) * 14;
        const g = ctx.createLinearGradient(bx, 192, bx, topY);
        g.addColorStop(0, "transparent");
        g.addColorStop(0.5, withAlpha(cAccent, 0.42));
        g.addColorStop(1, withAlpha(cGlow, 0.86));
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.moveTo(bx - 54, 195);
        ctx.quadraticCurveTo(bx - 24, 0, bx, topY);
        ctx.quadraticCurveTo(bx + 24, 0, bx + 54, 195);
        ctx.closePath();
        ctx.fill();
        drawGlowHalo(ctx, bx, topY + 12, 48 * pulse, cGlow, "#ffffff", 0.94);
      }
      ctx.restore();
      return true;
    }

    case "anim_saturn_rings_tilt": {
      ctx.save();
      ctx.rotate(-0.32 + Math.sin(t * 0.5) * 0.08);
      drawGlowHalo(ctx, 0, 0, 145 * pulse, cAccent, cGlow, 0.42);
      for (let r = 0; r < 6; r++) {
        ctx.strokeStyle = withAlpha(r % 2 === 0 ? cGlow : cAccent, 0.68 - r * 0.08);
        ctx.lineWidth = 5;
        ctx.beginPath();
        ctx.ellipse(0, 0, 142 + r * 18, 38 + r * 6, 0, Math.PI, Math.PI * 2);
        ctx.stroke();
      }
      const pg = ctx.createRadialGradient(-24, -24, 8, 0, 0, 92);
      pg.addColorStop(0, "#ffffff");
      pg.addColorStop(0.28, cGlow);
      pg.addColorStop(0.65, cAccent);
      pg.addColorStop(1, "#070a14");
      ctx.fillStyle = pg;
      ctx.beginPath();
      ctx.arc(0, 0, 88, 0, Math.PI * 2);
      ctx.fill();
      for (let r = 0; r < 6; r++) {
        ctx.strokeStyle = withAlpha(r % 2 === 0 ? cGlow : cAccent, 0.88 - r * 0.1);
        ctx.lineWidth = 5;
        ctx.beginPath();
        ctx.ellipse(0, 0, 142 + r * 18, 38 + r * 6, 0, 0, Math.PI);
        ctx.stroke();
      }
      ctx.restore();
      return true;
    }

    case "anim_star_birth_collapse": {
      const col = smootherstep(0, 0.72, p);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let i = 0; i < 44; i++) {
        const a = (i / 44) * Math.PI * 2 + p * 2.4;
        const d = (1 - col) * (195 + (i % 5) * 34) + 12;
        const x = Math.cos(a) * d;
        const y = Math.sin(a) * d;
        ctx.strokeStyle = withAlpha(i % 2 === 0 ? cGlow : cAccent, 0.55 * (1 - col * 0.4));
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(x * 1.18, y * 1.18);
        ctx.lineTo(x, y);
        ctx.stroke();
        ctx.fillStyle = "#ffffff";
        ctx.beginPath();
        ctx.arc(x, y, 2.8, 0, Math.PI * 2);
        ctx.fill();
      }
      drawGlowHalo(ctx, 0, 0, (42 + col * 155) * pulse, cGlow, "#ffffff", 0.4 + col * 0.6);
      ctx.restore();
      return true;
    }

    case "anim_cosmic_web_filaments": {
      const nodes: Array<[number, number]> = [];
      for (let i = 0; i < 16; i++) {
        const a = (i / 16) * Math.PI * 2 + 0.25;
        const r = i % 3 === 0 ? 78 : i % 2 === 0 ? 168 : 238;
        nodes.push([
          Math.cos(a + Math.sin(t * 0.4 + i) * 0.08) * r,
          Math.sin(a + Math.cos(t * 0.4 + i) * 0.08) * r * 0.85,
        ]);
      }
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const dx = nodes[i][0] - nodes[j][0];
          const dy = nodes[i][1] - nodes[j][1];
          const d2 = dx * dx + dy * dy;
          if (d2 < 178 * 178) {
            ctx.strokeStyle = withAlpha(cAccent, 0.48 * (1 - Math.sqrt(d2) / 185));
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.moveTo(nodes[i][0], nodes[i][1]);
            ctx.lineTo(nodes[j][0], nodes[j][1]);
            ctx.stroke();
          }
        }
      }
      nodes.forEach(([x, y], idx) => drawGlowHalo(ctx, x, y, idx % 2 === 0 ? 24 * pulse : 16, cAccent, "#ffffff", 0.92));
      ctx.restore();
      return true;
    }

    case "anim_meteors_radiant_shower": {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let i = 0; i < 26; i++) {
        const ang = (i / 26) * Math.PI * 2 + 0.3;
        const prog = (t * 0.65 + rand()) % 1;
        const r0 = 26 + prog * 185;
        const r1 = r0 + 72 + prog * 40;
        const mg = ctx.createLinearGradient(Math.cos(ang) * r0, Math.sin(ang) * r0, Math.cos(ang) * r1, Math.sin(ang) * r1);
        mg.addColorStop(0, "transparent");
        mg.addColorStop(1, withAlpha(i % 2 === 0 ? "#ffffff" : cGlow, Math.sin(prog * Math.PI)));
        ctx.strokeStyle = mg;
        ctx.lineWidth = i % 3 === 0 ? 3.4 : 2.2;
        ctx.beginPath();
        ctx.moveTo(Math.cos(ang) * r0, Math.sin(ang) * r0);
        ctx.lineTo(Math.cos(ang) * r1, Math.sin(ang) * r1);
        ctx.stroke();
      }
      drawGlowHalo(ctx, 0, 0, 72 * pulse, cGlow, "#ffffff", 0.82);
      ctx.restore();
      return true;
    }

    case "anim_aurora_magnetic_curtain": {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let r = 0; r < 6; r++) {
        const col = r % 3 === 0 ? cAccent : r % 3 === 1 ? "#34d399" : cGlow;
        ctx.strokeStyle = withAlpha(col, 0.28);
        ctx.lineWidth = 18 - r * 2;
        ctx.beginPath();
        for (let x = -255; x <= 255; x += 14) {
          const y = -58 + r * 30 + Math.sin(x * 0.019 + t * 1.4 + r) * 54;
          if (x === -255) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
        ctx.strokeStyle = withAlpha(col, 0.78);
        ctx.lineWidth = 3;
        ctx.stroke();
      }
      ctx.restore();
      return true;
    }

    case "anim_pulsar_lighthouse_beam": {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.rotate(t * 1.05);
      for (const dir of [-1, 1]) {
        const g = ctx.createLinearGradient(0, 0, dir * 295, 0);
        g.addColorStop(0, withAlpha("#ffffff", 0.96));
        g.addColorStop(0.45, withAlpha(cGlow, 0.52));
        g.addColorStop(1, "transparent");
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(dir * 295, -42);
        ctx.lineTo(dir * 295, 42);
        ctx.closePath();
        ctx.fill();
      }
      drawGlowHalo(ctx, 0, 0, 68 * pulse, cGlow, "#ffffff", 0.98);
      ctx.restore();
      return true;
    }

    // ------------------------------------------------------------------------
    // 8. KUTSAL GEOMETRİ & TEZHİP NAKIŞLARI (18 MOTOR — SİNEMA KALİTESİ)
    // ------------------------------------------------------------------------
    case "anim_girih_tenfold_star":
    case "anim_octagram_interlock_spin":
    case "anim_penrose_tiling_morph": {
      // Sinematik Altın Girih & Sekizgen Tezhip Yıldızı (dolgulu yaldızlı katmanlar + ters dönen iç yıldız + additive parıltı)
      const arms = animId === "anim_girih_tenfold_star" ? 10 : animId === "anim_penrose_tiling_morph" ? 5 : 8;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, 125 * pulse, cAccent, cGlow, 0.62);
      for (let layer = 3; layer >= 1; layer--) {
        ctx.save();
        ctx.rotate(t * (layer % 2 === 0 ? -0.14 : 0.14));
        const r = layer * 72 * (0.94 + 0.06 * pulse);
        ctx.fillStyle = withAlpha(layer === 2 ? cGlow : cAccent, 0.14 - layer * 0.025);
        ctx.strokeStyle = withAlpha(layer === 1 ? "#ffffff" : layer === 2 ? cGlow : cAccent, 0.88 - layer * 0.14);
        ctx.lineWidth = 3.6 - layer * 0.6;
        traceStarPolygon(ctx, 0, 0, r, r * 0.56, arms, (layer * Math.PI) / arms);
        ctx.fill();
        ctx.stroke();
        ctx.restore();
      }
      drawGlowHalo(ctx, 0, 0, 52 * pulse, "#ffffff", cGlow, 0.88);
      ctx.restore();
      return true;
    }

    case "anim_seljuk_eight_star_bloom":
    case "anim_shamsa_sunburst_rotate":
    case "anim_mandala_petal_breathing": {
      // Sinematik Selçuklu Şemsesi & Tezhip Gülü (dolgulu taç yapraklar + ikincil dönen halka + çekirdek nuru)
      const petals = animId === "anim_shamsa_sunburst_rotate" ? 16 : 8;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.rotate(t * (animId === "anim_mandala_petal_breathing" ? 0.08 : 0.16));
      const scaleB = 0.86 + 0.16 * Math.sin(p * Math.PI * 2);
      for (let i = 0; i < petals; i++) {
        ctx.save();
        ctx.rotate((i / petals) * Math.PI * 2);
        const petG = ctx.createLinearGradient(0, 0, 0, -210 * scaleB);
        petG.addColorStop(0, withAlpha("#ffffff", 0.32));
        petG.addColorStop(0.55, withAlpha(i % 2 === 0 ? cAccent : cGlow, 0.22));
        petG.addColorStop(1, "transparent");
        ctx.fillStyle = petG;
        ctx.strokeStyle = withAlpha(i % 2 === 0 ? cGlow : cAccent, 0.84);
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.quadraticCurveTo(46 * scaleB, -98 * scaleB, 0, -210 * scaleB);
        ctx.quadraticCurveTo(-46 * scaleB, -98 * scaleB, 0, 0);
        ctx.fill();
        ctx.stroke();
        ctx.restore();
      }
      drawGlowHalo(ctx, 0, 0, 82 * pulse, cAccent, "#ffffff", 0.9);
      ctx.restore();
      return true;
    }

    case "anim_kufic_maze_construct":
    case "anim_zellij_mosaic_assemble": {
      // Yükseltme #150: Katmanlı Endülüs Zellige & Kûfî Çini Yıldızları (kare strokeRect yerine pahlı çini sırlı karolar ve iç oktagram elmasları)
      const cell = 66;
      const prog = smootherstep(0, 0.88, p);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let gx = -2; gx <= 2; gx++) {
        for (let gy = -2; gy <= 2; gy++) {
          const dist = Math.hypot(gx, gy) / 3;
          const lit = clamp((prog * 1.25 - dist * 0.7) * 2.5, 0, 1);
          if (lit <= 0.02) continue;
          const x = gx * cell;
          const y = gy * cell;
          const isEven = (gx + gy) % 2 === 0;
          const half = 24 * lit;
          const tileG = ctx.createLinearGradient(x - half, y - half, x + half, y + half);
          tileG.addColorStop(0, withAlpha(isEven ? "#ffffff" : cGlow, 0.24 * lit));
          tileG.addColorStop(1, withAlpha(cAccent, 0.08 * lit));
          ctx.fillStyle = tileG;
          ctx.strokeStyle = withAlpha(isEven ? cGlow : cAccent, 0.82 * lit);
          ctx.lineWidth = 2.2;
          ctx.beginPath();
          ctx.roundRect(x - half, y - half, half * 2, half * 2, 8 * lit);
          ctx.fill();
          ctx.stroke();
          // İç döndürülmüş Endülüs çini elması
          ctx.save();
          ctx.translate(x, y);
          ctx.rotate(Math.PI / 4);
          ctx.strokeStyle = withAlpha(isEven ? "#ffffff" : cGlow, 0.56 * lit);
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.roundRect(-half * 0.56, -half * 0.56, half * 1.12, half * 1.12, 3 * lit);
          ctx.stroke();
          ctx.restore();
          if (isEven) {
            drawGlowHalo(ctx, x, y, 18 * lit, cAccent, "#ffffff", 0.68 * lit);
          }
        }
      }
      ctx.restore();
      return true;
    }

    case "anim_flower_of_life_unfold": {
      // Sinematik Yaşam Çiçeği & Kutsal Geometri Açılımı (additive kesişen halkalar + merkez parıltısı)
      const r = 74 * (0.92 + 0.08 * pulse);
      const prog = smootherstep(0, 0.78, p);
      const count = Math.max(1, Math.min(7, Math.ceil(prog * 7)));
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, 118 * pulse, cAccent, cGlow, 0.52);
      ctx.strokeStyle = withAlpha("#ffffff", 0.85);
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.arc(0, 0, r, 0, Math.PI * 2);
      ctx.stroke();
      for (let i = 0; i < count - 1; i++) {
        const a = (i / 6) * Math.PI * 2 + t * 0.08;
        ctx.strokeStyle = withAlpha(i % 2 === 0 ? cGlow : cAccent, 0.78);
        ctx.beginPath();
        ctx.arc(Math.cos(a) * r, Math.sin(a) * r, r, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.strokeStyle = withAlpha(cAccent, 0.55);
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(0, 0, r * 2.02, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
      return true;
    }

    case "anim_fibonacci_nautilus_spiral": {
      // Sinematik Altın Oran & Fıtrat Sarmalı (160 parlayan altın düğüm + spiral bağlantı parıltısı)
      const goldenAngle = 2.39996323;
      const total = 160;
      const show = Math.floor(total * (0.24 + 0.76 * smootherstep(0, 0.88, p)));
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, 96 * pulse, cAccent, cGlow, 0.52);
      for (let i = 0; i < show; i++) {
        const a = i * goldenAngle + t * 0.2;
        const d = 15.8 * Math.sqrt(i);
        const rad = 2.2 + (i / total) * 4.8;
        ctx.fillStyle = withAlpha(i % 5 === 0 ? "#ffffff" : i % 2 === 0 ? cGlow : cAccent, 0.88);
        ctx.beginPath();
        ctx.arc(Math.cos(a) * d, Math.sin(a) * d, rad, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
      return true;
    }

    case "anim_metatron_cube_rotate":
    case "anim_icosahedron_wireframe_spin":
    case "anim_tesseract_4d_projection": {
      // Sinematik Çok Boyutlu Kristal Polihedron Projeksiyonu (çift katmanlı additive kenarlar + parlayan köşeler)
      const isTesseract = animId === "anim_tesseract_4d_projection";
      const pts: Array<[number, number]> = [];
      const sides = isTesseract ? 8 : 6;
      for (let i = 0; i < sides; i++) {
        const a = (i / sides) * Math.PI * 2 + t * 0.32;
        pts.push([Math.cos(a) * 188, Math.sin(a) * 188]);
        pts.push([Math.cos(a + 0.35) * 94, Math.sin(a + 0.35) * 94]);
      }
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, 115 * pulse, cAccent, cGlow, 0.45);
      for (let i = 0; i < pts.length; i++) {
        const next = (i + 2) % pts.length;
        const opp = (i + 1) % pts.length;
        ctx.strokeStyle = withAlpha(i % 2 === 0 ? cGlow : cAccent, 0.62);
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.moveTo(pts[i][0], pts[i][1]);
        ctx.lineTo(pts[next][0], pts[next][1]);
        ctx.moveTo(pts[i][0], pts[i][1]);
        ctx.lineTo(pts[opp][0], pts[opp][1]);
        ctx.stroke();
      }
      pts.forEach(([x, y], idx) => {
        drawGlowHalo(ctx, x, y, idx % 2 === 0 ? 18 : 13, cAccent, "#ffffff", 0.85);
      });
      ctx.restore();
      return true;
    }

    case "anim_arabesque_vine_trace":
    case "anim_spirograph_rose_curve":
    case "anim_lissajous_harmony_knot": {
      // Sinematik Arabesk & Gül Eğrisi Hat Çizimi (çift geçişli additive altın eğri + parlayan kalem ucu)
      const k = animId === "anim_spirograph_rose_curve" ? 4 : animId === "anim_lissajous_harmony_knot" ? 3 : 2;
      const steps = 180;
      const maxStep = Math.floor(steps * (0.2 + 0.8 * smootherstep(0, 0.92, p)));
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      let lastX = 0;
      let lastY = 0;
      for (const pass of [0, 1]) {
        ctx.strokeStyle = pass === 0 ? withAlpha(cAccent, 0.38) : cGlow;
        ctx.lineWidth = pass === 0 ? 9 : 3;
        ctx.beginPath();
        for (let i = 0; i <= maxStep; i++) {
          const th = (i / steps) * Math.PI * 2;
          const r =
            animId === "anim_spirograph_rose_curve"
              ? 204 * Math.cos(k * th + t * 0.38)
              : 185 + 22 * Math.sin(k * th * 2 + t * 0.4);
          const x =
            animId === "anim_lissajous_harmony_knot"
              ? Math.sin(3 * th + t * 0.75) * 198
              : Math.cos(th) * r;
          const y =
            animId === "anim_lissajous_harmony_knot"
              ? Math.sin(2 * th) * 174
              : Math.sin(th) * r;
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
          lastX = x;
          lastY = y;
        }
        ctx.stroke();
      }
      drawGlowHalo(ctx, lastX, lastY, 28 * pulse, cAccent, "#ffffff", 0.94);
      drawGlowHalo(ctx, 0, 0, 68 * pulse, cAccent, cGlow, 0.55);
      ctx.restore();
      return true;
    }

    case "anim_muqarnas_tiers_project": {
      // Sinematik 6 Katlı Mukarnas Kubbe Projeksiyonu (derinlik dolgulu sekizgen katlar + kubbe nuru)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let tier = 6; tier >= 1; tier--) {
        const rad = tier * 36 * (0.95 + 0.05 * Math.sin(t * 1.1 + tier));
        ctx.fillStyle = withAlpha(tier % 2 === 0 ? cGlow : cAccent, 0.12);
        ctx.strokeStyle = withAlpha(tier === 1 ? "#ffffff" : tier % 2 === 0 ? cGlow : cAccent, 0.84 - tier * 0.06);
        ctx.lineWidth = 2.8;
        traceStarPolygon(ctx, 0, 0, rad, rad * 0.78, 8, (tier * Math.PI) / 16 + t * 0.07);
        ctx.fill();
        ctx.stroke();
      }
      drawGlowHalo(ctx, 0, 0, 74 * pulse, cAccent, "#ffffff", 0.92);
      ctx.restore();
      return true;
    }

    case "anim_sacred_vesica_piscis": {
      // Sinematik İki Alem Kesişimi (additive birleşen çift nur küresi + merkez parlak mercek)
      const sep = 88 - Math.sin(p * Math.PI) * 26;
      const rad = 152;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (const side of [-1, 1]) {
        const col = side === -1 ? cGlow : cAccent;
        ctx.fillStyle = withAlpha(col, 0.12);
        ctx.strokeStyle = withAlpha(col, 0.85);
        ctx.lineWidth = 3.2;
        ctx.beginPath();
        ctx.arc(side * sep, 0, rad, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      }
      drawGlowHalo(ctx, 0, 0, 96 * pulse, cGlow, "#ffffff", 0.9);
      ctx.restore();
      return true;
    }

    // ------------------------------------------------------------------------
    // 9. IŞIK, OPTİK & REZONANS FİZİĞİ (16 MOTOR — SİNEMA KALİTESİ)
    // ------------------------------------------------------------------------
    case "anim_caustic_light_web":
    case "anim_chladni_cymatics_plate": {
      // Sinematik Chladni Rezonans & Kostik Işık Ağı (additive parlak düğümler + merkez hâlesi)
      const m = 3 + Math.floor(p * 2);
      const n = 4 + Math.floor(speakBoost * 2);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, 130 * pulse, cAccent, cGlow, 0.35);
      for (let x = -192; x <= 192; x += 22) {
        for (let y = -168; y <= 168; y += 22) {
          const val = Math.cos(m * x * 0.018) * Math.cos(n * y * 0.018) - Math.cos(n * x * 0.018) * Math.cos(m * y * 0.018);
          if (Math.abs(val) < 0.38) {
            const strength = 1 - Math.abs(val) / 0.38;
            const px = x + Math.sin(t * 1.4 + y * 0.05) * 4;
            const py = y + Math.cos(t * 1.4 + x * 0.05) * 4;
            ctx.fillStyle = withAlpha(strength > 0.65 ? "#ffffff" : cGlow, 0.82 * strength);
            ctx.beginPath();
            ctx.arc(px, py, 2.2 + strength * 2.4, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }
      ctx.restore();
      return true;
    }

    case "anim_double_slit_interference":
    case "anim_doppler_shift_rings": {
      // Sinematik Girişim & Doppler Dalga Halkaları (additive kaynak parıltıları + 9 yumuşak halka)
      const isDoppler = animId === "anim_doppler_shift_rings";
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      if (!isDoppler) {
        drawGlowHalo(ctx, -82, 0, 38 * pulse, cAccent, "#ffffff", 0.8);
        drawGlowHalo(ctx, 82, 0, 38 * pulse, cGlow, "#ffffff", 0.8);
      } else {
        drawGlowHalo(ctx, Math.sin(p * Math.PI) * 48, 0, 46 * pulse, cAccent, "#ffffff", 0.85);
      }
      for (let r = 1; r <= 9; r++) {
        const rad = ((r * 38 + t * 54) % 342) + 16;
        const fade = Math.max(0, 1 - rad / 358);
        ctx.strokeStyle = withAlpha(r % 2 === 0 ? cGlow : cAccent, 0.72 * fade);
        ctx.lineWidth = 2.8 * fade + 0.8;
        if (isDoppler) {
          ctx.beginPath();
          ctx.arc(-rad * 0.28 + Math.sin(p * Math.PI) * 50, 0, rad, 0, Math.PI * 2);
          ctx.stroke();
        } else {
          ctx.beginPath();
          ctx.arc(-82, 0, rad, 0, Math.PI * 2);
          ctx.stroke();
          ctx.beginPath();
          ctx.arc(82, 0, rad, 0, Math.PI * 2);
          ctx.stroke();
        }
      }
      ctx.restore();
      return true;
    }

    case "anim_laser_crystal_bounce": {
      // Sinematik Altıgen Kristal Prizma & Işık Kırılması (dolgulu cam prizma + çift geçişli additive ışın)
      ctx.save();
      ctx.fillStyle = "rgba(14, 116, 144, 0.16)";
      ctx.strokeStyle = withAlpha("#7dd3fc", 0.72);
      ctx.lineWidth = 3;
      traceStarPolygon(ctx, 0, 0, 178, 178, 6, 0);
      ctx.fill();
      ctx.stroke();
      const bouncePts: Array<[number, number]> = [
        [-225, -110],
        [0, -158],
        [142, 46],
        [-112, 132],
        [225, 82],
      ];
      ctx.globalCompositeOperation = "lighter";
      for (const pass of [0, 1]) {
        ctx.strokeStyle = pass === 0 ? withAlpha(cAccent, 0.45) : "#ffffff";
        ctx.lineWidth = pass === 0 ? 11 : 3.2;
        ctx.beginPath();
        bouncePts.forEach(([x, y], idx) => (idx === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
        ctx.stroke();
      }
      bouncePts.slice(1, 4).forEach(([x, y]) => drawGlowHalo(ctx, x, y, 42 * pulse, cAccent, "#ffffff", 0.94));
      ctx.restore();
      return true;
    }

    case "anim_diffraction_rings":
    case "anim_halo_coronas_stack": {
      // Sinematik Tayf Koronası & Kırınım Hâleleri (additive çok renkli ışık halkaları + parlak çekirdek)
      const hues = ["#f59e0b", "#38bdf8", "#a855f7", "#34d399", "#fbbf24"];
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      hues.forEach((col, i) => {
        const r = 64 + i * 36 * pulse;
        ctx.strokeStyle = withAlpha(col, 0.24);
        ctx.lineWidth = 14;
        ctx.beginPath();
        ctx.arc(0, 0, r, 0, Math.PI * 2);
        ctx.stroke();
        ctx.strokeStyle = withAlpha(col, 0.72);
        ctx.lineWidth = 3;
        ctx.stroke();
      });
      drawGlowHalo(ctx, 0, 0, 96 * pulse, cGlow, "#ffffff", 0.94);
      ctx.restore();
      return true;
    }

    case "anim_kaleidoscope_facets": {
      // Sinematik 8 Katlı İslâmî Kaleydoskop Kristalleri (dolgulu renkli fasetler + additive merkez)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.rotate(t * 0.22);
      for (let s = 0; s < 8; s++) {
        ctx.save();
        ctx.rotate((s * Math.PI) / 4);
        ctx.fillStyle = withAlpha(s % 2 === 0 ? cAccent : cGlow, 0.22);
        ctx.strokeStyle = withAlpha(s % 2 === 0 ? cGlow : "#ffffff", 0.78);
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.moveTo(22, 0);
        ctx.lineTo(148, -46);
        ctx.lineTo(198 * pulse, 0);
        ctx.lineTo(148, 46);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        ctx.restore();
      }
      drawGlowHalo(ctx, 0, 0, 68 * pulse, cAccent, "#ffffff", 0.85);
      ctx.restore();
      return true;
    }

    case "anim_standing_wave_harmonics":
    case "anim_harmonic_chord_strings": {
      // Sinematik Duran Dalga & Harmonik Teller (çift parıltılı teller + parlayan düğüm noktaları)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let w = 1; w <= 4; w++) {
        const yy = (w - 2.5) * 68;
        for (const pass of [0, 1]) {
          ctx.strokeStyle = pass === 0 ? withAlpha(cAccent, 0.35) : withAlpha(w % 2 === 0 ? "#ffffff" : cGlow, 0.88);
          ctx.lineWidth = pass === 0 ? 8 : 2.6;
          ctx.beginPath();
          for (let x = -236; x <= 236; x += 10) {
            const env = Math.cos((x / 236) * (Math.PI / 2));
            const y = yy + Math.sin((x + 236) * 0.028 * w) * Math.sin(t * (2.8 + w)) * 30 * env * pulse;
            if (x === -236) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          }
          ctx.stroke();
        }
        drawGlowHalo(ctx, -236, yy, 14, cAccent, "#ffffff", 0.7);
        drawGlowHalo(ctx, 236, yy, 14, cAccent, "#ffffff", 0.7);
      }
      ctx.restore();
      return true;
    }

    case "anim_hologram_scan_sphere": {
      // Yükseltme #170: Küresel Gök Atlası & Kırpılmış Hacimsel Tarama Ekseni (enlem + dönen boylam meridyenleri + küre içi clip)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, 152 * pulse, cAccent, cGlow, 0.36);
      ctx.strokeStyle = withAlpha(cAccent, 0.72);
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      ctx.arc(0, 0, 178, 0, Math.PI * 2);
      ctx.stroke();

      // Küre içi kırpma: enlem, dönen boylam meridyenleri ve tarama bandı dışarı taşmaz
      ctx.save();
      ctx.beginPath();
      ctx.arc(0, 0, 178, 0, Math.PI * 2);
      ctx.clip();

      for (let i = -3; i <= 3; i++) {
        const yy = i * 44;
        const rx = Math.sqrt(Math.max(1, 178 * 178 - yy * yy));
        ctx.strokeStyle = withAlpha(i === 0 ? cGlow : cAccent, i === 0 ? 0.62 : 0.42);
        ctx.lineWidth = i === 0 ? 2.1 : 1.4;
        ctx.beginPath();
        ctx.ellipse(0, yy, rx, rx * 0.24, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      for (let m = 0; m < 3; m++) {
        const rxM = Math.max(8, Math.abs(Math.sin(t * 0.48 + m * (Math.PI / 3))) * 178);
        ctx.strokeStyle = withAlpha(m === 0 ? cGlow : cAccent, 0.38);
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.ellipse(0, 0, rxM, 178, 0, 0, Math.PI * 2);
        ctx.stroke();
      }

      const scanY = Math.sin(t * 1.35) * 158;
      const scanG = ctx.createLinearGradient(0, scanY - 30, 0, scanY + 30);
      scanG.addColorStop(0, "transparent");
      scanG.addColorStop(0.5, withAlpha("#ffffff", 0.78));
      scanG.addColorStop(1, "transparent");
      ctx.fillStyle = scanG;
      ctx.fillRect(-178, scanY - 30, 356, 60);
      ctx.restore();
      ctx.restore();
      return true;
    }

    case "anim_bioluminescent_spores": {
      // Yükseltme #171: Sinematik Biyolüminesan Nur Ağı (bağlantılı ince ışık iplikleri + 28 parlayan çekirdek)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, 140 * pulse, cAccent, cGlow, 0.24);
      const pts: { x: number; y: number }[] = [];
      for (let i = 0; i < 28; i++) {
        const a = (i / 28) * Math.PI * 2 + t * 0.32;
        const rad = 48 + ((i * 31 + t * 26) % 192);
        const x = Math.cos(a) * rad;
        const y = Math.sin(a) * rad * 0.78 + Math.sin(t * 2 + i) * 18;
        pts.push({ x, y });
      }
      for (let i = 0; i < pts.length; i++) {
        for (let j = i + 1; j < pts.length; j++) {
          const dx = pts[j].x - pts[i].x;
          const dy = pts[j].y - pts[i].y;
          const dist = Math.hypot(dx, dy);
          if (dist < 116) {
            const linkAlpha = (1 - dist / 116) * 0.42;
            ctx.strokeStyle = withAlpha(cAccent, linkAlpha);
            ctx.lineWidth = 1.15;
            ctx.beginPath();
            ctx.moveTo(pts[i].x, pts[i].y);
            ctx.lineTo(pts[j].x, pts[j].y);
            ctx.stroke();
          }
        }
      }
      for (let i = 0; i < pts.length; i++) {
        drawGlowHalo(ctx, pts[i].x, pts[i].y, 18 + (i % 3) * 9, "#2dd4bf", i % 3 === 0 ? "#ffffff" : cGlow, 0.8);
      }
      ctx.restore();
      return true;
    }

    case "anim_fresnel_lens_focus": {
      // Sinematik Fresnel Odak Merceği & Konsantrik Yakınsama Nuru (8 katman + 4 eksen ışık çizgisi)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let r = 1; r <= 7; r++) {
        ctx.strokeStyle = withAlpha(r % 2 === 0 ? cGlow : cAccent, 0.28 + r * 0.08);
        ctx.lineWidth = 4 - r * 0.25;
        ctx.beginPath();
        ctx.arc(0, 0, r * 30 * (0.94 + 0.06 * pulse), 0, Math.PI * 2);
        ctx.stroke();
      }
      for (let k = 0; k < 4; k++) {
        const a = (k * Math.PI) / 4 + t * 0.12;
        ctx.strokeStyle = withAlpha("#ffffff", 0.35);
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * -215, Math.sin(a) * -215);
        ctx.lineTo(Math.cos(a) * 215, Math.sin(a) * 215);
        ctx.stroke();
      }
      drawGlowHalo(ctx, 0, 0, 108 * pulse, cAccent, "#ffffff", 0.96);
      ctx.restore();
      return true;
    }

    case "anim_aurora_ribbon_weave": {
      // Yükseltme #171: Sinematik Kutup Şafağı İpek Perdeleri (5 hacimsel süzülen şeffaf perde + taç parıltısı)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const cols = [cAccent, "#34d399", cGlow, "#38bdf8", "#a855f7"];
      for (let k = 0; k < 5; k++) {
        const dropH = 74 + k * 14;
        const veilG = ctx.createLinearGradient(0, -110, 0, 145);
        veilG.addColorStop(0, withAlpha(cols[k], 0.32));
        veilG.addColorStop(0.55, withAlpha(cols[k], 0.14));
        veilG.addColorStop(1, "transparent");
        ctx.beginPath();
        for (let x = -245; x <= 245; x += 12) {
          const y = Math.sin(x * 0.018 + t * 1.9 + k * 1.3) * 84 * Math.cos(x * 0.005);
          if (x === -245) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.lineTo(245, 130 + dropH * 0.25);
        ctx.lineTo(-245, 130 + dropH * 0.25);
        ctx.closePath();
        ctx.fillStyle = veilG;
        ctx.fill();

        ctx.beginPath();
        for (let x = -245; x <= 245; x += 12) {
          const y = Math.sin(x * 0.018 + t * 1.9 + k * 1.3) * 84 * Math.cos(x * 0.005);
          if (x === -245) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.strokeStyle = withAlpha(cols[k], 0.28);
        ctx.lineWidth = 14;
        ctx.stroke();
        ctx.strokeStyle = withAlpha("#ffffff", 0.56);
        ctx.lineWidth = 2.6;
        ctx.stroke();
      }
      ctx.restore();
      return true;
    }

    case "anim_ember_tornado_rise": {
      // Sinematik Yükselen Altın Köz Sarmalı (additive parlak spiraller + 54 yükselen köz)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 40, 130 * pulse, "#fb923c", cGlow, 0.45);
      for (let i = 0; i < 54; i++) {
        const prog = (i / 54 + t * 0.24) % 1;
        const y = 195 - prog * 390;
        const rad = 22 + prog * 128;
        const x = Math.sin(prog * 15 + t * 3.8 + (i % 3) * 2.1) * rad;
        drawGlowHalo(ctx, x, y, 8 + (1 - prog) * 14, "#fb923c", i % 3 === 0 ? "#ffffff" : cGlow, 0.85 * (1 - prog * 0.45));
      }
      ctx.restore();
      return true;
    }

    case "anim_plasma_arc_discharge": {
      // Yükseltme #172: Çift Kutup Enerji & Işık Köprüsü (çok oktavlı armonik kırılma + kutup halkaları + merkez kıvılcımları)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, -168, 0, 68 * pulse, cAccent, "#38bdf8", 0.94);
      drawGlowHalo(ctx, 168, 0, 68 * pulse, cAccent, cGlow, 0.94);
      for (const px of [-168, 168]) {
        ctx.strokeStyle = withAlpha(px < 0 ? "#38bdf8" : cGlow, 0.65);
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.arc(px, 0, 26 + Math.sin(t * 5) * 4, 0, Math.PI * 2);
        ctx.stroke();
      }
      for (let b = -1; b <= 1; b++) {
        for (const pass of [0, 1]) {
          ctx.strokeStyle = pass === 0 ? withAlpha("#38bdf8", 0.48) : "#ffffff";
          ctx.lineWidth = pass === 0 ? 10 : 2.6;
          ctx.beginPath();
          ctx.moveTo(-162, 0);
          for (let s = 1; s < 16; s++) {
            const frac = s / 16;
            const env = Math.sin(frac * Math.PI);
            const x = -162 + frac * 324;
            const jag = Math.sin(t * 14 + s * 2.3 + b * 1.4) * 26 + Math.cos(t * 27 + s * 5.9 + b) * 14;
            const y = (b * 28 + jag) * env;
            ctx.lineTo(x, y);
          }
          ctx.lineTo(162, 0);
          ctx.stroke();
        }
      }
      for (let sp = 0; sp < 8; sp++) {
        const sx = Math.sin(t * 4.2 + sp * 1.9) * 112;
        const sy = Math.cos(t * 5.1 + sp * 2.7) * 46;
        drawGlowHalo(ctx, sx, sy, 9, "#38bdf8", "#ffffff", 0.72);
      }
      ctx.restore();
      return true;
    }

    case "anim_polarized_light_cross": {
      // Yükseltme #172: Polarize Işık Prizması & Kırpılmış Optik Kafes (dairesel prizma maskesi + yumuşak uçlu ışık şeritleri)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.strokeStyle = withAlpha(cAccent, 0.56);
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.arc(0, 0, 182, 0, Math.PI * 2);
      ctx.stroke();

      ctx.save();
      ctx.beginPath();
      ctx.arc(0, 0, 182, 0, Math.PI * 2);
      ctx.clip();
      ctx.rotate(t * 0.35);
      for (const pass of [0, 1]) {
        const lineG = ctx.createLinearGradient(-182, 0, 182, 0);
        lineG.addColorStop(0, "transparent");
        lineG.addColorStop(0.5, withAlpha(pass === 0 ? cGlow : cAccent, pass === 0 ? 0.82 : 0.64));
        lineG.addColorStop(1, "transparent");
        ctx.strokeStyle = lineG;
        ctx.lineWidth = pass === 0 ? 3.8 : 2.8;
        for (let i = -4; i <= 4; i++) {
          ctx.beginPath();
          ctx.moveTo(-182, i * 26);
          ctx.lineTo(182, i * 26);
          ctx.stroke();
        }
        ctx.rotate(Math.PI / 2);
      }
      ctx.restore();

      drawGlowHalo(ctx, 0, 0, 102 * pulse, cAccent, "#ffffff", 0.9);
      ctx.restore();
      return true;
    }

    // ------------------------------------------------------------------------
    // 1B. EK ZAMAN, SAAT & MEKANİK (12 MOTOR — SİNEMA KALİTESİ)
    // ------------------------------------------------------------------------
    case "anim_escapement_gear_train": {
      // Yükseltme #173: Eşapman Tik-Tak Kadanslı Zaman Çarkları, Pirinç Çemberler & Eksen Yakutları
      const tickSub = (t * 1.8) % 1;
      const tickSmooth = Math.floor(t * 1.8) + Math.pow(tickSub, 2.6);
      const gearT = tickSmooth * 0.45;
      drawGlowHalo(ctx, -10, 10, 148 * pulse, cAccent, cGlow, 0.36);
      drawGear(ctx, -82, -46, 92, 18, gearT * 0.9, cAccent);
      drawGear(ctx, 68, 32, 74, 14, -gearT * 1.18 + 0.22, cGlow);
      drawGear(ctx, -42, 124, 52, 12, gearT * 1.65, cAccent);
      drawGear(ctx, 98, -96, 42, 10, -gearT * 1.98, "#ffffff");
      ctx.strokeStyle = withAlpha(cGlow, 0.34);
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(0, 0, 186, 0, Math.PI * 2);
      ctx.stroke();
      for (const [gx, gy, gr] of [[-82, -46, 54], [68, 32, 42], [-42, 124, 28], [98, -96, 22]] as const) {
        ctx.strokeStyle = withAlpha(cGlow, 0.45);
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.arc(gx, gy, gr, 0, Math.PI * 2);
        ctx.stroke();
        drawGlowHalo(ctx, gx, gy, 24 * pulse, cGlow, "#ffffff", 0.78);
      }
      return true;
    }

    case "anim_pendulum_metronome":
    case "anim_foucalt_pendulum_arc": {
      // Yükseltme #173: Kuyruklu Işık İzli Sarkaç & Pirinç Ağırlık (akışkan hareket bulanıklığı izi + kavis kadranı)
      const swingAt = (tt: number) => Math.sin(tt * 1.85) * 0.58;
      const swing = swingAt(t);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.strokeStyle = withAlpha(cAccent, 0.34);
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.arc(0, -172, 296, Math.PI / 2 - 0.68, Math.PI / 2 + 0.68);
      ctx.stroke();
      for (let tick = -6; tick <= 6; tick++) {
        const a = Math.PI / 2 + tick * 0.1;
        ctx.strokeStyle = withAlpha(tick === 0 ? "#ffffff" : cGlow, tick === 0 ? 0.85 : 0.42);
        ctx.lineWidth = tick === 0 ? 3 : 1.5;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * 282, -172 + Math.sin(a) * 282);
        ctx.lineTo(Math.cos(a) * 304, -172 + Math.sin(a) * 304);
        ctx.stroke();
      }
      for (let tail = 5; tail >= 1; tail--) {
        const tsSwing = swingAt(t - tail * 0.045);
        const tx = Math.sin(tsSwing) * 286;
        const ty = -172 + Math.cos(tsSwing) * 286;
        drawGlowHalo(ctx, tx, ty, (38 - tail * 5) * pulse, cAccent, cGlow, 0.32 - tail * 0.045);
      }
      const bx = Math.sin(swing) * 286;
      const by = -172 + Math.cos(swing) * 286;
      ctx.strokeStyle = cGlow;
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(0, -172);
      ctx.lineTo(bx, by);
      ctx.stroke();
      drawGlowHalo(ctx, 0, -172, 22, cAccent, "#ffffff", 0.78);
      drawGlowHalo(ctx, bx, by, 66 * pulse, cAccent, cGlow, 0.96);
      ctx.strokeStyle = withAlpha("#ffffff", 0.72);
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.arc(bx, by, 22, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
      return true;
    }

    case "anim_water_clock_clepsydra": {
      // Yükseltme #149: Kavisli El-Cezerî Billur Su Saati Hazneleri, ctx.clip() Dalgalı Su Yüzeyi & Pirinç Çemberler
      const topFill = Math.max(12, (1 - p * 0.82) * 108);
      const botFill = Math.min(134, 16 + p * 118);
      const drawVessel = (vy: number, vh: number, vw: number, fillH: number, isTop: boolean) => {
        ctx.save();
        ctx.beginPath();
        ctx.roundRect(-vw * 0.5, vy, vw, vh, isTop ? [22, 22, 46, 46] : [36, 36, 26, 26]);
        ctx.save();
        ctx.clip();
        const surfY = vy + vh - fillH;
        const wGrad = ctx.createLinearGradient(0, surfY - 8, 0, vy + vh);
        wGrad.addColorStop(0, withAlpha("#38bdf8", 0.82));
        wGrad.addColorStop(0.55, withAlpha(cAccent, 0.34));
        wGrad.addColorStop(1, "rgba(8, 47, 73, 0.92)");
        ctx.fillStyle = wGrad;
        ctx.beginPath();
        ctx.moveTo(-vw, vy + vh + 8);
        for (let x = -vw; x <= vw; x += 14) {
          ctx.lineTo(x, surfY + Math.sin(x * 0.06 + t * 3.2 + (isTop ? 0 : 1.4)) * 3.2);
        }
        ctx.lineTo(vw, vy + vh + 8);
        ctx.closePath();
        ctx.fill();
        ctx.restore();
        ctx.strokeStyle = withAlpha(cGlow, 0.82);
        ctx.lineWidth = 3;
        ctx.stroke();
        ctx.restore();
      };
      drawVessel(-186, 122, 152, topFill, true);
      drawVessel(46, 146, 184, botFill, false);
      const dropY = -64 + ((t * 145) % 112);
      drawGlowHalo(ctx, 0, dropY, 18, "#38bdf8", "#ffffff", 0.92);
      drawGlowHalo(ctx, 0, 188 - botFill, 44 * pulse, "#38bdf8", cGlow, 0.48);
      return true;
    }

    case "anim_pocket_watch_tourbillon":
    case "anim_seasonal_wheel_turn":
    case "anim_orrery_clockwork_planets": {
      // Yükseltme #174: Göksel Usturlab & Mevsim Çarkı (24 kadran kertik, ikiz akrep/yelkovan ibresi ve yörünge yay izi)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.strokeStyle = withAlpha(cAccent, 0.78);
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.arc(0, 0, 198, 0, Math.PI * 2);
      ctx.stroke();
      for (let h = 0; h < 24; h++) {
        const a = (h / 24) * Math.PI * 2;
        const major = h % 2 === 0;
        ctx.strokeStyle = withAlpha(h % 6 === 0 ? "#ffffff" : cGlow, h % 6 === 0 ? 0.88 : major ? 0.56 : 0.28);
        ctx.lineWidth = h % 6 === 0 ? 3 : major ? 1.8 : 1.1;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * (major ? 178 : 186), Math.sin(a) * (major ? 178 : 186));
        ctx.lineTo(Math.cos(a) * 198, Math.sin(a) * 198);
        ctx.stroke();
      }
      for (let i = 1; i <= 3; i++) {
        const r = i * 54;
        const a = t * (0.92 / i) + i * 1.15;
        ctx.strokeStyle = withAlpha(cGlow, 0.36);
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.arc(0, 0, r, 0, Math.PI * 2);
        ctx.stroke();
        ctx.strokeStyle = withAlpha(cAccent, 0.65);
        ctx.lineWidth = 3.2;
        ctx.beginPath();
        ctx.arc(0, 0, r, a - 0.55, a);
        ctx.stroke();
        drawGlowHalo(ctx, Math.cos(a) * r, Math.sin(a) * r, 22 + i * 4, cAccent, "#ffffff", 0.94);
      }
      // İkiz usturlab gösterge ibreleri
      for (const [ang, len, lw] of [[t * 0.42, 162, 2.8], [-t * 0.18 + 1.1, 118, 2.2]] as const) {
        ctx.strokeStyle = withAlpha("#fef3c7", 0.72);
        ctx.lineWidth = lw;
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(Math.cos(ang) * len, Math.sin(ang) * len);
        ctx.stroke();
      }
      drawGear(ctx, 0, 0, 46, 12, t * 0.55, cGlow);
      ctx.restore();
      return true;
    }

    case "anim_calendar_pages_flutter": {
      // Yükseltme #149: Dikdörtgen kartlar yerine rüzgârda kıvrılan tezhipli ömür yaprakları & altın satır izleri
      for (let i = 0; i < 8; i++) {
        const prog = (p * 1.8 + i * 0.18) % 1;
        const y = -110 + prog * 270;
        const x = Math.sin(prog * 4.8 + i * 1.3) * 115;
        const curl = Math.sin(prog * 6 + i) * 7;
        ctx.save();
        ctx.translate(x, y);
        ctx.rotate(prog * 1.35 - 0.55);
        ctx.scale(1, 0.55 + 0.45 * Math.cos(prog * 5 + i));
        ctx.globalAlpha = Math.sin(prog * Math.PI);
        const leafG = ctx.createLinearGradient(-42, -30, 42, 30);
        leafG.addColorStop(0, withAlpha(cMid, 0.86));
        leafG.addColorStop(0.55, withAlpha(cAccent, 0.28));
        leafG.addColorStop(1, "rgba(10, 15, 28, 0.88)");
        ctx.fillStyle = leafG;
        ctx.strokeStyle = withAlpha(cGlow, 0.78);
        ctx.lineWidth = 1.9;
        ctx.beginPath();
        ctx.moveTo(-40, -28 + curl);
        ctx.quadraticCurveTo(0, -34, 40, -26 - curl);
        ctx.quadraticCurveTo(44, 0, 38, 28 + curl);
        ctx.quadraticCurveTo(0, 34, -38, 26 - curl);
        ctx.quadraticCurveTo(-44, 0, -40, -28 + curl);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        ctx.strokeStyle = withAlpha("#ffffff", 0.48);
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.moveTo(-24, -7);
        ctx.quadraticCurveTo(0, -10, 24, -7);
        ctx.moveTo(-24, 9);
        ctx.quadraticCurveTo(0, 6, 16, 9);
        ctx.stroke();
        ctx.restore();
      }
      return true;
    }

    case "anim_candle_time_marks": {
      // Yükseltme #148: Mum Işığı Yarı-Saydam Balmumu İçi Parıltısı (subsurface glow), Yuvarlatılmış Erime Dudağı & Sıcak Hâle
      const melt = 68 + (1 - p) * 155;
      const topY = 182 - melt;
      const waxG = ctx.createLinearGradient(0, topY, 0, 182);
      waxG.addColorStop(0, withAlpha(cGlow, 0.62));
      waxG.addColorStop(0.28, withAlpha(cAccent, 0.36));
      waxG.addColorStop(0.75, "rgba(28, 19, 12, 0.88)");
      waxG.addColorStop(1, "rgba(10, 8, 14, 0.95)");
      ctx.fillStyle = waxG;
      ctx.strokeStyle = withAlpha(cAccent, 0.72);
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.roundRect(-36, topY, 72, melt, [16, 16, 8, 8]);
      ctx.fill();
      ctx.stroke();
      // Balmumu tepe şamdanı ve iç parıltı
      drawGlowHalo(ctx, 0, topY + 22, 54 * pulse, "#fb923c", cGlow, 0.38);
      for (let m = 1; m <= 4; m++) {
        const my = 182 - m * 42;
        if (my > topY + 18) {
          ctx.strokeStyle = withAlpha(cGlow, 0.48);
          ctx.lineWidth = 1.6;
          ctx.beginPath();
          ctx.moveTo(-16, my);
          ctx.lineTo(16, my);
          ctx.stroke();
        }
      }
      const flick = Math.sin(t * 7.5) * 4;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, flick * 0.5, topY - 30, 96 * pulse, "#fb923c", "#fde047", 0.92);
      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.moveTo(0, topY - 4);
      ctx.quadraticCurveTo(16, topY - 22, flick, topY - 46);
      ctx.quadraticCurveTo(-16, topY - 22, 0, topY - 4);
      ctx.fill();
      ctx.restore();
      return true;
    }

    case "anim_sand_dune_ripple_shift": {
      // Sinematik Çöl Kumulları & Rüzgâr Dalgaları (katmanlı altın-kehribar gölge dolgulu kumul kıvrımları)
      for (let r = -3; r <= 3; r++) {
        const baseY = r * 42;
        const duneG = ctx.createLinearGradient(0, baseY - 22, 0, baseY + 46);
        duneG.addColorStop(0, withAlpha(r % 2 === 0 ? cAccent : cGlow, 0.28));
        duneG.addColorStop(1, "transparent");
        ctx.fillStyle = duneG;
        ctx.beginPath();
        ctx.moveTo(-240, baseY + 50);
        for (let x = -240; x <= 240; x += 16) {
          const y = baseY + Math.sin(x * 0.022 + t * 1.15 + r * 0.85) * 18;
          ctx.lineTo(x, y);
        }
        ctx.lineTo(240, baseY + 50);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = withAlpha(r % 2 === 0 ? cGlow : cAccent, 0.72);
        ctx.lineWidth = 2.8;
        ctx.beginPath();
        for (let x = -240; x <= 240; x += 16) {
          const y = baseY + Math.sin(x * 0.022 + t * 1.15 + r * 0.85) * 18;
          if (x === -240) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
      return true;
    }

    case "anim_tree_rings_growth": {
      // Sinematik Asırlık Çınar Yaş Halkaları (organik altın-zümrüt büyüme + merkez hayat parıltısı)
      const rings = 10;
      drawGlowHalo(ctx, 0, 0, 74 * pulse, cAccent, cGlow, 0.62);
      for (let r = 1; r <= rings; r++) {
        const show = smootherstep((r - 1) / rings, r / rings, p + 0.16);
        if (show <= 0.02) continue;
        ctx.strokeStyle = withAlpha(r % 2 === 0 ? cGlow : cAccent, (0.82 - r * 0.04) * show);
        ctx.lineWidth = 3.2 - r * 0.14;
        ctx.beginPath();
        for (let a = 0; a <= Math.PI * 2 + 0.15; a += 0.18) {
          const wob = 1 + 0.055 * Math.sin(a * 5 + r * 1.1) + 0.03 * Math.cos(a * 3 - r);
          const x = Math.cos(a) * r * 20 * wob;
          const y = Math.sin(a) * r * 20 * wob;
          if (a === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
      return true;
    }

    case "anim_hourglass_flip_eternal": {
      // Yükseltme #165: Kavisli Kristal Kum Saati, Altın Ahşap Başlıklar & Akan Altın Zerreler (keskin üçgen yerine akışkan cam)
      const flip = p > 0.78 ? smootherstep(0.78, 1, p) * Math.PI : 0;
      const drain = Math.min(1, p / 0.78);
      ctx.save();
      ctx.rotate(flip);
      // İç cam derinlik dolumu
      const bulbG = ctx.createLinearGradient(0, -150, 0, 150);
      bulbG.addColorStop(0, "rgba(186, 230, 253, 0.14)");
      bulbG.addColorStop(0.5, "rgba(15, 23, 42, 0.28)");
      bulbG.addColorStop(1, "rgba(186, 230, 253, 0.16)");
      ctx.fillStyle = bulbG;
      ctx.strokeStyle = cGlow;
      ctx.lineWidth = 3.8;
      ctx.beginPath();
      ctx.moveTo(-88, -148);
      ctx.bezierCurveTo(-88, -42, -14, -18, -7, 0);
      ctx.bezierCurveTo(-14, 18, -88, 42, -88, 148);
      ctx.lineTo(88, 148);
      ctx.bezierCurveTo(88, 42, 14, 18, 7, 0);
      ctx.bezierCurveTo(14, -18, 88, -42, 88, -148);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      // Üst kum haznesi & alt yumuşak kum tepeciği
      const topH = (1 - drain) * 108;
      const botH = 14 + drain * 106;
      const sandGrad = ctx.createLinearGradient(0, -120, 0, 148);
      sandGrad.addColorStop(0, "#fef3c7");
      sandGrad.addColorStop(0.5, cAccent);
      sandGrad.addColorStop(1, "#b45309");
      ctx.fillStyle = sandGrad;
      if (topH > 4) {
        const tw = 66 * (topH / 108);
        ctx.beginPath();
        ctx.moveTo(-tw, -10 - topH);
        ctx.quadraticCurveTo(0, -6 - topH, tw, -10 - topH);
        ctx.lineTo(0, -4);
        ctx.closePath();
        ctx.fill();
      }
      ctx.beginPath();
      ctx.moveTo(-78, 147);
      ctx.quadraticCurveTo(0, 147 - botH * 1.38, 78, 147);
      ctx.closePath();
      ctx.fill();
      // Boğazdan akan altın zerreler + üst/alt altın kaideler
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let gd = 0; gd < 7; gd++) {
        const gy = (t * 135 + gd * 22) % 142;
        ctx.fillStyle = gd % 2 === 0 ? "#ffffff" : cGlow;
        ctx.beginPath();
        ctx.arc(Math.sin(t * 7 + gd) * 2.5, gy, 2.2, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
      ctx.fillStyle = cAccent;
      ctx.beginPath();
      ctx.roundRect(-102, -162, 204, 16, 8);
      ctx.roundRect(-102, 146, 204, 16, 8);
      ctx.fill();
      drawGlowHalo(ctx, 0, 0, 56 * pulse, cAccent, "#ffffff", 0.88);
      ctx.restore();
      return true;
    }

    // ------------------------------------------------------------------------
    // 3B & 6B. KALP, RUH, NEFES & AKUSTİK (14 MOTOR — SİNEMA KALİTESİ)
    // ------------------------------------------------------------------------
    case "anim_dhikr_ring_pulse":
    case "anim_calm_pulse_horizon": {
      // Sinematik Zikir & Sekînet Dalgaları (7 konsantrik additive nur halkası + 12 tesbih noktası)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let r = 1; r <= 7; r++) {
        const rad = ((r * 38 + t * 48) % 266) + 22;
        const fade = Math.max(0, 1 - rad / 288);
        ctx.strokeStyle = withAlpha(r % 2 === 0 ? cGlow : cAccent, 0.78 * fade);
        ctx.lineWidth = 3.2 * fade + 1;
        ctx.beginPath();
        ctx.arc(0, 0, rad, 0, Math.PI * 2);
        ctx.stroke();
      }
      for (let b = 0; b < 12; b++) {
        const a = (b / 12) * Math.PI * 2 + t * 0.25;
        drawGlowHalo(ctx, Math.cos(a) * 118, Math.sin(a) * 118, 14, cAccent, "#ffffff", 0.7);
      }
      drawGlowHalo(ctx, 0, 0, 68 * pulse, cAccent, "#ffffff", 0.94);
      ctx.restore();
      return true;
    }

    case "anim_breathing_tori_sphere": {
      // Sinematik Nefes Alan Nur Küresi (çift katmanlı yörünge noktaları + nefes hâlesi)
      const breath = 0.66 + 0.34 * Math.sin(t * 1.1);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let layer = 0; layer < 2; layer++) {
        const count = 44;
        for (let i = 0; i < count; i++) {
          const a = (i / count) * Math.PI * 2 + t * (layer === 0 ? 0.24 : -0.18);
          const r = (142 - layer * 42) * breath;
          ctx.fillStyle = withAlpha(i % 2 === 0 ? cGlow : cAccent, 0.85 - layer * 0.2);
          ctx.beginPath();
          ctx.arc(Math.cos(a) * r, Math.sin(a) * r * (layer === 0 ? 0.85 : 0.65), layer === 0 ? 4.4 : 3.2, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      drawGlowHalo(ctx, 0, 0, 108 * breath * pulse, cAccent, cGlow, 0.86);
      ctx.restore();
      return true;
    }

    case "anim_heart_aura_petals": {
      // Sinematik Gönül Sekînet Hâlesi (dolgulu yumuşak ışık katmanları + additive parlama)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, -6, 115 * pulse, cAccent, cGlow, 0.65);
      for (let s = 1; s <= 5; s++) {
        const scF = 0.48 + s * 0.26 + 0.06 * Math.sin(t * 2.4 - s * 0.8);
        ctx.save();
        ctx.scale(scF, scF);
        ctx.fillStyle = withAlpha(s === 1 ? "#ffffff" : cAccent, Math.max(0.04, 0.22 - s * 0.035));
        ctx.strokeStyle = withAlpha(s === 1 ? "#ffffff" : s % 2 === 0 ? cGlow : cAccent, 0.88 - s * 0.14);
        ctx.lineWidth = 3.4 - s * 0.35;
        ctx.beginPath();
        ctx.moveTo(0, 48);
        ctx.bezierCurveTo(-85, -12, -55, -85, 0, -34);
        ctx.bezierCurveTo(55, -85, 85, -12, 0, 48);
        ctx.fill();
        ctx.stroke();
        ctx.restore();
      }
      ctx.restore();
      return true;
    }

    case "anim_circular_audio_radar": {
      // Yükseltme #176: Dairesel Tilâvet & Akustik Rezonans Tâcı (taban halkası + radyal sönümlü çubuklar + çift halka parıltısı)
      const bars = 56;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, 102 * pulse, cAccent, cGlow, 0.58);
      ctx.strokeStyle = withAlpha(cGlow, 0.44);
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.arc(0, 0, 86, 0, Math.PI * 2);
      ctx.stroke();
      for (let i = 0; i < bars; i++) {
        const a = (i / bars) * Math.PI * 2 - Math.PI / 2;
        const amp = (24 + 74 * Math.abs(Math.sin(t * 4.2 + i * 0.45))) * (0.65 + 0.55 * speakBoost);
        const x0 = Math.cos(a) * 86;
        const y0 = Math.sin(a) * 86;
        const x1 = Math.cos(a) * (86 + amp);
        const y1 = Math.sin(a) * (86 + amp);
        const bg = ctx.createLinearGradient(x0, y0, x1, y1);
        bg.addColorStop(0, withAlpha(i % 4 === 0 ? "#ffffff" : cGlow, 0.9));
        bg.addColorStop(1, withAlpha(cAccent, 0.14));
        ctx.strokeStyle = bg;
        ctx.lineWidth = 3.8;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(x0, y0);
        ctx.lineTo(x1, y1);
        ctx.stroke();
      }
      ctx.restore();
      return true;
    }

    case "anim_freq_ribbon_mesh":
    case "anim_voice_waveform_silk": {
      // Yükseltme #176: Kenarlarda yumuşakça eriyen ipek tilâvet dalgaları (7 katmanlı horizontal gradient)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let k = 0; k < 7; k++) {
        const wGrad = ctx.createLinearGradient(-248, 0, 248, 0);
        const baseA = 0.8 - Math.abs(k - 3) * 0.12;
        wGrad.addColorStop(0, "transparent");
        wGrad.addColorStop(0.18, withAlpha(k === 3 ? "#ffffff" : k % 2 === 0 ? cGlow : cAccent, baseA));
        wGrad.addColorStop(0.82, withAlpha(k === 3 ? "#ffffff" : k % 2 === 0 ? cGlow : cAccent, baseA));
        wGrad.addColorStop(1, "transparent");
        ctx.strokeStyle = wGrad;
        ctx.lineWidth = k === 3 ? 4.2 : 2.6;
        ctx.beginPath();
        for (let x = -248; x <= 248; x += 10) {
          const env = Math.cos((x / 248) * (Math.PI / 2));
          const amp = (26 + speakBoost * 52) * env * (0.65 + (k % 3) * 0.22);
          const y = Math.sin(x * 0.028 + t * 3.6 + k * 0.75) * amp;
          if (x === -248) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
      drawGlowHalo(ctx, 0, 0, 92 * pulse, cAccent, cGlow, 0.44);
      ctx.restore();
      return true;
    }

    case "anim_ney_flute_soundwaves": {
      // Yükseltme #177: Boğumlu Gerçek Kamış Ney (5 boğum halkası + fildişi başpâre + 6 perde deliği + yükselen makam halkaları)
      const x0 = -180;
      const y0 = 115;
      const x1 = 48;
      const y1 = -108;
      const neyG = ctx.createLinearGradient(x0, y0, x1, y1);
      neyG.addColorStop(0, "#78350f");
      neyG.addColorStop(0.5, cAccent);
      neyG.addColorStop(1, cGlow);
      ctx.strokeStyle = neyG;
      ctx.lineWidth = 11;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(x0, y0);
      ctx.lineTo(x1, y1);
      ctx.stroke();

      // Başpâre (üst ağızlık halkası) + 5 kamış boğumu
      const angPerp = Math.atan2(y1 - y0, x1 - x0) + Math.PI / 2;
      for (let nd = 0; nd < 5; nd++) {
        const f = 0.14 + nd * 0.18;
        const nx = x0 + (x1 - x0) * f;
        const ny = y0 + (y1 - y0) * f;
        ctx.strokeStyle = withAlpha("#fef3c7", 0.72);
        ctx.lineWidth = 2.6;
        ctx.beginPath();
        ctx.moveTo(nx - Math.cos(angPerp) * 8, ny - Math.sin(angPerp) * 8);
        ctx.lineTo(nx + Math.cos(angPerp) * 8, ny + Math.sin(angPerp) * 8);
        ctx.stroke();
      }
      // Başpâre ve 6 perde deliği
      drawGlowHalo(ctx, x0, y0, 16, "#fef3c7", "#ffffff", 0.65);
      for (let h = 0; h < 6; h++) {
        const f = 0.24 + h * 0.095;
        const hx = x0 + (x1 - x0) * f;
        const hy = y0 + (y1 - y0) * f;
        ctx.fillStyle = "#1c1917";
        ctx.beginPath();
        ctx.arc(hx, hy, 2.7, 0, Math.PI * 2);
        ctx.fill();
      }

      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let i = 0; i < 8; i++) {
        const prog = (t * 0.52 + i * 0.14) % 1;
        const cx = 48 + prog * 158;
        const cy = -108 - prog * 102 + Math.sin(prog * 6 + t * 2.1) * 20;
        ctx.strokeStyle = withAlpha(i % 2 === 0 ? "#ffffff" : cGlow, (1 - prog) * 0.78);
        ctx.lineWidth = 2.8 * (1 - prog) + 1;
        ctx.beginPath();
        ctx.arc(cx, cy, 14 + prog * 42, 0, Math.PI * 2);
        ctx.stroke();
      }
      drawGlowHalo(ctx, 48, -108, 48 * pulse, cAccent, "#ffffff", 0.85);
      ctx.restore();
      return true;
    }

    case "anim_whisper_echo_dissolve":
    case "anim_veiled_truth_reveal": {
      // Yükseltme #147: Sert dikdörtgen perde blokları yerine dağılan hacimsel bulut tülleri & merkez hakikat hâlesi
      const open = smootherstep(0.06, 0.86, p);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, (76 + open * 142) * pulse, cGlow, "#ffffff", 0.92);
      for (let r = 1; r <= 5; r++) {
        ctx.strokeStyle = withAlpha(r % 2 === 0 ? cAccent : cGlow, (0.5 - r * 0.07) * open);
        ctx.lineWidth = 2.1;
        ctx.beginPath();
        ctx.arc(0, 0, r * 36 * open + 16, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.restore();
      for (const side of [-1, 1]) {
        const spread = 42 + open * 185;
        for (let b = 0; b < 3; b++) {
          const cxCloud = side * (spread + b * 24);
          const cyCloud = (b - 1) * 74 + Math.sin(t * 0.9 + b * 1.4) * 10;
          const veilG = ctx.createRadialGradient(cxCloud, cyCloud, 14, cxCloud, cyCloud, 155);
          veilG.addColorStop(0, `rgba(4, 7, 15, ${(0.88 - open * 0.56).toFixed(2)})`);
          veilG.addColorStop(0.65, `rgba(8, 13, 28, ${(0.42 - open * 0.28).toFixed(2)})`);
          veilG.addColorStop(1, "transparent");
          ctx.fillStyle = veilG;
          ctx.beginPath();
          ctx.arc(cxCloud, cyCloud, 155, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      return true;
    }

    case "anim_tear_drop_shimmer": {
      // Yükseltme #177: Senkron Damla-Halka Fiziği & Sedefli Işık Yansıması (damla inişinde büyüyen su halkaları)
      const fall = smootherstep(0, 0.78, p);
      const impact = smootherstep(0.66, 0.96, p);
      const dy = -135 + fall * 218;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const dropAlpha = 1 - smootherstep(0.84, 1, p) * 0.45;
      const dropG = ctx.createRadialGradient(-8, dy + 4, 2, 0, dy + 8, 40);
      dropG.addColorStop(0, withAlpha("#ffffff", dropAlpha));
      dropG.addColorStop(0.45, withAlpha(cGlow, 0.72 * dropAlpha));
      dropG.addColorStop(1, "transparent");
      ctx.fillStyle = dropG;
      ctx.beginPath();
      ctx.moveTo(0, dy - 46);
      ctx.quadraticCurveTo(36, dy + 16, 0, dy + 36);
      ctx.quadraticCurveTo(-36, dy + 16, 0, dy - 46);
      ctx.fill();
      ctx.strokeStyle = withAlpha("#ffffff", dropAlpha);
      ctx.lineWidth = 2.6;
      ctx.stroke();
      for (let r = 0; r < 4; r++) {
        const ringP = (impact + r * 0.22) % 1;
        const rad = 20 + ringP * 145;
        ctx.strokeStyle = withAlpha(r % 2 === 0 ? "#ffffff" : cGlow, (0.22 + impact * 0.46) * (1 - ringP));
        ctx.lineWidth = 2.1 - ringP * 0.8;
        ctx.beginPath();
        ctx.ellipse(0, 128, rad, rad * 0.28, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.restore();
      drawGlowHalo(ctx, 0, dy + 8, 54 * pulse, cAccent, "#ffffff", 0.82 * dropAlpha);
      return true;
    }

    case "anim_inner_mirror_reflection": {
      // Yükseltme #178: Eğimli Kenarlı Gönül Aynası, ctx.clip() Cam Yansıma Bandı & Yaldızlı Çerçeve Düğümleri
      ctx.save();
      const mirG = ctx.createRadialGradient(-28, -42, 8, 0, 0, 185);
      mirG.addColorStop(0, "rgba(255,255,255,0.3)");
      mirG.addColorStop(0.55, withAlpha(cAccent, 0.18));
      mirG.addColorStop(1, "rgba(6, 12, 26, 0.72)");
      ctx.fillStyle = mirG;
      ctx.beginPath();
      ctx.ellipse(0, 0, 126, 186, 0, 0, Math.PI * 2);
      ctx.fill();

      // Ayna camı içine kırpılmış 45-deg kayan speküler ışık şeridi & iç hâle
      ctx.save();
      ctx.beginPath();
      ctx.ellipse(0, 0, 124, 184, 0, 0, Math.PI * 2);
      ctx.clip();
      ctx.globalCompositeOperation = "lighter";
      const sweepOffset = Math.sin(t * 0.75) * 140;
      ctx.rotate(-0.48);
      const swG = ctx.createLinearGradient(sweepOffset - 54, 0, sweepOffset + 54, 0);
      swG.addColorStop(0, "transparent");
      swG.addColorStop(0.5, withAlpha("#ffffff", 0.34));
      swG.addColorStop(1, "transparent");
      ctx.fillStyle = swG;
      ctx.fillRect(sweepOffset - 54, -260, 108, 520);
      ctx.rotate(0.48);
      drawGlowHalo(ctx, Math.sin(t * 0.9) * 32, Math.cos(t * 0.7) * 44, 102 * pulse, cAccent, cGlow, 0.68);
      ctx.restore();

      for (let k = 0; k < 3; k++) {
        ctx.strokeStyle = withAlpha(k === 0 ? cGlow : cAccent, 0.78 - k * 0.2);
        ctx.lineWidth = 3.5 - k * 0.8;
        ctx.beginPath();
        ctx.ellipse(0, 0, 126 + k * 10, 186 + k * 10, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.restore();
      return true;
    }

    case "anim_soul_ascension_stream": {
      // Yükseltme #178: Üst-Alt Saydamlaşan Yükselen Nur Akışı (createLinearGradient düşey uç yumuşatması)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let i = 0; i < 5; i++) {
        const strCol = i === 2 ? "#ffffff" : i % 2 === 0 ? cGlow : cAccent;
        const baseA = 0.78 - Math.abs(i - 2) * 0.14;
        const sGrad = ctx.createLinearGradient(0, -205, 0, 205);
        sGrad.addColorStop(0, "transparent");
        sGrad.addColorStop(0.2, withAlpha(strCol, baseA));
        sGrad.addColorStop(0.8, withAlpha(strCol, baseA));
        sGrad.addColorStop(1, "transparent");
        ctx.strokeStyle = sGrad;
        ctx.lineWidth = i === 2 ? 4.4 : 2.6;
        ctx.beginPath();
        for (let y = 205; y >= -205; y -= 12) {
          const x = Math.sin(y * 0.022 + t * 2.1 + i * 1.35) * (62 - (205 - y) * 0.09);
          if (y === 205) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
      for (let m = 0; m < 14; m++) {
        const yy = 195 - ((t * 95 + m * 31) % 390);
        const xx = Math.sin(yy * 0.03 + m) * 44;
        drawGlowHalo(ctx, xx, yy, 16, cAccent, "#ffffff", 0.65);
      }
      ctx.restore();
      return true;
    }

    // ------------------------------------------------------------------------
    // 4B. EK HİKMET, İLİM & SEMBOL (14 MOTOR — SİNEMA KALİTESİ)
    // ------------------------------------------------------------------------
    case "anim_ink_drop_bloom_paper":
    case "anim_wax_seal_stamp_glow": {
      // Sinematik Altın Mühür & Ebru Mürekkep Açılımı (katmanlı 16-yıldız rozeti + additive parlama)
      const bloom = smootherstep(0, 0.85, p);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, (56 + bloom * 155) * pulse, cAccent, cGlow, 0.78);
      for (let ring = 0; ring < 3; ring++) {
        const rad = (52 + ring * 38) * bloom;
        ctx.strokeStyle = withAlpha(ring === 0 ? "#ffffff" : cGlow, 0.72 - ring * 0.18);
        ctx.lineWidth = 3.2 - ring * 0.6;
        ctx.beginPath();
        ctx.arc(0, 0, rad, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.rotate(t * 0.14);
      ctx.strokeStyle = withAlpha(cGlow, 0.68 * bloom);
      ctx.lineWidth = 2;
      traceStarPolygon(ctx, 0, 0, 118 * bloom, 68 * bloom, 12, 0);
      ctx.stroke();
      ctx.restore();
      return true;
    }

    case "anim_reed_pen_bismillah_arc":
    case "anim_quill_signature_flourish": {
      // Yükseltme #179: Eğik Kesim Kamış Kalem Ucu & Çift Katmanlı Altın Hat İzi (canlı yazı açısı + kalem kıvılcımı)
      const drawP = smootherstep(0, 0.92, p);
      const totalPts = 64;
      const limit = Math.floor(totalPts * drawP);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.lineCap = "round";
      for (const pass of [0, 1]) {
        ctx.strokeStyle = pass === 0 ? withAlpha(cAccent, 0.42) : cGlow;
        ctx.lineWidth = pass === 0 ? 12 : 4.2;
        ctx.beginPath();
        for (let i = 0; i <= limit; i++) {
          const k = i / totalPts;
          const x = -196 + k * 392;
          const y = Math.sin(k * Math.PI * 2.5) * 68 * (1 - k * 0.32);
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
      const tx = -196 + drawP * 392;
      const ty = Math.sin(drawP * Math.PI * 2.5) * 68 * (1 - drawP * 0.32);
      drawGlowHalo(ctx, tx, ty, 44 * pulse, cAccent, "#ffffff", 0.96);
      // Kamış kalem (qalam) gövdesi & kesik ucu
      ctx.save();
      ctx.translate(tx, ty);
      ctx.rotate(-0.62 + Math.cos(drawP * Math.PI * 2.5) * 0.14);
      const nibG = ctx.createLinearGradient(0, 0, 74, -82);
      nibG.addColorStop(0, "#fef3c7");
      nibG.addColorStop(0.28, cAccent);
      nibG.addColorStop(1, "#78350f");
      ctx.fillStyle = nibG;
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(14, -22);
      ctx.lineTo(78, -96);
      ctx.lineTo(66, -106);
      ctx.lineTo(4, -30);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
      ctx.restore();
      return true;
    }

    case "anim_scroll_unfurl_seal": {
      // Yükseltme #148: Tezhip Çerçeveli Yarı-Şeffaf Kadim Tomar, Yuvarlatılmış Pirinç Rulo Başlıkları & Akan Nur Satırları
      const open = smootherstep(0.05, 0.8, p);
      const w = 52 + open * 165;
      const parchment = ctx.createLinearGradient(-w, 0, w, 0);
      parchment.addColorStop(0, "rgba(18, 14, 12, 0.86)");
      parchment.addColorStop(0.5, "rgba(42, 30, 18, 0.78)");
      parchment.addColorStop(1, "rgba(18, 14, 12, 0.86)");
      ctx.fillStyle = parchment;
      ctx.beginPath();
      ctx.roundRect(-w, -138, w * 2, 276, 14);
      ctx.fill();
      ctx.strokeStyle = withAlpha(cGlow, 0.72);
      ctx.lineWidth = 2.4;
      ctx.stroke();
      for (let ln = -3; ln <= 3; ln++) {
        const lw = (w - 32) * (ln === 0 ? 0.92 : 0.72);
        if (lw > 8) {
          ctx.strokeStyle = withAlpha(ln === 0 ? "#ffffff" : cGlow, 0.48 * open);
          ctx.lineWidth = ln === 0 ? 2.8 : 1.8;
          ctx.beginPath();
          ctx.moveTo(-lw, ln * 30);
          ctx.quadraticCurveTo(0, ln * 30 - 3, lw, ln * 30);
          ctx.stroke();
        }
      }
      for (const side of [-1, 1]) {
        const rx = side === -1 ? -w - 10 : w - 8;
        const rGrad = ctx.createLinearGradient(rx, 0, rx + 18, 0);
        rGrad.addColorStop(0, cAccent);
        rGrad.addColorStop(0.5, "#ffffff");
        rGrad.addColorStop(1, cAccent);
        ctx.fillStyle = rGrad;
        ctx.beginPath();
        ctx.roundRect(rx, -158, 18, 316, 9);
        ctx.fill();
      }
      drawGlowHalo(ctx, 0, 0, 92 * open * pulse, cAccent, cGlow, 0.56);
      return true;
    }

    case "anim_key_unlock_light_gate": {
      // Yükseltme #179: Tezhipli Altın Hikmet Anahtarı & 8 Huzmeli Açılan Nur Kapısı (4-yapraklı başlık + pirinç metalik gövde)
      const turn = smootherstep(0.15, 0.8, p);
      const rot = turn * (Math.PI / 2);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, (78 + turn * 124) * pulse, cAccent, "#ffffff", 0.82);
      for (let ray = 0; ray < 8; ray++) {
        const ra = (ray / 8) * Math.PI * 2 + t * 0.12;
        ctx.strokeStyle = withAlpha(ray % 2 === 0 ? "#ffffff" : cGlow, 0.42 * turn);
        ctx.lineWidth = 2.6;
        ctx.beginPath();
        ctx.moveTo(Math.cos(ra) * 38, Math.sin(ra) * 38);
        ctx.lineTo(Math.cos(ra) * (95 + turn * 82), Math.sin(ra) * (95 + turn * 82));
        ctx.stroke();
      }
      for (let r = 0; r < 2; r++) {
        ctx.strokeStyle = withAlpha(r === 0 ? cGlow : cAccent, 0.52 * turn);
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.arc(0, 0, (92 + r * 38) * (0.4 + turn * 0.6), 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.restore();
      ctx.save();
      ctx.rotate(rot);
      const keyG = ctx.createLinearGradient(-136, -32, 102, 32);
      keyG.addColorStop(0, "#fef3c7");
      keyG.addColorStop(0.5, cAccent);
      keyG.addColorStop(1, cGlow);
      ctx.strokeStyle = keyG;
      ctx.lineWidth = 5.5;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      // Dört yapraklı Osmanlı tezhip anahtar başı + gövde ve dişler
      for (let q = 0; q < 4; q++) {
        const qa = (q * Math.PI) / 2;
        ctx.beginPath();
        ctx.arc(-96 + Math.cos(qa) * 16, Math.sin(qa) * 16, 22, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.beginPath();
      ctx.moveTo(-56, 0);
      ctx.lineTo(98, 0);
      ctx.lineTo(98, 30);
      ctx.moveTo(68, 0);
      ctx.lineTo(68, 22);
      ctx.stroke();
      ctx.restore();
      return true;
    }

    case "anim_lantern_caravan_row": {
      // Sinematik Asılı 5 Osmanlı-Endülüs Kandili & Sıcak Nur Hâlesi (hacimsel cam fener gövdesi)
      for (let i = -2; i <= 2; i++) {
        const sway = Math.sin(t * 0.9 + i * 0.8) * 9;
        const lx = i * 94 + sway;
        const ly = Math.sin(i * 0.95) * 26;
        ctx.strokeStyle = withAlpha(cAccent, 0.65);
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(i * 94, -155);
        ctx.lineTo(lx, ly - 24);
        ctx.stroke();
        // Fener kafesi
        ctx.fillStyle = withAlpha(cGlow, 0.32);
        ctx.strokeStyle = cGlow;
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.moveTo(lx, ly - 24);
        ctx.lineTo(lx + 15, ly - 6);
        ctx.lineTo(lx + 11, ly + 22);
        ctx.lineTo(lx, ly + 32);
        ctx.lineTo(lx - 11, ly + 22);
        ctx.lineTo(lx - 15, ly - 6);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        drawGlowHalo(ctx, lx, ly + 6, (52 - Math.abs(i) * 5) * pulse, cAccent, "#ffffff", 0.88);
      }
      return true;
    }

    case "anim_bridge_arch_build": {
      // Yükseltme #146: Gerçekçi Çok-Katmanlı Vâdî Taş Kemer Köprüsü, Altın Kilit Taşı Nuru & Akış Yansıması
      const blocks = 13;
      const prog = smootherstep(0, 0.85, p);
      const shown = Math.ceil(prog * blocks);
      drawGlowHalo(ctx, 0, -78, 128 * prog * pulse, cAccent, cGlow, 0.68);
      // 1. Köprü iki yan kemer ayağı ve üst köprü tabliyesi silüeti
      for (const side of [-1, 1]) {
        const px = side * 194;
        const pierG = ctx.createLinearGradient(px - 28, -20, px + 28, 130);
        pierG.addColorStop(0, withAlpha(cMid, 0.92));
        pierG.addColorStop(1, "rgba(2, 6, 16, 0.96)");
        ctx.fillStyle = pierG;
        ctx.strokeStyle = withAlpha(cAccent, 0.55 * prog);
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.roundRect(px - 26, -42, 52, 174, 8);
        ctx.fill();
        ctx.stroke();
      }
      // 2. Kademeli yükselen kesme kemer taşları & ortada ışık saçan Kilit Taşı
      for (let i = 0; i < shown; i++) {
        const f = i / (blocks - 1);
        const a = Math.PI * (1 - f);
        const x = Math.cos(a) * 184;
        const y = 78 - Math.sin(a) * 158;
        const isKeystone = i === Math.floor(blocks / 2);
        ctx.save();
        ctx.translate(x, y);
        ctx.rotate(Math.PI / 2 - a);
        const stoneG = ctx.createLinearGradient(-16, -18, 16, 18);
        stoneG.addColorStop(0, isKeystone ? "#ffffff" : withAlpha(cGlow, 0.65));
        stoneG.addColorStop(1, isKeystone ? cAccent : withAlpha(cMid, 0.88));
        ctx.fillStyle = stoneG;
        ctx.strokeStyle = isKeystone ? "#ffffff" : withAlpha(cGlow, 0.85);
        ctx.lineWidth = isKeystone ? 3.2 : 2.0;
        ctx.beginPath();
        ctx.roundRect(-16, -18, 32, 36, 5);
        ctx.fill();
        ctx.stroke();
        ctx.restore();
      }
      if (shown >= 7) {
        drawGlowHalo(ctx, 0, -80, 74 * pulse, "#ffffff", cGlow, 0.82);
      }
      // 3. Alt akarsuda kemerin dalgalanan yaldızlı yansıması
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let r = 0; r < 6; r++) {
        const ry = 114 + r * 14;
        const rw = (165 - r * 18 + Math.sin(t * 2.2 + r) * 12) * prog;
        const rg = ctx.createLinearGradient(-rw, ry, rw, ry);
        rg.addColorStop(0, "transparent");
        rg.addColorStop(0.5, withAlpha(r % 2 === 0 ? cGlow : cAccent, (0.38 - r * 0.045) * prog));
        rg.addColorStop(1, "transparent");
        ctx.fillStyle = rg;
        ctx.fillRect(-rw, ry - 1.5, rw * 2, 3);
      }
      ctx.restore();
      return true;
    }

    case "anim_scales_feather_vs_gold": {
      // Yükseltme #180: Taçlı Altın Mîzân Sütunu, Dolgulu Pirinç Terâzi Kefeleri & Mücevher Askı Düğümü
      const settle = smootherstep(0.08, 0.88, p);
      const tilt = (1 - settle) * 0.24 * Math.cos(t * 1.9);
      ctx.save();
      drawGlowHalo(ctx, 0, -110, 76 * pulse, cAccent, cGlow, 0.58 + settle * 0.3);
      // 1. Dikey mermer-altın mîzan sütunu ve kaide yayı + tepe alemi
      const colGrad = ctx.createLinearGradient(-10, -155, 10, 165);
      colGrad.addColorStop(0, "#ffffff");
      colGrad.addColorStop(0.45, cGlow);
      colGrad.addColorStop(1, withAlpha(cAccent, 0.45));
      ctx.strokeStyle = colGrad;
      ctx.lineWidth = 6;
      ctx.beginPath();
      ctx.moveTo(0, -152);
      ctx.lineTo(0, 154);
      ctx.stroke();
      drawGlowHalo(ctx, 0, -154, 18 * pulse, "#fef3c7", "#ffffff", 0.9);
      ctx.strokeStyle = withAlpha(cAccent, 0.65);
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(0, 168, 68, Math.PI * 1.15, Math.PI * 1.85);
      ctx.stroke();

      // 2. Denge kirişi & dolgulu pirinç terâzi kefeleri
      ctx.translate(0, -112);
      ctx.rotate(tilt);
      drawGlowHalo(ctx, 0, 0, 22, cGlow, "#ffffff", 0.88);
      ctx.strokeStyle = cGlow;
      ctx.lineWidth = 4.5;
      ctx.beginPath();
      ctx.moveTo(-176, 0);
      ctx.lineTo(176, 0);
      ctx.stroke();
      for (const side of [-1, 1]) {
        const px = side * 164;
        ctx.strokeStyle = withAlpha(side === -1 ? cGlow : cAccent, 0.72);
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(px, 0);
        ctx.lineTo(px - 34, 92);
        ctx.moveTo(px, 0);
        ctx.lineTo(px + 34, 92);
        ctx.stroke();
        const panG = ctx.createLinearGradient(px - 38, 84, px + 38, 122);
        panG.addColorStop(0, withAlpha(side === -1 ? cGlow : cAccent, 0.56));
        panG.addColorStop(1, "rgba(24, 18, 10, 0.84)");
        ctx.fillStyle = panG;
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 3.0;
        ctx.beginPath();
        ctx.arc(px, 84, 38, 0.12, Math.PI - 0.12);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        // Kefedeki denge cevheri / inci nuru
        drawGlowHalo(ctx, px, 76, 48 * pulse, side === -1 ? cGlow : cAccent, "#ffffff", 0.76 + settle * 0.22);
      }
      ctx.restore();
      return true;
    }

    case "anim_anchor_deep_sea": {
      // Yükseltme #142: 3-Perdeli Derin Deniz Tevekkül Çıpası (additive ışık hüzmeleri + dalga halkaları + metalik çıpa gövdesi)
      const descend = smootherstep(0, 0.82, p);
      const sway = Math.sin(t * 1.1) * 0.055;
      const yOffset = -45 + descend * 62;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, yOffset + 32, 138 * pulse, cAccent, cGlow, 0.36 + descend * 0.28);
      for (let w = 0; w < 3; w++) {
        const wr = 52 + ((t * 42 + w * 48) % 145);
        ctx.strokeStyle = withAlpha(cGlow, Math.max(0.04, 0.42 * (1 - wr / 200)));
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.ellipse(0, yOffset + 96, wr * 1.1, wr * 0.26, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.restore();

      ctx.save();
      ctx.translate(0, yOffset);
      ctx.rotate(sway);
      // Zincir halkaları
      ctx.strokeStyle = withAlpha(cAccent, 0.72);
      ctx.lineWidth = 2.8;
      for (let l = 0; l < 4; l++) {
        ctx.beginPath();
        ctx.ellipse(0, -196 + l * 16, 6, 10, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      const anchorG = ctx.createLinearGradient(-90, -135, 90, 120);
      anchorG.addColorStop(0, "#ffffff");
      anchorG.addColorStop(0.5, cGlow);
      anchorG.addColorStop(1, cAccent);
      ctx.strokeStyle = anchorG;
      ctx.lineWidth = 5.4;
      ctx.beginPath();
      ctx.arc(0, -125, 22, 0, Math.PI * 2);
      ctx.moveTo(0, -103);
      ctx.lineTo(0, 96);
      ctx.moveTo(-66, -64);
      ctx.lineTo(66, -64);
      ctx.moveTo(-108, 38);
      ctx.quadraticCurveTo(0, 142, 108, 38);
      ctx.stroke();
      // Yükseltme #183: Heykelsi çift çapa tırnağı (fluke), taç çıkıntısı & derin su kostik huzmesi
      ctx.fillStyle = anchorG;
      for (const side of [-1, 1]) {
        ctx.beginPath();
        ctx.moveTo(side * 108, 36);
        ctx.lineTo(side * 124, 52);
        ctx.lineTo(side * 96, 56);
        ctx.closePath();
        ctx.fill();
      }
      drawGlowHalo(ctx, 0, 96, 24 * pulse, cAccent, "#ffffff", 0.72);
      drawGlowHalo(ctx, 0, -125, 34 * pulse, "#ffffff", cGlow, 0.78);
      ctx.restore();
      return true;
    }

    case "anim_lighthouse_rotating_beam": {
      // Yükseltme #166: Osmanlı Kademeli Taş Deniz Feneri, Şerefeli Cam Fanus Kubbesi, Dönen Huzmeler & Su Yansıması
      const sweep = Math.sin(t * 0.85) * 0.55;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (const dir of [-1, 1]) {
        ctx.save();
        ctx.translate(0, -104);
        ctx.rotate(sweep + (dir === -1 ? Math.PI : 0));
        const cone = ctx.createLinearGradient(0, 0, 310, 0);
        cone.addColorStop(0, "rgba(255,255,255,0.92)");
        cone.addColorStop(0.35, withAlpha(cGlow, 0.45));
        cone.addColorStop(1, "transparent");
        ctx.fillStyle = cone;
        ctx.beginPath();
        ctx.moveTo(0, -8);
        ctx.lineTo(310, -94);
        ctx.lineTo(310, 94);
        ctx.lineTo(0, 8);
        ctx.closePath();
        ctx.fill();
        ctx.restore();
      }
      ctx.restore();
      // Kademeli taş kule & taban kaidesi
      const towerG = ctx.createLinearGradient(-46, -84, 46, 152);
      towerG.addColorStop(0, withAlpha(cGlow, 0.35));
      towerG.addColorStop(0.5, "rgba(15, 23, 42, 0.88)");
      towerG.addColorStop(1, withAlpha(cAccent, 0.28));
      ctx.fillStyle = towerG;
      ctx.beginPath();
      ctx.moveTo(-24, -82);
      ctx.lineTo(24, -82);
      ctx.lineTo(38, 126);
      ctx.lineTo(-38, 126);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = cAccent;
      ctx.lineWidth = 2.8;
      ctx.stroke();
      ctx.fillStyle = "rgba(15, 23, 42, 0.92)";
      ctx.beginPath();
      ctx.roundRect(-52, 124, 104, 24, [6, 6, 3, 3]);
      ctx.roundRect(-34, -88, 68, 10, 4);
      ctx.fill();
      ctx.stroke();
      // Cam fanus & kubbe tepeliği
      ctx.strokeStyle = cGlow;
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.arc(0, -104, 22, Math.PI, Math.PI * 2);
      ctx.stroke();
      drawGlowHalo(ctx, 0, -104, 64 * pulse, "#ffffff", cGlow, 0.96);
      for (let rw = 0; rw < 3; rw++) {
        const wy = 158 + rw * 14;
        const wl = 92 - rw * 20;
        const rg = ctx.createLinearGradient(-wl, wy, wl, wy);
        rg.addColorStop(0, "transparent");
        rg.addColorStop(0.5, withAlpha(cGlow, 0.55 - rw * 0.14));
        rg.addColorStop(1, "transparent");
        ctx.fillStyle = rg;
        ctx.fillRect(-wl, wy, wl * 2, 2.5);
      }
      return true;
    }

    case "anim_qibla_mihrab_projection":
    case "anim_dome_blueprint_draft": {
      // Sinematik Mimari Mihrab & Kubbe Projeksiyonu (3 iç içe sivri kemer + altın rub-el-hizb + yükselen nur)
      const draw = smootherstep(0, 0.88, p);
      ctx.save();
      for (let tier = 0; tier < 3; tier++) {
        const r = 172 - tier * 34;
        ctx.strokeStyle = withAlpha(tier === 0 ? cGlow : tier === 1 ? "#ffffff" : cAccent, (0.78 - tier * 0.16) * (0.35 + draw * 0.65));
        ctx.lineWidth = 3.5 - tier * 0.7;
        ctx.beginPath();
        ctx.arc(0, 26, r, Math.PI, Math.PI + Math.PI * draw);
        ctx.stroke();
      }
      // Sütun dikmeleri ve taban hattı
      const colH = 148 * draw;
      ctx.strokeStyle = withAlpha(cAccent, 0.72);
      ctx.lineWidth = 2.6;
      for (const side of [-1, 1]) {
        ctx.beginPath();
        ctx.moveTo(side * 172, 26);
        ctx.lineTo(side * 172, 26 + colH);
        ctx.moveTo(side * 138, 26);
        ctx.lineTo(side * 138, 26 + colH);
        ctx.stroke();
      }
      ctx.save();
      ctx.translate(0, -56);
      ctx.rotate(t * 0.18);
      ctx.strokeStyle = withAlpha(cGlow, 0.65 * draw);
      ctx.lineWidth = 1.8;
      traceStarPolygon(ctx, 0, 0, 58 * draw, 32 * draw, 8, 0);
      ctx.stroke();
      ctx.restore();
      drawGlowHalo(ctx, 0, -56, 86 * pulse, cAccent, cGlow, 0.85 * (0.4 + draw * 0.6));
      ctx.restore();
      return true;
    }

    case "anim_magnifying_truth_glass": {
      // Yükseltme #142: Hacimsel İbret Merceği & Aydınlanan Hikmet Geometrisi (kırpılmış mercek içi nur, cam yansıma yayı, altın kasnak)
      const scan = smootherstep(0, 1, p);
      const lx = Math.sin(t * 0.85) * 68;
      const ly = Math.cos(t * 0.65) * 34;
      const lensR = 88;
      ctx.save();
      ctx.strokeStyle = withAlpha(cAccent, 0.34);
      ctx.lineWidth = 2;
      traceStarPolygon(ctx, 0, 0, 152, 92, 8, 0);
      ctx.stroke();

      // Mercek camı içi büyütülmüş ve parlayan hikmet çekirdeği
      ctx.save();
      ctx.beginPath();
      ctx.arc(lx, ly, lensR - 3, 0, Math.PI * 2);
      ctx.clip();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, lx, ly, 112 * pulse, cGlow, "#ffffff", 0.72);
      ctx.strokeStyle = withAlpha("#ffffff", 0.78 * (0.4 + scan * 0.6));
      ctx.lineWidth = 2.8;
      traceStarPolygon(ctx, 0, 0, 174, 106, 8, t * 0.14);
      ctx.stroke();
      // Cam üstünde parlayan kavisli yansıma
      ctx.strokeStyle = "rgba(255,255,255,0.42)";
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.arc(lx, ly, lensR - 18, Math.PI * 1.12, Math.PI * 1.56);
      ctx.stroke();
      ctx.restore();

      // Çift katlı altın mercek kasnağı ve sapı
      ctx.strokeStyle = cGlow;
      ctx.lineWidth = 6.5;
      ctx.beginPath();
      ctx.arc(lx, ly, lensR, 0, Math.PI * 2);
      ctx.stroke();
      ctx.strokeStyle = cAccent;
      ctx.lineWidth = 9;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(lx + 62, ly + 62);
      ctx.lineTo(lx + 138, ly + 138);
      ctx.stroke();
      ctx.restore();
      return true;
    }

    case "anim_crown_of_wisdom_rays": {
      // Sinematik Hikmet Tâcı & 9 Yelpaze Nur Huzmesi (Additive + Geometrik Işık Hâlesi)
      const open = smootherstep(0, 0.85, p);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let i = -4; i <= 4; i++) {
        const a = -Math.PI / 2 + i * (0.19 * (0.65 + open * 0.35));
        const len = (245 - Math.abs(i) * 20) * (0.55 + open * 0.45);
        const rayG = ctx.createLinearGradient(0, 55, Math.cos(a) * len, 55 + Math.sin(a) * len);
        rayG.addColorStop(0, i === 0 ? "#ffffff" : cGlow);
        rayG.addColorStop(0.55, withAlpha(cAccent, 0.45));
        rayG.addColorStop(1, "transparent");
        ctx.strokeStyle = rayG;
        ctx.lineWidth = i === 0 ? 9 : 5 - Math.abs(i) * 0.5;
        ctx.beginPath();
        ctx.moveTo(0, 55);
        ctx.lineTo(Math.cos(a) * len, 55 + Math.sin(a) * len);
        ctx.stroke();
      }
      ctx.restore();
      ctx.strokeStyle = withAlpha(cGlow, 0.65);
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      ctx.arc(0, 55, 84, Math.PI * 1.12, Math.PI * 1.88);
      ctx.stroke();
      drawGlowHalo(ctx, 0, 55, 88 * pulse, cAccent, cGlow, 0.92);
      return true;
    }

    // ------------------------------------------------------------------------
    // 10. MİMARİ, DOĞA & YAŞAM SEMBOLİZMİ (16 MOTOR — %100 HANEFÎ FIKHINA UYGUN, CANLI FİGÜRSÜZ)
    // ------------------------------------------------------------------------
    case "anim_butterfly_metamorphosis":
    case "anim_phoenix_ember_rise": {
      // Hanefî Fıkhına %100 Uygun Soyut Dönüşüm & Diriliş Işık Kurdeleleri (sıfır kelebek/kuş/kanat — saf yükselen nur şeritleri ve köz halkaları)
      const rise = smootherstep(0, 1, p);
      const col = animId === "anim_phoenix_ember_rise" ? "#fb923c" : cGlow;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let r = 0; r < 6; r++) {
        const phase = t * 1.6 + r * 0.72;
        const spread = (52 + r * 28) * (0.45 + rise * 0.65);
        ctx.strokeStyle = withAlpha(r % 2 === 0 ? col : cAccent, 0.68 - r * 0.08);
        ctx.lineWidth = 3.6 - r * 0.35;
        ctx.beginPath();
        for (let step = 0; step <= 24; step++) {
          const u = step / 24;
          const yy = 140 - u * (240 + rise * 60);
          const xx = Math.sin(u * Math.PI * 2.2 + phase) * spread * Math.sin(u * Math.PI);
          if (step === 0) ctx.moveTo(xx, yy);
          else ctx.lineTo(xx, yy);
        }
        ctx.stroke();
      }
      for (let m = 0; m < 18; m++) {
        const ang = (m / 18) * Math.PI * 2 + t * 0.55;
        const dist = 36 + ((m * 29 + t * 55) % 165);
        const mx = Math.cos(ang) * dist * 0.85;
        const my = Math.sin(ang) * dist * 0.55 - rise * 40;
        ctx.fillStyle = withAlpha(m % 3 === 0 ? "#ffffff" : col, 0.78 * (1 - dist / 210));
        ctx.beginPath();
        ctx.arc(mx, my, 2.2 + (m % 3) * 0.8, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
      drawGlowHalo(ctx, 0, -18 * rise, 78 * pulse, cAccent, col, 0.9);
      return true;
    }

    case "anim_migrating_v_flock": {
      // Hanefî Fıkhına %100 Uygun V-Nizamı Kılavuz Yıldız Kervanı & Işık Kuyrukları (sıfır kuş/canlı figür — saf yıldız ışık kümeleri)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let k = -3; k <= 3; k++) {
        const lead = Math.abs(k);
        const bx = k * 56 + (p - 0.5) * 90;
        const by = lead * 36 - 52 + Math.sin(t * 2.1 + lead * 0.8) * 10;
        const tailLen = 58 - lead * 6;
        const trailG = ctx.createLinearGradient(bx, by, bx - tailLen * 0.75, by + tailLen * 0.5);
        trailG.addColorStop(0, k === 0 ? "#ffffff" : cGlow);
        trailG.addColorStop(0.5, withAlpha(cAccent, 0.45));
        trailG.addColorStop(1, "transparent");
        ctx.strokeStyle = trailG;
        ctx.lineWidth = k === 0 ? 4.2 : 2.6;
        ctx.beginPath();
        ctx.moveTo(bx, by);
        ctx.lineTo(bx - tailLen * 0.75, by + tailLen * 0.5);
        ctx.stroke();
        drawGlowHalo(ctx, bx, by, k === 0 ? 28 * pulse : 18, cAccent, k === 0 ? "#ffffff" : cGlow, 0.9);
      }
      ctx.restore();
      return true;
    }

    case "anim_ocean_swell_layers":
    case "anim_river_meander_flow": {
      // Sinematik Çok Katmanlı Dalga & Akarsu Kostikleri (derinlik geçişli dolgu + köpük ışığı)
      ctx.save();
      for (let w = 0; w < 6; w++) {
        const baseY = -95 + w * 44;
        const fillG = ctx.createLinearGradient(0, baseY - 26, 0, baseY + 68);
        fillG.addColorStop(0, withAlpha(w % 2 === 0 ? cGlow : cAccent, 0.34 - w * 0.04));
        fillG.addColorStop(1, "transparent");
        ctx.fillStyle = fillG;
        ctx.beginPath();
        ctx.moveTo(-250, baseY + 70);
        for (let x = -250; x <= 250; x += 14) {
          const y = baseY + Math.sin(x * 0.018 + t * (1.8 + w * 0.22) + w * 1.1) * (18 + w * 2.5);
          ctx.lineTo(x, y);
        }
        ctx.lineTo(250, baseY + 70);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = withAlpha(w === 0 ? "#ffffff" : w % 2 === 0 ? cGlow : cAccent, 0.78 - w * 0.09);
        ctx.lineWidth = 3.2 - w * 0.3;
        ctx.beginPath();
        for (let x = -250; x <= 250; x += 14) {
          const y = baseY + Math.sin(x * 0.018 + t * (1.8 + w * 0.22) + w * 1.1) * (18 + w * 2.5);
          if (x === -250) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
      drawGlowHalo(ctx, Math.sin(t * 0.7) * 60, -25, 90 * pulse, cAccent, cGlow, 0.45);
      ctx.restore();
      return true;
    }

    case "anim_whirlpool_vortex_pull": {
      // Sinematik Derin Girdap & Sarmal Akıntı (additive + derinleşen spiral katmanlar)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 20, 115 * pulse, cAccent, cGlow, 0.55);
      for (let r = 1; r <= 9; r++) {
        const yOff = (r - 5) * 18;
        ctx.strokeStyle = withAlpha(r % 2 === 0 ? cGlow : cAccent, 0.78 - r * 0.06);
        ctx.lineWidth = 3.6 - r * 0.22;
        ctx.beginPath();
        ctx.ellipse(0, yOff, r * 28, r * 11, t * (0.45 + (10 - r) * 0.05) + r * 0.3, 0, Math.PI * 1.72);
        ctx.stroke();
      }
      ctx.restore();
      return true;
    }

    case "anim_raindrops_on_window":
    case "anim_waterfall_mist_veil": {
      // Sinematik Rahmet Yağmuru & Şelale Sisi (parlak damla izleri + su halkaları + hacimsel sis)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let d = 0; d < 28; d++) {
        const x = -220 + ((d * 37) % 440);
        const speed = 155 + (d % 5) * 38;
        const y = -195 + ((t * speed + d * 49) % 385);
        const len = 28 + (d % 4) * 12;
        const dropG = ctx.createLinearGradient(x, y, x, y + len);
        dropG.addColorStop(0, "transparent");
        dropG.addColorStop(0.75, withAlpha(d % 3 === 0 ? "#ffffff" : cGlow, 0.78));
        dropG.addColorStop(1, "#ffffff");
        ctx.strokeStyle = dropG;
        ctx.lineWidth = d % 3 === 0 ? 2.8 : 1.8;
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(x, y + len);
        ctx.stroke();
      }
      for (let r = 0; r < 4; r++) {
        const rad = ((t * 58 + r * 42) % 160) + 18;
        ctx.strokeStyle = withAlpha(cGlow, 0.42 * (1 - rad / 180));
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.ellipse((r - 1.5) * 72, 152, rad * 0.65, rad * 0.2, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.restore();
      drawGlowHalo(ctx, 0, 155, 195, cAccent, "#ffffff", 0.42);
      return true;
    }

    case "anim_lightning_branch_fork": {
      // Yükseltme #167: Fırtına Bulutu Hâlesi, Canlı Kıvılcım Titreşimli Şimşek Dalları & Zemin Çarpma Parıltısı
      const flash = 0.55 + 0.45 * Math.abs(Math.sin(t * 5.2));
      const jA = Math.sin(t * 17) * 5;
      const jB = Math.cos(t * 14) * 6;
      const boltPts: Array<[number, number]> = [
        [0, -188],
        [-36 + jA, -96],
        [28 - jB * 0.6, -30],
        [-42 + jA * 0.8, 62],
        [14, 174],
      ];
      const branchA: Array<[number, number]> = [
        [-36 + jA, -96],
        [-94 + jB, -42],
        [-132 + jA, 16],
      ];
      const branchB: Array<[number, number]> = [
        [28 - jB * 0.6, -30],
        [98 - jA, 24],
        [138 + jB * 0.7, 96],
      ];
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, -182, 130, "#64748b", "#94a3b8", 0.34);
      drawGlowHalo(ctx, 0, -20, 188 * pulse, "#38bdf8", "#ffffff", 0.48 + flash * 0.35);
      for (const pass of [0, 1]) {
        ctx.strokeStyle = pass === 0 ? withAlpha("#38bdf8", 0.55 * flash) : withAlpha("#ffffff", 0.94 * flash);
        ctx.lineWidth = pass === 0 ? 12 : 3.8;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.beginPath();
        boltPts.forEach(([x, y], i) => (i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
        ctx.stroke();
        ctx.lineWidth = pass === 0 ? 6 : 2.1;
        for (const br of [branchA, branchB]) {
          ctx.beginPath();
          br.forEach(([x, y], i) => (i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
          ctx.stroke();
        }
      }
      drawGlowHalo(ctx, 14, 174, 52 * flash, "#38bdf8", "#ffffff", 0.85 * flash);
      ctx.restore();
      return true;
    }

    case "anim_snow_crystal_dendrite": {
      // Yükseltme #181: Altıgen Kristal Kafesli & Mücevher Uçlu 6 Kollu Kar Kristali (çift altıgen + prizmatik buz parıltısı)
      const bloom = smootherstep(0, 0.85, p);
      ctx.save();
      ctx.rotate(t * 0.16);
      ctx.globalCompositeOperation = "lighter";
      drawGlowHalo(ctx, 0, 0, 118 * pulse, "#38bdf8", "#ffffff", 0.48);
      for (const hexR of [48, 92]) {
        ctx.strokeStyle = withAlpha("#ffffff", hexR === 48 ? 0.74 : 0.42 * (0.4 + bloom * 0.6));
        ctx.lineWidth = hexR === 48 ? 2.4 : 1.7;
        traceStarPolygon(ctx, 0, 0, hexR * bloom, hexR * 0.866 * bloom, 6, 0);
        ctx.stroke();
      }
      for (let b = 0; b < 6; b++) {
        ctx.save();
        ctx.rotate((b * Math.PI) / 3);
        const len = 186 * (0.4 + bloom * 0.6);
        ctx.strokeStyle = b % 2 === 0 ? "#ffffff" : cGlow;
        ctx.lineWidth = 3.2;
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(0, -len);
        for (const frac of [0.38, 0.66, 0.86]) {
          const y0 = -len * frac;
          const arm = (1 - frac * 0.55) * 48 * bloom;
          ctx.moveTo(0, y0);
          ctx.lineTo(-arm, y0 - arm * 0.82);
          ctx.moveTo(0, y0);
          ctx.lineTo(arm, y0 - arm * 0.82);
          drawGlowHalo(ctx, -arm, y0 - arm * 0.82, 10, "#38bdf8", "#ffffff", 0.45 * bloom);
          drawGlowHalo(ctx, arm, y0 - arm * 0.82, 10, "#38bdf8", "#ffffff", 0.45 * bloom);
        }
        ctx.stroke();
        drawGlowHalo(ctx, 0, -len, 20, cGlow, "#ffffff", 0.8 * bloom);
        ctx.restore();
      }
      ctx.restore();
      return true;
    }

    case "anim_wheat_stalks_sway":
    case "anim_olive_branch_growth": {
      // Yükseltme #167: Kılçıklı Altın Bereket Başakları / Işıltılı Zeytin Meyveleri & Ufuk Toprak Hâlesi
      const grow = smootherstep(0, 0.82, p);
      const isOlive = animId === "anim_olive_branch_growth";
      drawGlowHalo(ctx, 0, 175, 195, cAccent, cGlow, 0.28 + grow * 0.18);
      drawGlowHalo(ctx, 0, -80, 145 * pulse, cAccent, cGlow, 0.42 + grow * 0.25);
      for (let s = -3; s <= 3; s++) {
        const bx = s * 40 + Math.sin(s * 1.9) * 8;
        const sway = Math.sin(t * 1.35 + s * 0.45) * (24 + Math.abs(s) * 4);
        const topY = 175 - (315 - Math.abs(s) * 26) * (0.35 + grow * 0.65);
        ctx.strokeStyle = withAlpha(s === 0 ? cGlow : cAccent, 0.88);
        ctx.lineWidth = s === 0 ? 3.8 : 2.6;
        ctx.beginPath();
        ctx.moveTo(bx, 175);
        ctx.quadraticCurveTo(bx + sway * 0.45, (175 + topY) * 0.5, bx + sway, topY);
        ctx.stroke();
        for (let g = 0; g < 5; g++) {
          const frac = 0.52 + g * 0.1;
          const gy = 175 - (175 - topY) * frac;
          const gx = bx + sway * frac;
          ctx.fillStyle = withAlpha(isOlive ? (g % 2 === 0 ? "#34d399" : "#fef08a") : (g % 2 === 0 ? cGlow : "#ffffff"), 0.82 * grow);
          ctx.beginPath();
          ctx.ellipse(gx - 11, gy, (isOlive ? 8 : 11) * grow, (isOlive ? 6 : 4.8) * grow, -0.55, 0, Math.PI * 2);
          ctx.ellipse(gx + 11, gy, (isOlive ? 8 : 11) * grow, (isOlive ? 6 : 4.8) * grow, 0.55, 0, Math.PI * 2);
          ctx.fill();
        }
        if (!isOlive && grow > 0.35) {
          ctx.strokeStyle = withAlpha("#fef3c7", 0.45 * grow);
          ctx.lineWidth = 1.2;
          for (const side of [-1, 1]) {
            ctx.beginPath();
            ctx.moveTo(bx + sway, topY);
            ctx.lineTo(bx + sway + side * 12, topY - 24 * grow);
            ctx.stroke();
          }
        }
      }
      return true;
    }

    case "anim_mountain_mist_drift": {
      // Yükseltme #147: Zikzak çizgiler yerine yumuşak konturlu çift katmanlı dağ silsilesi & ufuk tabanı sis geçişi
      const bgRidgeG = ctx.createLinearGradient(0, -145, 0, 145);
      bgRidgeG.addColorStop(0, withAlpha(cAccent, 0.36));
      bgRidgeG.addColorStop(0.75, withAlpha(cMid, 0.55));
      bgRidgeG.addColorStop(1, "transparent");
      ctx.fillStyle = bgRidgeG;
      ctx.beginPath();
      ctx.moveTo(-250, 145);
      ctx.quadraticCurveTo(-150, -35, -92, -68);
      ctx.quadraticCurveTo(-25, 18, 22, -24);
      ctx.quadraticCurveTo(92, -142, 138, -88);
      ctx.quadraticCurveTo(195, -20, 250, 145);
      ctx.closePath();
      ctx.fill();

      const fgRidgeG = ctx.createLinearGradient(0, -108, 0, 155);
      fgRidgeG.addColorStop(0, "rgba(12, 22, 42, 0.92)");
      fgRidgeG.addColorStop(0.82, "rgba(6, 11, 22, 0.68)");
      fgRidgeG.addColorStop(1, "transparent");
      ctx.fillStyle = fgRidgeG;
      ctx.beginPath();
      ctx.moveTo(-250, 155);
      ctx.quadraticCurveTo(-136, -65, -78, -102);
      ctx.quadraticCurveTo(-12, 8, 42, -16);
      ctx.quadraticCurveTo(126, -92, 178, -32);
      ctx.quadraticCurveTo(215, 22, 250, 155);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = withAlpha(cGlow, 0.52);
      ctx.lineWidth = 2.0;
      ctx.stroke();

      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let m = 0; m < 4; m++) {
        const x = Math.sin(t * 0.65 + m * 1.7) * 105;
        drawGlowHalo(ctx, x, 18 + m * 28, 138, cGlow, "#ffffff", 0.32);
      }
      ctx.restore();
      return true;
    }

    case "anim_minaret_rise_light": {
      // Yükseltme #147: Kürsü Kaidesi, Daralan Silindirik Gövde, Çift Oymalı Şerefe & Hilâl Âlemli Mimarî Minare
      const rise = smootherstep(0, 0.78, p);
      const baseY = 165;
      const topY = baseY - 305 * rise;
      const spireBaseY = topY + 78 * rise;
      // 1. Mimari taş kürsü ve daralan gövde
      const bodyG = ctx.createLinearGradient(-34, topY, 34, baseY);
      bodyG.addColorStop(0, withAlpha(cGlow, 0.52));
      bodyG.addColorStop(0.5, "rgba(12, 20, 38, 0.92)");
      bodyG.addColorStop(1, withAlpha(cAccent, 0.34));
      ctx.fillStyle = bodyG;
      ctx.beginPath();
      ctx.moveTo(-34, baseY);
      ctx.lineTo(-26, baseY - 46 * rise);
      ctx.lineTo(-19, spireBaseY);
      ctx.lineTo(19, spireBaseY);
      ctx.lineTo(26, baseY - 46 * rise);
      ctx.lineTo(34, baseY);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = withAlpha(cGlow, 0.85);
      ctx.lineWidth = 2.4;
      ctx.stroke();
      // 2. Zarif kurşun külah ve tepe hilâl âlemi
      ctx.beginPath();
      ctx.moveTo(-21, spireBaseY);
      ctx.quadraticCurveTo(-8, topY + 26 * rise, 0, topY);
      ctx.quadraticCurveTo(8, topY + 26 * rise, 21, spireBaseY);
      ctx.closePath();
      ctx.fillStyle = withAlpha(cAccent, 0.52);
      ctx.fill();
      ctx.stroke();
      if (rise > 0.45) {
        const alemY = topY - 12;
        ctx.strokeStyle = "#fef3c7";
        ctx.lineWidth = 2.6;
        ctx.beginPath();
        ctx.arc(0, alemY, 11 * rise, Math.PI * 0.25, Math.PI * 1.75);
        ctx.stroke();
      }
      // 3. Çift şerefe kandil halkaları & avlu tabanı ışığı
      for (const shFrac of [0.35, 0.6]) {
        const sy = topY + (baseY - topY) * shFrac;
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 3.2;
        ctx.beginPath();
        ctx.roundRect(-30, sy - 4, 60, 8, 4);
        ctx.stroke();
        drawGlowHalo(ctx, 0, sy, 48 * pulse, cAccent, cGlow, 0.46 * rise);
      }
      drawGlowHalo(ctx, 0, baseY + 6, 95 * rise, cAccent, cGlow, 0.32);
      drawGlowHalo(ctx, 0, topY, 84 * pulse, cAccent, "#ffffff", 0.92 * rise);
      return true;
    }

    case "anim_roots_mycelium_network": {
      // Yükseltme #182: Kök Kanalları Boyunca Akan Hayat Işığı Nabızları, Toprak Ufku & Üçüncül Kılcal Dallar
      const grow = smootherstep(0, 0.88, p);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      // Toprak yüzeyi yatay ışık ufku
      const gndG = ctx.createLinearGradient(-220, -115, 220, -115);
      gndG.addColorStop(0, "transparent");
      gndG.addColorStop(0.5, withAlpha(cGlow, 0.52 * grow));
      gndG.addColorStop(1, "transparent");
      ctx.strokeStyle = gndG;
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      ctx.moveTo(-220, -115);
      ctx.lineTo(220, -115);
      ctx.stroke();

      drawGlowHalo(ctx, 0, -115, 82 * pulse, cAccent, cGlow, 0.68);
      for (let b = -3; b <= 3; b++) {
        const endX = b * 76 * grow;
        const endY = -115 + (275 - Math.abs(b) * 18) * grow;
        const midX = b * 48 * grow;
        const midY = -115 + 145 * grow;
        ctx.strokeStyle = withAlpha(b === 0 ? "#ffffff" : cAccent, 0.76 - Math.abs(b) * 0.08);
        ctx.lineWidth = b === 0 ? 4.2 : 2.8;
        ctx.beginPath();
        ctx.moveTo(0, -115);
        ctx.bezierCurveTo(b * 22, -25, midX, midY, endX, endY);
        ctx.stroke();
        // İkincil ve üçüncül yan kılcal dallar
        ctx.strokeStyle = withAlpha(cGlow, 0.48 * grow);
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(midX, midY);
        ctx.quadraticCurveTo(midX + b * 24, midY + 42 * grow, endX + (b >= 0 ? 28 : -28) * grow, endY - 18 * grow);
        ctx.moveTo(endX, endY);
        ctx.lineTo(endX + (b >= 0 ? 18 : -18) * grow, endY + 26 * grow);
        ctx.stroke();
        // Kök kanalı boyunca akan ışıklı besin nabzı
        const fFlow = (t * 0.58 + (b + 3) * 0.17) % 1;
        const u = 1 - fFlow;
        const fx = 3 * u * u * fFlow * (b * 22) + 3 * u * fFlow * fFlow * midX + fFlow * fFlow * fFlow * endX;
        const fy = u * u * u * -115 + 3 * u * u * fFlow * -25 + 3 * u * fFlow * fFlow * midY + fFlow * fFlow * fFlow * endY;
        drawGlowHalo(ctx, fx, fy, 14 * pulse * grow, "#ffffff", cGlow, 0.86 * grow);
        const nodePulse = 0.7 + 0.3 * Math.sin(t * 2.4 + b);
        drawGlowHalo(ctx, endX, endY, 24 * nodePulse * grow, cGlow, "#ffffff", 0.82 * grow);
      }
      ctx.restore();
      return true;
    }

    default:
      return false;
    }
  } finally {
    ctx.restore();
  }
}
