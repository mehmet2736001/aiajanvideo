import { withAlpha } from "../mathUtils";
import {
  CinemaSceneInput,
  clamp01,
  drawAtmosphericDepthHaze,
  drawAtmosphericSky,
  drawColorTempGrade,
  drawDriftingDustAndSmoke,
  drawHangingLantern,
  drawHorizonRidges,
  drawScreenGlow,
  drawStarfield,
  drawThreePointLighting,
  drawVolumetricShaft,
  sceneActs,
  tracePointedArch,
} from "./cinemaPrimitives";

/**
 * Faz 1 & 2B — Derin Kozmos, Şafak Bulut Denizi, Gece Çölü, Kudüs ve Mizan Modülü
 * ===============================================================================
 * Görev #13 (v3 görsel denetim düzeltmesi): Dikey perde görünümlü eski `bg_cloud_sea`,
 * `bg_violet_twilight_cirrus` ve `bg_velvet_noir_vignette` arka planları gerçek
 * ufuklu gökyüzü, hacimsel şafak bulutları ve derin gece çölü sinemasına yükseltildi.
 */
export const KOZMOS_WORLD_IDS = new Set<string>([
  "bg_cloud_sea",
  "bg_violet_twilight_cirrus",
  "bg_velvet_noir_vignette",
  "bg_enam_falikul_isbah_dawn",
  "bg_fecr_1_ten_nights_dawn",
  "bg_milkyway",
  "bg_nebula",
  "bg_red_supergiant_nebula",
  "bg_fatiha_alemin_cosmos",
  "bg_bakara_gayb_starfield",
  "bg_polar_star_trails",
  "bg_scriptorium_parchment_desk",
  "bg_mushaf_parchment",
  "bg_ottoman_calligraphy_hall",
  "bg_library",
  "bg_warm_parchment_night",
  "bg_bakara_kitab_light_vault",
  "bg_fatiha_yevmiddin_horizon",
  "bg_sirat_mustakim_lightpath",
  "bg_nisa_nuran_mubina_radiance",
  "bg_horizon_infinity_mirror",
  "bg_mirror_salt_flats",
]);

function renderDawnCloudHorizon(input: CinemaSceneInput, mode: "cloud_sea" | "violet_dawn" | "night_void"): void {
  const { ctx, W, H, t, p, seed, speakBoost } = input;
  const acts = sceneActs(p);
  const dawnProg = mode === "night_void"
    ? clamp01(0.08 + acts.climax * 0.22)
    : clamp01(0.24 + acts.build * 0.44 + acts.climax * 0.32);
  const panX = (p - 0.5) * 32;
  const horizonY = H * 0.61;

  // 1. KATMAN: Gerçek ufuklu gökyüzü (asla dikey perde çizgisi yok)
  if (mode === "night_void") {
    drawAtmosphericSky(ctx, W, H, horizonY, "#030612", "#0b132b", "#1e223d", "#03050a");
  } else if (mode === "violet_dawn") {
    drawAtmosphericSky(ctx, W, H, horizonY, "#0b0e26", "#2a1f45", "#8a4b38", "#0a0710");
  } else {
    drawAtmosphericSky(ctx, W, H, horizonY, "#071229", "#1d2d52", "#9a562a", "#080912");
  }

  drawStarfield(ctx, W, horizonY * 0.86, t, seed + 303, mode === "night_void" ? 115 : 78, clamp01(0.92 - dawnProg * 0.45));

  // Ufukta doğan şafak güneşi / gece ayı hâlesi (fotoğrafik screen)
  drawScreenGlow(
    ctx,
    W * 0.5 + panX * 0.2,
    horizonY - 24,
    24,
    W * (mode === "night_void" ? 0.48 : 0.66 + dawnProg * 0.2),
    mode === "night_void" ? "#93c5fd" : "#fef3c7",
    mode === "night_void" ? "#3b82f6" : "#f59e0b",
    (mode === "night_void" ? 0.18 : 0.26 + dawnProg * 0.24) + speakBoost * 0.04,
    mode === "night_void" ? 0.08 : 0.12 + dawnProg * 0.1
  );

  // 2. KATMAN: Ufukta 3 Katmanlı Uzak Dağ Zirveleri
  drawHorizonRidges(
    ctx,
    W,
    H,
    horizonY + 18,
    3,
    seed + 71,
    mode === "night_void" ? "#151d36" : "#2b1d2e",
    mode === "night_void" ? "#060914" : "#0e0b16",
    panX * 0.4
  );

  // 3. KATMAN: Yatay Süzülen Hacimsel Şafak / Gece Bulut Katmanları (alttan şafak ışıklı)
  ctx.save();
  const cloudBands = mode === "night_void" ? 4 : 6;
  for (let b = 0; b < cloudBands; b++) {
    const depth = b / Math.max(1, cloudBands - 1);
    const bandY = horizonY - 120 + depth * 280;
    const speed = (b % 2 === 0 ? 1 : -1) * (10 + b * 4);
    for (let k = 0; k < 5; k++) {
      const cx = (((k * 280 + t * speed + b * 97 + panX * (0.3 + depth * 0.6)) % (W + 460)) + (W + 460)) % (W + 460) - 230;
      const rx = 185 + ((k * 43 + b * 29) % 120) + depth * 70;
      const ry = 38 + depth * 26;
      const cGrad = ctx.createRadialGradient(cx, bandY + ry * 0.35, 10, cx, bandY, rx);
      if (mode === "night_void") {
        cGrad.addColorStop(0, withAlpha("#334155", 0.24 + depth * 0.18));
        cGrad.addColorStop(0.55, withAlpha("#0f172a", 0.28 + depth * 0.2));
        cGrad.addColorStop(1, "transparent");
      } else {
        cGrad.addColorStop(0, withAlpha(b < 3 ? "#fde68a" : "#f59e0b", 0.22 + dawnProg * 0.22));
        cGrad.addColorStop(0.45, withAlpha(mode === "violet_dawn" ? "#6d3b5c" : "#4b3546", 0.34));
        cGrad.addColorStop(1, "transparent");
      }
      ctx.fillStyle = cGrad;
      ctx.save();
      ctx.translate(cx, bandY);
      ctx.scale(1, ry / rx);
      ctx.beginPath();
      ctx.arc(0, 0, rx, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
  }
  ctx.restore();

  // 4. KATMAN: Bulutların Arasından Açılan Yatay/Çapraz Şafak Işınları (night_void hariç)
  if (mode !== "night_void") {
    const rA = 0.08 + dawnProg * 0.12 + speakBoost * 0.03;
    drawVolumetricShaft(ctx, W * 0.5, horizonY - 80, 160, W * 0.22, 0, 260, "#fde68a", rA * 0.8);
    drawVolumetricShaft(ctx, W * 0.5, horizonY - 80, 180, W * 0.78, 0, 280, "#fef3c7", rA * 0.85);
  }

  drawAtmosphericDepthHaze(ctx, W, H, horizonY + 24, mode === "night_void" ? "#38bdf8" : "#f59e0b", 0.18, t, 10);
  drawThreePointLighting(ctx, W, H, {
    keyX: W * 0.5,
    keyY: horizonY - 60,
    keyColor: mode === "night_void" ? "#60a5fa" : "#fde68a",
    keyRadius: W * 0.75,
    keyAlpha: mode === "night_void" ? 0.14 : 0.2 + dawnProg * 0.12,
    fillX: W * 0.18,
    fillY: H * 0.2,
    fillColor: mode === "violet_dawn" ? "#a855f7" : "#3b82f6",
    fillRadius: W * 0.6,
    fillAlpha: 0.12,
    rimX: W * 0.5,
    rimY: H * 0.84,
    rimColor: mode === "night_void" ? "#94a3b8" : "#f59e0b",
    rimRadius: W * 0.58,
    rimAlpha: 0.12,
  });

  drawDriftingDustAndSmoke(ctx, W, H, t, seed + 307, {
    mode: "sacred_motes",
    color: mode === "night_void" ? "#93c5fd" : "#fde68a",
    secondaryColor: "#fef3c7",
    density: 0.56,
    windX: 16,
    riseSpeed: 12,
  });

  drawColorTempGrade(ctx, W, H, mode === "night_void" ? -0.32 : -0.08 + dawnProg * 0.44, 0.36);
}

/**
 * El Emeği Sinema Mekânı 08 (Görev #16):
 * Derin Kozmos, Samanyolu & Yaratılış Bulutsusu (3-Derinlik Yıldız Paralaksı, Karanlık Toz Şeridi, İyonize Bulutsu)
 * -----------------------------------------------------------------------------------------------------------------
 * %100 Hanefî fıkhı & İslâm ahlâkı: fotoğrafik "screen" harmanlama, JWST derin uzay renk derinliği,
 * 4-uçlu teleskop kırınım yıldızları ve alt ufukta ölçek veren karanlık dağ silueti.
 */
function renderDeepCosmosMilkyWay(
  input: CinemaSceneInput,
  variant: "milkyway" | "nebula" | "supergiant" | "orbits"
): void {
  const { ctx, W, H, t, p, seed, speakBoost } = input;
  const acts = sceneActs(p);
  const bloom = clamp01(0.24 + acts.build * 0.42 + acts.climax * 0.34);
  const driftX = (p - 0.5) * 44;
  const driftY = (p - 0.5) * 18;
  const isSuper = variant === "supergiant";
  const hasOrbits = variant === "orbits";

  // 1. KATMAN: Derin Uzay Boşluğu & 3 Derinlikli Paralaks Yıldız Tarlası
  drawAtmosphericSky(
    ctx,
    W,
    H,
    H * 0.86,
    "#01030a",
    isSuper ? "#140814" : "#050b1c",
    isSuper ? "#28101c" : "#0d1a34",
    "#02040a"
  );

  // 3 farklı paralaks hızında yıldız katmanları (uzak toz -> orta -> yakın kırınımlı)
  for (let layer = 0; layer < 3; layer++) {
    const par = layer === 0 ? 0.18 : layer === 1 ? 0.52 : 1.0;
    const count = layer === 0 ? 85 : layer === 1 ? 55 : 22;
    ctx.save();
    ctx.translate(driftX * par, driftY * par);
    drawStarfield(ctx, W, H * 0.88, t, seed + 800 + layer * 97, count, layer === 0 ? 0.55 : layer === 1 ? 0.78 : 0.94);
    ctx.restore();
  }

  // 2. KATMAN: Çapraz Samanyolu Kuşağı + Gerçekçi Karanlık Yıldızlararası Toz Yarığı
  ctx.save();
  ctx.translate(W * 0.5 + driftX * 0.32, H * 0.44 + driftY * 0.25);
  ctx.rotate(-0.62);
  ctx.globalCompositeOperation = "screen";

  const bandColors = isSuper
    ? ["#9f1239", "#ea580c", "#fde68a"]
    : ["#1d4ed8", "#0d9488", "#f59e0b"];

  for (let k = -4; k <= 4; k++) {
    const bx = k * 145 + Math.sin(t * 0.18 + k) * 18;
    const by = Math.sin(k * 0.9 + seed) * 58;
    const rx = 210 + ((Math.abs(k) * 41) % 90);
    const ry = 88 + ((Math.abs(k) * 23) % 44);
    const col = bandColors[Math.abs(k) % bandColors.length];
    const g = ctx.createRadialGradient(bx, by, 12, bx, by, rx);
    g.addColorStop(0, withAlpha(col, (0.16 + bloom * 0.14) * (1 - Math.abs(k) * 0.08)));
    g.addColorStop(0.55, withAlpha(bandColors[(Math.abs(k) + 1) % 3], 0.08 + bloom * 0.06));
    g.addColorStop(1, "transparent");
    ctx.fillStyle = g;
    ctx.save();
    ctx.translate(bx, by);
    ctx.scale(1, ry / rx);
    ctx.beginPath();
    ctx.arc(0, 0, rx, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  // Samanyolu çekirdeğini ikiye yaran karanlık yıldızlararası toz şeridi (gerçek astrofotoğraf dokusu)
  ctx.globalCompositeOperation = "source-over";
  const dustLane = ctx.createLinearGradient(0, -56, 0, 56);
  dustLane.addColorStop(0, "transparent");
  dustLane.addColorStop(0.42, "rgba(2, 5, 14, 0.56)");
  dustLane.addColorStop(0.58, "rgba(2, 5, 14, 0.48)");
  dustLane.addColorStop(1, "transparent");
  ctx.fillStyle = dustLane;
  ctx.fillRect(-W, -56, W * 2, 112);
  ctx.restore();

  // 3. KATMAN: İyonize Yaratılış Bulutsusu Lobları (fotoğrafik screen, neon patlamasız)
  const nebCenters: Array<[number, number, number, string, string]> = [
    [W * 0.34 + driftX * 0.45, H * 0.34, 340, isSuper ? "#fb923c" : "#38bdf8", isSuper ? "#9f1239" : "#1e3a8a"],
    [W * 0.66 + driftX * 0.55, H * 0.46, 360, isSuper ? "#fde68a" : "#34d399", isSuper ? "#ea580c" : "#0f766e"],
    [W * 0.48 + driftX * 0.4, H * 0.56, 310, "#fde68a", isSuper ? "#b91c1c" : "#6366f1"],
  ];
  for (const [nx, ny, nr, c1, c2] of nebCenters) {
    drawScreenGlow(ctx, nx, ny, 24, nr * (0.92 + bloom * 0.14), c1, c2, 0.16 + bloom * 0.1 + speakBoost * 0.03, 0.07 + bloom * 0.05);
  }

  // 4. KATMAN: Göksel Felek Yörünge Yayları (bg_fatiha_alemin_cosmos & bg_polar_star_trails)
  if (hasOrbits) {
    ctx.save();
    const ox = W * 0.5 + driftX * 0.2;
    const oy = H * 0.42;
    for (let o = 1; o <= 6; o++) {
      const r = 95 + o * 78;
      const startA = t * (0.08 + o * 0.015) * (o % 2 === 0 ? 1 : -1) + o;
      ctx.strokeStyle = withAlpha(o % 2 === 0 ? "#fde68a" : "#93c5fd", 0.1 + (1 - o / 8) * 0.14);
      ctx.lineWidth = o === 2 ? 1.6 : 1.05;
      ctx.beginPath();
      ctx.arc(ox, oy, r, startA, startA + Math.PI * 1.35);
      ctx.stroke();
      // Yörünge üstünde süzülen minik ışık cismi
      const px = ox + Math.cos(startA + Math.PI * 1.35) * r;
      const py = oy + Math.sin(startA + Math.PI * 1.35) * r;
      ctx.fillStyle = "#fef3c7";
      ctx.beginPath();
      ctx.arc(px, py, 2.6, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  // 5. KATMAN: 7 Yakın Plan 4-Uçlu Teleskop Kırınım Yıldızı + 2 Kayan Şahap İzi
  ctx.save();
  for (let s = 0; s < 7; s++) {
    const sx = (((s * 173 + seed * 19) % 860) + 110) + driftX * 0.85;
    const sy = (((s * 211 + seed * 11) % 1120) + 140) + driftY * 0.85;
    const tw = 0.72 + 0.28 * Math.sin(t * (2.2 + s * 0.4) + s * 1.7);
    const spLen = (14 + (s % 3) * 8) * tw;
    const starCol = s % 3 === 0 ? "#fef3c7" : "#e0f2fe";
    drawScreenGlow(ctx, sx, sy, 2, spLen * 2.1, starCol, "#60a5fa", 0.28 * tw, 0.08 * tw);
    ctx.strokeStyle = withAlpha(starCol, 0.72 * tw);
    ctx.lineWidth = 1.25;
    ctx.beginPath();
    ctx.moveTo(sx - spLen, sy);
    ctx.lineTo(sx + spLen, sy);
    ctx.moveTo(sx, sy - spLen);
    ctx.lineTo(sx, sy + spLen);
    ctx.stroke();
  }

  // Kayan 2 zarif yıldız (şahap)
  for (let m = 0; m < 2; m++) {
    const mCycle = (p * 1.65 + m * 0.55) % 1;
    if (mCycle < 0.32) {
      const u = mCycle / 0.32;
      const mx = W * (0.78 - m * 0.22) - u * 420;
      const my = H * (0.14 + m * 0.16) + u * 230;
      const tailG = ctx.createLinearGradient(mx, my, mx + 120, my - 65);
      tailG.addColorStop(0, withAlpha("#fef3c7", Math.sin(u * Math.PI) * 0.82));
      tailG.addColorStop(1, "transparent");
      ctx.strokeStyle = tailG;
      ctx.lineWidth = 2.1;
      ctx.beginPath();
      ctx.moveTo(mx, my);
      ctx.lineTo(mx + 120, my - 65);
      ctx.stroke();
    }
  }
  ctx.restore();

  // 6. KATMAN: En Alt Ufukta Ölçek Veren Karanlık Yeryüzü Dağ Sırtı + 3-Nokta Kozmik Işık
  drawHorizonRidges(ctx, W, H, H * 0.915, 2, seed + 888, "#0c1326", "#02040a", driftX * 0.5);
  drawThreePointLighting(ctx, W, H, {
    keyX: W * 0.55,
    keyY: H * 0.38,
    keyColor: isSuper ? "#fb923c" : "#60a5fa",
    keyRadius: W * 0.78,
    keyAlpha: 0.14 + bloom * 0.08,
    fillX: W * 0.25,
    fillY: H * 0.62,
    fillColor: isSuper ? "#be123c" : "#10b981",
    fillRadius: W * 0.6,
    fillAlpha: 0.1,
    rimX: W * 0.5,
    rimY: H * 0.88,
    rimColor: "#fde68a",
    rimRadius: W * 0.52,
    rimAlpha: 0.08,
  });

  drawColorTempGrade(ctx, W, H, isSuper ? 0.16 : -0.26 + bloom * 0.18, 0.38);
}

/**
 * El Emeği Sinema Mekânı 10 (Görev #18):
 * Kadim Hat & İlim Masası (Maun Rahle, Mürekkep Hokkası, Kamış Kalem, Mum Işığında Tezhipli Sahifeler)
 * -----------------------------------------------------------------------------------------------------
 * %100 Hanefî fıkhı & İslâm ahlâkı: sıfır el, insan veya canlı figürü; yalnızca Rembrandt sıcak-soğuk
 * kontrastlı hat çalışma odası, kemerli gece penceresi, kitap rafları, açılan tezhipli sahifeler ve şamdan.
 */
function renderCalligraphyScholarDesk(input: CinemaSceneInput, isVaultVariant: boolean): void {
  const { ctx, W, H, t, p, seed, speakBoost } = input;
  const acts = sceneActs(p);
  const unfold = clamp01(0.35 + acts.opening * 0.35 + acts.build * 0.3);
  const panX = (p - 0.5) * 18;
  const cx = W * 0.5 + panX * 0.28;
  const deskY = H * 0.635;

  // 1. KATMAN: Maun-Sedir Çalışma Odası Duvarı, Kemerli Gece Penceresi & Kadim Kitap Rafları
  drawAtmosphericSky(ctx, W, H, deskY, "#0c0706", "#1a100c", "#261710", "#090504");

  // Üst sol kemerli çalışma penceresi (dışarıda sakin yıldızlı lacivert gece — sıcak-soğuk renk kontrastı)
  const winX = W * 0.24 + panX * 0.2;
  const winBaseY = H * 0.44;
  ctx.save();
  tracePointedArch(ctx, winX, winBaseY, 178, 300);
  const nightG = ctx.createLinearGradient(winX, winBaseY - 300, winX, winBaseY);
  nightG.addColorStop(0, "#050b1c");
  nightG.addColorStop(0.65, "#0f2042");
  nightG.addColorStop(1, "#1e3a5f");
  ctx.fillStyle = nightG;
  ctx.fill();
  ctx.clip();
  drawStarfield(ctx, W * 0.48, winBaseY, t, seed + 181, 32, 0.85);
  // Pencere revzen kafes çizgileri
  ctx.strokeStyle = "rgba(18, 11, 8, 0.72)";
  ctx.lineWidth = 3;
  for (let gx = -60; gx <= 60; gx += 40) {
    ctx.beginPath();
    ctx.moveTo(winX + gx, winBaseY - 300);
    ctx.lineTo(winX + gx, winBaseY);
    ctx.stroke();
  }
  for (let gy = winBaseY - 240; gy < winBaseY; gy += 55) {
    ctx.beginPath();
    ctx.moveTo(winX - 95, gy);
    ctx.lineTo(winX + 95, gy);
    ctx.stroke();
  }
  ctx.restore();
  ctx.save();
  tracePointedArch(ctx, winX, winBaseY, 178, 300);
  ctx.strokeStyle = withAlpha("#d4af37", 0.36);
  ctx.lineWidth = 3;
  ctx.stroke();
  ctx.restore();

  // Sağ ve orta-arka ahşap kütüphane rafları (deri ciltli klasik eserler & altın sırt yaldızları)
  ctx.save();
  const shelfX = W * 0.56 + panX * 0.22;
  const shelfW = W * 0.4;
  for (let row = 0; row < 4; row++) {
    const sy = H * 0.17 + row * 124;
    ctx.fillStyle = "#160d09";
    ctx.fillRect(shelfX, sy, shelfW, 12);
    ctx.strokeStyle = withAlpha("#d4af37", 0.24);
    ctx.lineWidth = 1.2;
    ctx.strokeRect(shelfX, sy, shelfW, 12);
    for (let b = 0; b < 11; b++) {
      const bx = shelfX + 12 + b * 36;
      const bh = 62 + ((b * 17 + row * 13 + seed) % 34);
      const bw = 26 + ((b + row) % 2) * 4;
      ctx.fillStyle = b % 3 === 0 ? "#2e1612" : b % 3 === 1 ? "#15212e" : "#1f2418";
      ctx.fillRect(bx, sy - bh, bw, bh);
      // Cilt sırtı altın tezhip çizgisi
      ctx.fillStyle = withAlpha("#d4af37", 0.35);
      ctx.fillRect(bx + 3, sy - bh + 12, bw - 6, 2.2);
      ctx.fillRect(bx + 3, sy - 16, bw - 6, 2.2);
    }
  }
  ctx.restore();

  // 2. KATMAN: Pencereden Süzülen Serin Ay Huzmesi + Üst Sağdan Sarkan Delikli Pirinç Kandil
  drawVolumetricShaft(ctx, winX + 10, winBaseY - 220, 120, W * 0.62, deskY + 140, 320, "#93c5fd", 0.08);
  if (isVaultVariant) {
    drawVolumetricShaft(ctx, cx, 0, 150, cx, deskY + 160, 380, "#fef3c7", 0.14 + speakBoost * 0.04);
  }
  drawHangingLantern(ctx, W * 0.78 + panX * 0.35, H * 0.02, 165, 0.88, t, 1.8, "#fde68a");

  // 3. KATMAN: Cilalı Maun Çalışma Masası Yüzeyi + Sıcak Mum Yansıması
  ctx.save();
  const deskG = ctx.createLinearGradient(0, deskY, 0, H);
  deskG.addColorStop(0, "#2b1911");
  deskG.addColorStop(0.28, "#1c100b");
  deskG.addColorStop(1, "#090504");
  ctx.fillStyle = deskG;
  ctx.fillRect(0, deskY, W, H - deskY);
  // Masa üst kenar cilası
  ctx.strokeStyle = withAlpha("#f59e0b", 0.32);
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  ctx.moveTo(0, deskY + 1);
  ctx.lineTo(W, deskY + 1);
  ctx.stroke();

  // Ahşap masa damarları
  for (let g = 1; g <= 7; g++) {
    const gy = deskY + g * 88;
    ctx.strokeStyle = withAlpha("#d97706", 0.05);
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(0, gy);
    ctx.quadraticCurveTo(W * 0.5, gy + (g % 2 === 0 ? 12 : -10), W, gy);
    ctx.stroke();
  }
  ctx.restore();

  // 4. KATMAN: Merkez Oymalı Maun Rahle & Mum Işığında Açılan Tezhipli Sahifeler (Mushaf / Hat)
  ctx.save();
  const rahleX = cx;
  const rahleY = deskY + 76;

  // Rahle alt çapraz oymalı ayakları
  ctx.fillStyle = "#170c07";
  ctx.strokeStyle = withAlpha("#d4af37", 0.38);
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(rahleX - 185, rahleY + 75);
  ctx.lineTo(rahleX - 130, rahleY - 10);
  ctx.lineTo(rahleX + 130, rahleY - 10);
  ctx.lineTo(rahleX + 185, rahleY + 75);
  ctx.lineTo(rahleX + 135, rahleY + 75);
  ctx.lineTo(rahleX, rahleY + 26);
  ctx.lineTo(rahleX - 135, rahleY + 75);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Açılan çift tezhipli aharlı parşömen sahifesi (unfold ile nazikçe açılır)
  const pageSpan = 195 + unfold * 32;
  const pageH = 148;
  const pageTopY = rahleY - 122;

  // Sol sahife
  const pLeftG = ctx.createLinearGradient(rahleX - pageSpan, pageTopY, rahleX, pageTopY + pageH);
  pLeftG.addColorStop(0, "#ebd3a3");
  pLeftG.addColorStop(0.75, "#d7b67c");
  pLeftG.addColorStop(1, "#9c7b48");
  ctx.fillStyle = pLeftG;
  ctx.beginPath();
  ctx.moveTo(rahleX, pageTopY + 18);
  ctx.quadraticCurveTo(rahleX - pageSpan * 0.52, pageTopY - 14, rahleX - pageSpan, pageTopY + 12);
  ctx.lineTo(rahleX - pageSpan - 16, pageTopY + pageH);
  ctx.quadraticCurveTo(rahleX - pageSpan * 0.5, pageTopY + pageH - 18, rahleX, pageTopY + pageH + 8);
  ctx.closePath();
  ctx.fill();

  // Sağ sahife (mum ışığına bakan daha sıcak yaldızlı sayfa)
  const pRightG = ctx.createLinearGradient(rahleX, pageTopY, rahleX + pageSpan, pageTopY + pageH);
  pRightG.addColorStop(0, "#a88752");
  pRightG.addColorStop(0.25, "#e6cb95");
  pRightG.addColorStop(1, "#f7e5be");
  ctx.fillStyle = pRightG;
  ctx.beginPath();
  ctx.moveTo(rahleX, pageTopY + 18);
  ctx.quadraticCurveTo(rahleX + pageSpan * 0.52, pageTopY - 14, rahleX + pageSpan, pageTopY + 12);
  ctx.lineTo(rahleX + pageSpan + 16, pageTopY + pageH);
  ctx.quadraticCurveTo(rahleX + pageSpan * 0.5, pageTopY + pageH - 18, rahleX, pageTopY + pageH + 8);
  ctx.closePath();
  ctx.fill();

  // Altın & Lapis Tezhip Cetvel Çerçeveleri + Zarif Soyut Hat Satırları (her iki sahifede)
  for (const side of [-1, 1]) {
    const bx = rahleX + side * (pageSpan * 0.5);
    const bw = pageSpan * 0.72;
    const bh = pageH * 0.68;
    const by = pageTopY + 26;
    ctx.strokeStyle = "#b45309";
    ctx.lineWidth = 2.2;
    ctx.strokeRect(bx - bw * 0.5, by, bw, bh);
    ctx.strokeStyle = "#1e3a8a";
    ctx.lineWidth = 1.2;
    ctx.strokeRect(bx - bw * 0.5 + 5, by + 5, bw - 10, bh - 10);

    // İnce akıcı mürekkep satır çizgileri (soyut hat dokusu)
    ctx.strokeStyle = "rgba(42, 24, 14, 0.52)";
    ctx.lineWidth = 1.8;
    for (let ln = 0; ln < 5; ln++) {
      const ly = by + 18 + ln * 16;
      ctx.beginPath();
      ctx.moveTo(bx - bw * 0.36, ly);
      ctx.quadraticCurveTo(bx, ly + (ln % 2 === 0 ? -3 : 3), bx + bw * 0.36, ly);
      ctx.stroke();
    }
  }
  ctx.restore();

  // 5. KATMAN: Sol Pirinç Şamdan & Titreyen Balmumu Alevi + Sağ Mürekkep Hokkası & Kamış Kalem
  const candleX = cx - 295;
  const candleBaseY = deskY + 108;
  const flk = 0.86 + 0.14 * Math.sin(t * 7.2 + 0.8);

  ctx.save();
  // Pirinç şamdan gövdesi
  const brassG = ctx.createLinearGradient(candleX - 24, candleBaseY - 120, candleX + 24, candleBaseY);
  brassG.addColorStop(0, "#fde68a");
  brassG.addColorStop(0.45, "#b45309");
  brassG.addColorStop(1, "#451a03");
  ctx.fillStyle = brassG;
  ctx.beginPath();
  ctx.ellipse(candleX, candleBaseY, 44, 14, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillRect(candleX - 9, candleBaseY - 82, 18, 82);
  ctx.beginPath();
  ctx.ellipse(candleX, candleBaseY - 82, 24, 8, 0, 0, Math.PI * 2);
  ctx.fill();
  // Fildişi balmumu gövdesi
  ctx.fillStyle = "#f5e6c8";
  ctx.fillRect(candleX - 12, candleBaseY - 168, 24, 86);
  // Titreyen damla alev + sıcak ışık hâlesi (screen)
  const flameY = candleBaseY - 186;
  drawScreenGlow(ctx, candleX, flameY, 8, 235 * flk, "#fef3c7", "#f59e0b", 0.42 * flk + speakBoost * 0.05, 0.16 * flk);
  const flG = ctx.createRadialGradient(candleX, flameY + 6, 2, candleX, flameY, 22);
  flG.addColorStop(0, "#ffffff");
  flG.addColorStop(0.45, "#fde047");
  flG.addColorStop(1, "rgba(234, 88, 12, 0)");
  ctx.fillStyle = flG;
  ctx.beginPath();
  ctx.ellipse(candleX + Math.sin(t * 9) * 1.5, flameY, 9 * flk, 22 * flk, 0, 0, Math.PI * 2);
  ctx.fill();

  // Sağda pirinç mürekkep hokkası (hokka) & çapraz yaslanmış kamış kalem
  const inkX = cx + 285;
  const inkY = deskY + 98;
  ctx.fillStyle = "#1c130d";
  ctx.beginPath();
  ctx.ellipse(inkX, inkY + 12, 38, 12, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = brassG;
  ctx.fillRect(inkX - 24, inkY - 26, 48, 38);
  ctx.fillStyle = "#060609";
  ctx.beginPath();
  ctx.ellipse(inkX, inkY - 26, 20, 7, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = withAlpha("#fde68a", 0.6);
  ctx.lineWidth = 1.6;
  ctx.stroke();

  // Kamış kalem (diyagonal duran klasik hat kamışı)
  ctx.strokeStyle = "#b45309";
  ctx.lineWidth = 5.5;
  ctx.beginPath();
  ctx.moveTo(inkX - 8, inkY - 24);
  ctx.lineTo(inkX + 86, inkY - 118);
  ctx.stroke();
  ctx.strokeStyle = "#fde68a";
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.moveTo(inkX - 6, inkY - 26);
  ctx.lineTo(inkX + 84, inkY - 120);
  ctx.stroke();
  ctx.restore();

  // 6. KATMAN: 3-Nokta Chiaroscuro Sinema Işığı + İnce Buhur/Mum Dumanı & Altın Tozlar
  drawThreePointLighting(ctx, W, H, {
    keyX: candleX + 40,
    keyY: flameY,
    keyColor: "#fde68a",
    keyRadius: W * 0.72,
    keyAlpha: 0.22 * flk,
    fillX: winX,
    fillY: winBaseY - 120,
    fillColor: "#60a5fa",
    fillRadius: W * 0.56,
    fillAlpha: 0.14,
    rimX: rahleX,
    rimY: pageTopY,
    rimColor: "#fef3c7",
    rimRadius: W * 0.45,
    rimAlpha: 0.16,
  });

  drawDriftingDustAndSmoke(ctx, W, H, t, seed + 185, {
    mode: "incense_smoke",
    color: "#fde68a",
    secondaryColor: "#fef3c7",
    density: 0.52,
    windX: 8,
    riseSpeed: 22,
    originX: candleX,
    originY: flameY - 16,
  });

  drawColorTempGrade(ctx, W, H, 0.34, 0.42);
}

/**
 * El Emeği Sinema Mekânı 12 (Görev #20 — Faz 2B Final Mekânı):
 * Mizan & Hesap Ufku / Sırat-ı Müstakîm & Sonsuzluk Aynası
 * -----------------------------------------------------------------------------------------
 * %100 Hanefî fıkhı & İslâm ahlâkı: sıfır melek/insan figürü; ortadan ikiye açılan dramatik
 * bulut yarılması, mutlak dengeye oturan ince göksel mizan hattı (veya dosdoğru nur yolu),
 * sonsuzluk su aynası yansıması ve sekînet şafağı.
 */
function renderMizanHorizon(
  input: CinemaSceneInput,
  variant: "mizan" | "sirat_path" | "infinity_mirror"
): void {
  const { ctx, W, H, t, p, seed, speakBoost } = input;
  const acts = sceneActs(p);
  const partProg = clamp01(0.18 + acts.build * 0.48 + acts.climax * 0.34);
  const cx = W * 0.5;
  const horizonY = H * 0.565;

  // 1. KATMAN: Derin Çivit Gök -> Ortadan Yarılan Altın-Fildişi Ebediyet Şafağı
  drawAtmosphericSky(ctx, W, H, horizonY, "#040817", "#0f1d3b", "#6e4e2d", "#03060f");
  drawStarfield(ctx, W, horizonY * 0.82, t, seed + 204, 86, clamp01(0.84 - partProg * 0.38));

  // Ufuk merkezinde bulutların yarılmasıyla açılan sekînet şafağı hâlesi (fotoğrafik screen)
  drawScreenGlow(
    ctx,
    cx,
    horizonY - 26,
    24,
    W * (0.52 + partProg * 0.24),
    "#fef3c7",
    "#f59e0b",
    0.22 + partProg * 0.2 + speakBoost * 0.04,
    0.09 + partProg * 0.1
  );

  // 2. KATMAN: İki Yana Açılan Dramatik Bulut Yarılması (Parting Storm Clouds)
  ctx.save();
  const partGap = 110 + partProg * 215;
  for (const side of [-1, 1]) {
    for (let c = 0; c < 5; c++) {
      const bx = cx + side * (partGap + c * 95) + Math.sin(t * 0.28 + c) * 14;
      const by = H * (0.12 + c * 0.092);
      const rx = 210 + c * 32;
      const ry = 58 + c * 10;
      const cg = ctx.createRadialGradient(bx - side * 55, by + 18, 10, bx, by, rx);
      cg.addColorStop(0, withAlpha("#fde68a", 0.14 + partProg * 0.14));
      cg.addColorStop(0.38, withAlpha("#1e293b", 0.56));
      cg.addColorStop(1, "transparent");
      ctx.fillStyle = cg;
      ctx.save();
      ctx.translate(bx, by);
      ctx.scale(1, ry / rx);
      ctx.beginPath();
      ctx.arc(0, 0, rx, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
  }
  ctx.restore();

  // 3. KATMAN: Göksel Adalet Mizanı (mizan) veya Dosdoğru Nur Sütunları (sirat/mirror)
  ctx.save();
  if (variant === "mizan") {
    // İnce anıtsal göksel denge sütunu ve mutlak dengeye oturan zarif mizan kolu
    const pivotY = H * 0.305;
    const armHalf = 225;
    const tilt = (1 - acts.climax) * 0.13 * Math.cos(p * Math.PI * 1.4);

    // Merkez dikey adalet nur sütunu
    const colG = ctx.createLinearGradient(cx, H * 0.12, cx, horizonY);
    colG.addColorStop(0, "transparent");
    colG.addColorStop(0.35, withAlpha("#fde68a", 0.42));
    colG.addColorStop(1, withAlpha("#f59e0b", 0.18));
    ctx.strokeStyle = colG;
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    ctx.moveTo(cx, H * 0.14);
    ctx.lineTo(cx, horizonY);
    ctx.stroke();

    // Denge kolu + iki yanda asılı ışık kefeleri (saf geometrik hat)
    ctx.save();
    ctx.translate(cx, pivotY);
    ctx.rotate(tilt);
    ctx.strokeStyle = withAlpha("#fef08a", 0.68);
    ctx.lineWidth = 2.4;
    ctx.beginPath();
    ctx.moveTo(-armHalf, 0);
    ctx.lineTo(armHalf, 0);
    ctx.stroke();
    // Merkez yıldız eksen halkası
    ctx.fillStyle = "#fef3c7";
    ctx.beginPath();
    ctx.arc(0, 0, 7, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    for (const side of [-1, 1]) {
      const ax = cx + Math.cos(tilt) * (side * armHalf);
      const ay = pivotY + Math.sin(tilt) * (side * armHalf);
      const panY = ay + 108;
      // İnce altın askı ipleri
      ctx.strokeStyle = withAlpha("#fde68a", 0.38);
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(ax - 38, panY);
      ctx.moveTo(ax, ay);
      ctx.lineTo(ax + 38, panY);
      ctx.stroke();
      // Işık kefesi yayı
      ctx.strokeStyle = withAlpha("#fef08a", 0.65);
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.arc(ax, panY - 6, 42, 0.18, Math.PI - 0.18);
      ctx.stroke();
      drawScreenGlow(ctx, ax, panY + 6, 4, 68, "#fef3c7", "#f59e0b", 0.24 + partProg * 0.12, 0.09);
    }
  } else {
    // Simetrik ince göksel nur sütunları (Sırat & Sonsuzluk Aynası)
    for (const offset of [-260, -130, 130, 260]) {
      const lx = cx + offset;
      const pGrad = ctx.createLinearGradient(lx, H * 0.1, lx, horizonY);
      pGrad.addColorStop(0, "transparent");
      pGrad.addColorStop(0.6, withAlpha("#fde68a", 0.14));
      pGrad.addColorStop(1, "transparent");
      ctx.strokeStyle = pGrad;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(lx, H * 0.12);
      ctx.lineTo(lx, horizonY);
      ctx.stroke();
    }
  }
  ctx.restore();

  drawAtmosphericDepthHaze(ctx, W, H, horizonY, "#fde68a", 0.18 + partProg * 0.1, t, 8);

  // 4. KATMAN: Kusursuz Sonsuzluk Su Aynası & Dosdoğru Altın Nur Yolu (y = horizonY..H)
  ctx.save();
  const mirrorG = ctx.createLinearGradient(0, horizonY, 0, H);
  mirrorG.addColorStop(0, "#2b2530");
  mirrorG.addColorStop(0.22, "#101a30");
  mirrorG.addColorStop(0.65, "#070e1f");
  mirrorG.addColorStop(1, "#02050c");
  ctx.fillStyle = mirrorG;
  ctx.fillRect(0, horizonY, W, H - horizonY);

  // Ufuk çizgisinde kusursuz su aynası altın şeridi
  ctx.strokeStyle = withAlpha("#fef3c7", 0.42 + partProg * 0.28);
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(0, horizonY);
  ctx.lineTo(W, horizonY);
  ctx.stroke();

  // Dosdoğru uzanan ışık yolu / ayna yansıması (Sırat-ı Müstakîm & Sonsuzluk Aynası)
  ctx.globalCompositeOperation = "screen";
  const pathWTop = variant === "sirat_path" ? 34 : 68;
  const pathWBot = variant === "sirat_path" ? 210 : 340;
  const pathG = ctx.createLinearGradient(cx, horizonY, cx, H);
  pathG.addColorStop(0, withAlpha("#fef3c7", 0.28 + partProg * 0.2));
  pathG.addColorStop(0.48, withAlpha("#f59e0b", 0.12 + partProg * 0.1));
  pathG.addColorStop(1, "transparent");
  ctx.fillStyle = pathG;
  ctx.beginPath();
  ctx.moveTo(cx - pathWTop, horizonY);
  ctx.lineTo(cx + pathWTop, horizonY);
  ctx.lineTo(cx + pathWBot, H);
  ctx.lineTo(cx - pathWBot, H);
  ctx.closePath();
  ctx.fill();

  // Su aynasında yatay perspektif parıltı şeritleri
  for (let r = 1; r <= 12; r++) {
    const u = Math.pow(r / 12, 1.8);
    const ry = horizonY + 12 + u * (H - horizonY - 24);
    const rw = (pathWTop + u * (pathWBot - pathWTop)) * (0.75 + 0.25 * Math.sin(t * 2.1 + r));
    ctx.strokeStyle = withAlpha("#fef3c7", (0.08 + (1 - u) * 0.18) * (0.7 + partProg * 0.3));
    ctx.lineWidth = 1 + u * 1.8;
    ctx.beginPath();
    ctx.moveTo(cx - rw, ry);
    ctx.lineTo(cx + rw, ry);
    ctx.stroke();
  }
  ctx.restore();

  // 5. KATMAN: Bulut Yarığından İnen 3 Simetrik Sekînet Huzmesi
  const rayA = 0.08 + partProg * 0.11 + speakBoost * 0.03;
  drawVolumetricShaft(ctx, cx, 0, 150, cx, H * 0.94, 340, "#fef3c7", rayA);
  drawVolumetricShaft(ctx, cx - 90, 0, 110, cx - 220, H * 0.9, 240, "#fde68a", rayA * 0.68);
  drawVolumetricShaft(ctx, cx + 90, 0, 110, cx + 220, H * 0.9, 240, "#fde68a", rayA * 0.68);

  // 6. KATMAN: 3-Nokta Simetrik Işık + Yükselen Altın Zerreler + Renk Derecelendirmesi
  drawThreePointLighting(ctx, W, H, {
    keyX: cx,
    keyY: horizonY - 40,
    keyColor: "#fef3c7",
    keyRadius: W * 0.74,
    keyAlpha: 0.15 + partProg * 0.12,
    fillX: W * 0.18,
    fillY: H * 0.22,
    fillColor: "#60a5fa",
    fillRadius: W * 0.6,
    fillAlpha: 0.12,
    rimX: cx,
    rimY: H * 0.84,
    rimColor: "#f59e0b",
    rimRadius: W * 0.56,
    rimAlpha: 0.12,
  });

  drawDriftingDustAndSmoke(ctx, W, H, t, seed + 205, {
    mode: "sacred_motes",
    color: "#fde68a",
    secondaryColor: "#bae6fd",
    density: 0.58,
    windX: 6,
    riseSpeed: 18,
  });

  drawColorTempGrade(ctx, W, H, -0.14 + partProg * 0.42, 0.34);
}

export function renderKozmosWorld(bgId: string, input: CinemaSceneInput): boolean {
  if (!KOZMOS_WORLD_IDS.has(bgId)) {
    return false;
  }
  if (bgId === "bg_velvet_noir_vignette") {
    renderDawnCloudHorizon(input, "night_void");
    return true;
  }
  if (bgId === "bg_violet_twilight_cirrus") {
    renderDawnCloudHorizon(input, "violet_dawn");
    return true;
  }
  if (bgId === "bg_cloud_sea" || bgId === "bg_enam_falikul_isbah_dawn" || bgId === "bg_fecr_1_ten_nights_dawn") {
    renderDawnCloudHorizon(input, "cloud_sea");
    return true;
  }
  if (bgId === "bg_red_supergiant_nebula") {
    renderDeepCosmosMilkyWay(input, "supergiant");
    return true;
  }
  if (bgId === "bg_fatiha_alemin_cosmos" || bgId === "bg_polar_star_trails") {
    renderDeepCosmosMilkyWay(input, "orbits");
    return true;
  }
  if (bgId === "bg_nebula") {
    renderDeepCosmosMilkyWay(input, "nebula");
    return true;
  }
  if (
    bgId === "bg_scriptorium_parchment_desk" ||
    bgId === "bg_mushaf_parchment" ||
    bgId === "bg_ottoman_calligraphy_hall" ||
    bgId === "bg_library" ||
    bgId === "bg_warm_parchment_night"
  ) {
    renderCalligraphyScholarDesk(input, false);
    return true;
  }
  if (bgId === "bg_bakara_kitab_light_vault") {
    renderCalligraphyScholarDesk(input, true);
    return true;
  }
  if (bgId === "bg_fatiha_yevmiddin_horizon") {
    renderMizanHorizon(input, "mizan");
    return true;
  }
  if (bgId === "bg_sirat_mustakim_lightpath") {
    renderMizanHorizon(input, "sirat_path");
    return true;
  }
  if (bgId === "bg_nisa_nuran_mubina_radiance" || bgId === "bg_horizon_infinity_mirror" || bgId === "bg_mirror_salt_flats") {
    renderMizanHorizon(input, "infinity_mirror");
    return true;
  }
  renderDeepCosmosMilkyWay(input, "milkyway");
  return true;
}
