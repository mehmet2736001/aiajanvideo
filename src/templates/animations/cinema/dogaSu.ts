import { withAlpha } from "../mathUtils";
import {
  CinemaSceneInput,
  clamp01,
  drawAtmosphericDepthHaze,
  drawAtmosphericSky,
  drawColorTempGrade,
  drawDriftingDustAndSmoke,
  drawForegroundFramingSilhouette,
  drawScreenGlow,
  drawStarfield,
  drawThreePointLighting,
  drawVolumetricShaft,
  sceneActs,
} from "./cinemaPrimitives";

/**
 * Faz 2B — Doğa, Hicret Çölü/Sevr, Fırtınalı Deniz ve Cennet Vadisi Modülü
 * ========================================================================
 * %100 Hanefî fıkhı & İslâm ahlâkı: sıfır insan, hayvan veya canlı figürü.
 * Tüm sahneler fotoğrafik "screen" ışık, 3-nokta aydınlatma ve 4-perdeli akışla çizilir.
 */
export const DOGA_SU_WORLD_IDS = new Set<string>([
  "bg_desert_dunes",
  "bg_desert_camp",
  "bg_sandstorm_golden_dunes",
  "bg_canyon_stars",
  "bg_stormy_sea_lighthouse",
  "bg_coastal_lighthouse",
  "bg_ocean_moon",
  "bg_nur_40_abyss_stacked_waves",
  "bg_hud_noah_ark_cudi_dawn",
  "bg_fatiha_rahmet_valley",
  "bg_sunrise_valley",
  "bg_olive_grove_dawn",
  "bg_forest_cypress",
  "bg_oasis_palm_starlight",
  "bg_bamboo_zen_stream",
]);

/**
 * El Emeği Sinema Mekânı 06 (Görev #14):
 * Hicret Çölü & Sevr Mağarası Sekîneti (Ay Işıklı Kum Tepeleri, Figürsüz Kervan Fener İzi)
 * -----------------------------------------------------------------------------------------
 * - 1. Katman: Gece çöl göğü, 100 yıldızlı Hicaz semâsı ve geniş kırılma hâleli dolunay/hilâl
 * - 2. Katman: Uzak Cebel-i Sevr kayalık silueti + çift-tonlu ay ışığı/gölge ayrımlı 5 S-kıvrımlı kumul
 * - 3. Katman: Vadi boyunca uzanan figürsüz 5 sıcak fener izi (veya Sevr kanyon geçidi sekînet huzmesi)
 * - 4. Katman: Çapraz ay ışığı / sekînet hüzmeleri, savrulan rüzgâr kumu ve 3-nokta sinema ışığı
 */
function renderHicretDesertSevr(
  input: CinemaSceneInput,
  variant: "moon_dunes" | "camp_lanterns" | "golden_storm" | "sevr_canyon"
): void {
  const { ctx, W, H, t, p, seed, speakBoost } = input;
  const acts = sceneActs(p);
  const sekinetProg = clamp01(0.18 + acts.build * 0.48 + acts.climax * 0.34);
  const driftX = (p - 0.5) * 32;
  const isGold = variant === "golden_storm";
  const isCanyon = variant === "sevr_canyon";
  const horizonY = H * (isCanyon ? 0.58 : 0.54);

  // 1. KATMAN: Hicaz Gece Çölü / Altın Kum Şafağı Gökyüzü + Yıldızlar + Ay Hâlesi
  if (isGold) {
    drawAtmosphericSky(ctx, W, H, horizonY, "#120d18", "#3b231d", "#9a5929", "#140b08");
  } else {
    drawAtmosphericSky(ctx, W, H, horizonY, "#030614", "#0c1836", "#232a46", "#05070f");
  }
  drawStarfield(ctx, W, horizonY * 0.9, t, seed + 940, isGold ? 48 : 108, isGold ? 0.42 : 0.88);

  // Üst sağ gökte geniş puslu hâleli ay / kutup rehber ışığı
  const moonX = W * (isCanyon ? 0.5 : 0.71) + driftX * 0.14;
  const moonY = H * (isCanyon ? 0.24 : 0.21);
  drawScreenGlow(
    ctx,
    moonX,
    moonY,
    18,
    W * (isGold ? 0.56 : 0.44 + sekinetProg * 0.14),
    isGold ? "#fef3c7" : "#e0f2fe",
    isGold ? "#f59e0b" : "#60a5fa",
    0.26 + sekinetProg * 0.14 + speakBoost * 0.04,
    0.1 + sekinetProg * 0.06
  );
  ctx.save();
  ctx.fillStyle = withAlpha(isGold ? "#fef3c7" : "#f1f5f9", 0.88);
  ctx.beginPath();
  ctx.arc(moonX, moonY, isGold ? 28 : 22, 0, Math.PI * 2);
  ctx.fill();
  if (!isGold) {
    // İnce sekînet ay dokusu (yumuşak gölge)
    ctx.fillStyle = "rgba(148, 163, 184, 0.22)";
    ctx.beginPath();
    ctx.arc(moonX - 5, moonY - 3, 7, 0, Math.PI * 2);
    ctx.arc(moonX + 6, moonY + 5, 5, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();

  // 2. KATMAN: Uzak Cebel-i Sevr Kayalık Zirvesi (sol ufukta ay ışığı kenar konturlu)
  ctx.save();
  const sevrX = W * 0.26 + driftX * 0.24;
  const sevrBase = horizonY + 32;
  ctx.beginPath();
  ctx.moveTo(sevrX - 310, sevrBase);
  ctx.lineTo(sevrX - 155, sevrBase - 115);
  ctx.lineTo(sevrX - 55, sevrBase - 178);
  ctx.lineTo(sevrX + 24, sevrBase - 165);
  ctx.lineTo(sevrX + 130, sevrBase - 92);
  ctx.lineTo(sevrX + 290, sevrBase);
  ctx.closePath();
  const sevrG = ctx.createLinearGradient(sevrX - 80, sevrBase - 178, sevrX + 120, sevrBase);
  sevrG.addColorStop(0, isGold ? "#3b231b" : "#18223d");
  sevrG.addColorStop(1, isGold ? "#140b09" : "#070b17");
  ctx.fillStyle = sevrG;
  ctx.fill();
  // Sevr zirvesine vuran gümüş-altın kenar ışığı
  ctx.strokeStyle = withAlpha(isGold ? "#fde68a" : "#bae6fd", 0.28 + sekinetProg * 0.2);
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  ctx.moveTo(sevrX - 55, sevrBase - 178);
  ctx.lineTo(sevrX + 24, sevrBase - 165);
  ctx.lineTo(sevrX + 130, sevrBase - 92);
  ctx.stroke();
  ctx.restore();

  drawAtmosphericDepthHaze(ctx, W, H, horizonY + 8, isGold ? "#f59e0b" : "#60a5fa", 0.18 + sekinetProg * 0.08, t, 14);

  // 3. KATMAN: 5 Katmanlı Çift-Tonlu Ay Işıklı / Altın Hicaz Kum Tepeleri (S-kıvrımlı sırt ayrımlı)
  const duneCount = 5;
  for (let d = 0; d < duneCount; d++) {
    const depth = d / (duneCount - 1); // 0 uzak .. 1 yakın
    const baseY = horizonY + 28 + depth * depth * (H * 0.34);
    const amp = 34 + d * 18;
    const freq = 0.0024 + d * 0.00055;
    const phase = seed * 0.13 + d * 1.85;
    const pxShift = driftX * (0.28 + depth * 0.85);

    ctx.save();
    // Ana kumul kütlesi (gölge yamaç -> ay ışıklı tepe gradyanı)
    const duneG = ctx.createLinearGradient(0, baseY - amp, 0, baseY + 260);
    if (isGold) {
      duneG.addColorStop(0, d === 4 ? "#422719" : "#6b3e24");
      duneG.addColorStop(0.35, d === 4 ? "#1d110c" : "#321c13");
      duneG.addColorStop(1, "#090505");
    } else {
      duneG.addColorStop(0, d === 4 ? "#1c2640" : "#2b3859");
      duneG.addColorStop(0.32, d === 4 ? "#0c1122" : "#141d36");
      duneG.addColorStop(1, "#04060d");
    }
    ctx.fillStyle = duneG;
    ctx.beginPath();
    ctx.moveTo(-40, H + 20);
    for (let x = -40; x <= W + 40; x += 22) {
      const y =
        baseY +
        Math.sin((x + pxShift) * freq + phase) * amp +
        Math.cos((x + pxShift) * freq * 1.9 + d) * (amp * 0.24);
      ctx.lineTo(x, y);
    }
    ctx.lineTo(W + 40, H + 20);
    ctx.closePath();
    ctx.fill();

    // Kumul sırtında rüzgârın yonttuğu ay ışığı / altın kenar çizgisi
    ctx.strokeStyle = withAlpha(isGold ? "#fde68a" : "#bae6fd", 0.16 + (1 - depth * 0.4) * 0.18);
    ctx.lineWidth = 1.6 + (1 - depth) * 0.8;
    ctx.beginPath();
    for (let x = -40; x <= W + 40; x += 22) {
      const y =
        baseY +
        Math.sin((x + pxShift) * freq + phase) * amp +
        Math.cos((x + pxShift) * freq * 1.9 + d) * (amp * 0.24);
      if (x === -40) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();

    // En yakın kumul yüzeyinde ince rüzgâr kum dalgacıkları
    if (d === duneCount - 1) {
      for (let r = 1; r <= 6; r++) {
        const ry = baseY + 55 + r * 48;
        ctx.strokeStyle = withAlpha(isGold ? "#fbbf24" : "#93c5fd", 0.06);
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        for (let x = 0; x <= W; x += 40) {
          const wy = ry + Math.sin(x * 0.012 + r * 1.5 + t * 0.25) * 8;
          if (x === 0) ctx.moveTo(x, wy);
          else ctx.lineTo(x, wy);
        }
        ctx.stroke();
      }
    }
    ctx.restore();

    // 4. KATMAN (Kumul 2 ile 3 arasında): Figürsüz Uzak Hicret Kervan Fener İzi (saf ışık noktaları)
    if (d === 2 && !isCanyon) {
      const lanternCount = variant === "camp_lanterns" ? 6 : 5;
      for (let l = 0; l < lanternCount; l++) {
        const u = l / Math.max(1, lanternCount - 1);
        const lx = W * (0.24 + u * 0.52) + driftX * 0.55;
        const ly =
          baseY +
          Math.sin((lx + pxShift) * freq + phase) * amp +
          Math.cos((lx + pxShift) * freq * 1.9 + d) * (amp * 0.24) -
          6;
        const flick = 0.82 + 0.18 * Math.sin(t * 4.5 + l * 1.7);
        const rad = variant === "camp_lanterns" ? 54 : 36;
        drawScreenGlow(ctx, lx, ly, 2, rad * flick, "#fef3c7", "#f59e0b", 0.34 * flick, 0.13 * flick);
        ctx.fillStyle = withAlpha("#fef3c7", 0.9 * flick);
        ctx.beginPath();
        ctx.arc(lx, ly, variant === "camp_lanterns" ? 3.2 : 2.3, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  // 5. KATMAN: Semâdan Çöle İnen Ay / Sekînet Huzmeleri + Savrulan Çöl Kumu
  const beamA = 0.08 + sekinetProg * 0.1 + speakBoost * 0.03;
  drawVolumetricShaft(
    ctx,
    moonX - 30,
    moonY + 20,
    130,
    W * 0.36,
    H * 0.96,
    340,
    isGold ? "#fde68a" : "#bae6fd",
    beamA
  );
  drawVolumetricShaft(
    ctx,
    moonX + 40,
    moonY + 30,
    110,
    W * 0.68,
    H * 0.94,
    290,
    "#fef3c7",
    beamA * 0.72
  );

  // 6. KATMAN: 3-Nokta Sinema Işığı + Yatay Akan Çöl Kumu + Ön-Plan Çerçeve (Sevr için cave_mouth)
  drawThreePointLighting(ctx, W, H, {
    keyX: moonX,
    keyY: moonY,
    keyColor: isGold ? "#fde68a" : "#bae6fd",
    keyRadius: W * 0.74,
    keyAlpha: 0.16 + sekinetProg * 0.1,
    fillX: W * 0.5,
    fillY: horizonY + 140,
    fillColor: "#f59e0b",
    fillRadius: W * 0.55,
    fillAlpha: variant === "camp_lanterns" ? 0.18 : 0.11,
    rimX: sevrX,
    rimY: horizonY - 80,
    rimColor: isGold ? "#fbbf24" : "#e0f2fe",
    rimRadius: W * 0.48,
    rimAlpha: 0.14,
  });

  drawDriftingDustAndSmoke(ctx, W, H, t, seed + 941, {
    mode: "desert_dust",
    color: isGold ? "#f59e0b" : "#94a3b8",
    secondaryColor: "#fef3c7",
    density: isGold ? 0.88 : 0.62,
    windX: isGold ? 64 : 36,
    riseSpeed: 6,
  });

  drawForegroundFramingSilhouette(
    ctx,
    W,
    H,
    isCanyon ? "cave_mouth" : "stone_parapet",
    driftX,
    "#04060d",
    isGold ? "#fbbf24" : "#bae6fd"
  );

  drawColorTempGrade(ctx, W, H, isGold ? 0.34 : -0.26 + sekinetProg * 0.34, 0.36);
}

/**
 * El Emeği Sinema Mekânı 07 (Görev #15):
 * Fırtınalı Gece Denizi & Rahmet Feneri (Katmanlı Dalgalar, Ahşap Gemi Silueti, Fener Huzmesi)
 * ---------------------------------------------------------------------------------------------
 * %100 Hanefî fıkhı & İslâm ahlâkı: sıfır insan/kuş/balık figürü; 6 katmanlı derin okyanus
 * dalgaları, dalga eğimiyle salınan ahşap sefîne silueti, sarp burunda taş deniz feneri ve
 * fırtına bulutlarını yaran altın rahmet ışık huzmesi.
 */
function renderStormySeaLighthouse(
  input: CinemaSceneInput,
  variant: "lighthouse_storm" | "moon_ocean" | "abyss_waves" | "cudi_ark"
): void {
  const { ctx, W, H, t, p, seed, speakBoost } = input;
  const acts = sceneActs(p);
  const mercyBreak = clamp01(0.14 + acts.build * 0.44 + acts.climax * 0.42);
  const panX = (p - 0.5) * 26;
  const horizonY = H * 0.545;
  const isStorm = variant === "lighthouse_storm" || variant === "abyss_waves";
  const hasLighthouse = variant === "lighthouse_storm";

  // 1. KATMAN: Fırtına Laciverdi -> Rahmet Yarığı Gökyüzü + Yürüyen Fırtına Bulutları
  if (variant === "cudi_ark") {
    drawAtmosphericSky(ctx, W, H, horizonY, "#091326", "#1f324d", "#875633", "#050912");
  } else if (variant === "moon_ocean") {
    drawAtmosphericSky(ctx, W, H, horizonY, "#020612", "#0b1a36", "#1d3557", "#030814");
  } else {
    drawAtmosphericSky(ctx, W, H, horizonY, "#02050d", "#0c1729", "#24364a", "#030710");
  }

  drawStarfield(ctx, W, horizonY * 0.72, t, seed + 404, isStorm ? 36 : 92, isStorm ? 0.34 : 0.82);

  // Uzak bulut içi yumuşak şimşek nefesi (asla beyaz patlama yok)
  if (isStorm) {
    const flashGate = Math.pow(Math.max(0, Math.sin(t * 1.35 + seed * 0.1) * Math.sin(t * 3.9)), 8);
    if (flashGate > 0.04) {
      drawScreenGlow(ctx, W * 0.28, H * 0.22, 16, W * 0.5, "#e0f2fe", "#38bdf8", flashGate * 0.24, flashGate * 0.09);
    }
  }

  // Bulut katmanları (4 yatay fırtına kütlesi)
  ctx.save();
  for (let c = 0; c < 4; c++) {
    const cxC = (((c * 320 + t * (14 + c * 5) + panX * 0.4) % (W + 460)) + (W + 460)) % (W + 460) - 230;
    const cyC = H * (0.14 + c * 0.075);
    const rx = 240 + c * 42;
    const ry = 54 + c * 10;
    const cg = ctx.createRadialGradient(cxC, cyC, 12, cxC, cyC, rx);
    cg.addColorStop(0, withAlpha(isStorm ? "#1e293b" : "#1e3a5f", 0.56));
    cg.addColorStop(0.6, withAlpha("#0b1324", 0.44));
    cg.addColorStop(1, "transparent");
    ctx.fillStyle = cg;
    ctx.save();
    ctx.translate(cxC, cyC);
    ctx.scale(1, ry / rx);
    ctx.beginPath();
    ctx.arc(0, 0, rx, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }
  ctx.restore();

  // Ufukta ay veya Cûdî şafak hâlesi
  const skyLightX = hasLighthouse ? W * 0.26 : W * 0.52;
  const skyLightY = hasLighthouse ? H * 0.26 : horizonY - 95;
  drawScreenGlow(
    ctx,
    skyLightX,
    skyLightY,
    14,
    W * (0.42 + mercyBreak * 0.18),
    variant === "cudi_ark" ? "#fef3c7" : "#e0f2fe",
    variant === "cudi_ark" ? "#f59e0b" : "#38bdf8",
    0.18 + mercyBreak * 0.14,
    0.08 + mercyBreak * 0.06
  );

  // 2. KATMAN: Sağ Sarp Kayalık Burun & Taş Rahmet Feneri + Dönen Altın Işık Huzmesi
  const lhX = W * 0.79 + panX * 0.3;
  const lhTopY = horizonY - 265;
  if (hasLighthouse) {
    ctx.save();
    // Kayalık burun kütlesi
    ctx.fillStyle = "#070b14";
    ctx.beginPath();
    ctx.moveTo(W + 40, horizonY + 90);
    ctx.lineTo(W * 0.62 + panX * 0.3, horizonY + 84);
    ctx.lineTo(W * 0.69 + panX * 0.3, horizonY - 12);
    ctx.lineTo(W * 0.76 + panX * 0.3, horizonY - 48);
    ctx.lineTo(W * 0.87 + panX * 0.3, horizonY - 40);
    ctx.lineTo(W + 40, horizonY + 10);
    ctx.closePath();
    ctx.fill();

    // Konik taş deniz feneri kulesi (gölge + fener ışığı kenar vurgusu)
    const twG = ctx.createLinearGradient(lhX - 24, lhTopY, lhX + 24, horizonY - 30);
    twG.addColorStop(0, "#334155");
    twG.addColorStop(0.45, "#1e293b");
    twG.addColorStop(1, "#090e1a");
    ctx.fillStyle = twG;
    ctx.beginPath();
    ctx.moveTo(lhX - 15, lhTopY + 38);
    ctx.lineTo(lhX + 15, lhTopY + 38);
    ctx.lineTo(lhX + 28, horizonY - 38);
    ctx.lineTo(lhX - 28, horizonY - 38);
    ctx.closePath();
    ctx.fill();

    // Fener galerisi ve kubbe külahı
    ctx.fillStyle = "#0f172a";
    ctx.fillRect(lhX - 20, lhTopY + 30, 40, 10);
    ctx.fillStyle = "#fef3c7";
    ctx.fillRect(lhX - 11, lhTopY + 10, 22, 20);
    ctx.fillStyle = "#090e1a";
    ctx.beginPath();
    ctx.moveTo(lhX - 16, lhTopY + 10);
    ctx.lineTo(lhX, lhTopY - 14);
    ctx.lineTo(lhX + 16, lhTopY + 10);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    // Fenerin fırtınayı yaran yavaş salınımlı altın rahmet huzmesi (sola gemiye doğru tarar)
    const sweepAng = Math.PI + 0.16 + Math.sin(t * 0.65) * 0.24;
    const beamLen = W * 1.15;
    const bxEnd = lhX + Math.cos(sweepAng) * beamLen;
    const byEnd = lhTopY + 20 + Math.sin(sweepAng) * beamLen;
    drawVolumetricShaft(
      ctx,
      lhX - 6,
      lhTopY + 20,
      26,
      bxEnd,
      byEnd,
      280,
      "#fef3c7",
      0.16 + mercyBreak * 0.12 + speakBoost * 0.04
    );
    drawScreenGlow(ctx, lhX, lhTopY + 20, 6, 125, "#fef3c7", "#f59e0b", 0.44, 0.16);
  }

  drawAtmosphericDepthHaze(ctx, W, H, horizonY + 10, hasLighthouse ? "#fde68a" : "#38bdf8", 0.16, t, 18);

  // 3. & 4. KATMAN: 6 Katmanlı Gerstner Tarzı Okyanus Dalgaları + Orta-Plan Ahşap Sefîne Silueti
  const waveLayers = 6;
  const shipX = W * 0.38 + panX * 0.55;
  for (let w = 0; w < waveLayers; w++) {
    const depth = w / (waveLayers - 1); // 0 uzak ufuk .. 1 ön-plan büyük dalga
    const baseY = horizonY + 14 + depth * depth * (H * 0.37);
    const amp = (isStorm ? 22 : 11) + w * (isStorm ? 9 : 4.5);
    const freq = 0.0052 - depth * 0.0018;
    const speed = (1.15 + w * 0.32) * (w % 2 === 0 ? 1 : -0.85);
    const waveYAt = (x: number) =>
      baseY +
      Math.sin(x * freq + t * speed + w * 1.7) * amp +
      Math.cos(x * freq * 2.1 - t * speed * 1.3 + w) * (amp * 0.28);

    // 4. KATMAN: Dalga 3 ile 4 arasına yerleşen Ahşap Sefîne (ön dalgalar teknenin önünden geçer!)
    if (w === 3) {
      const sy = waveYAt(shipX) - 6;
      const slope = (waveYAt(shipX + 26) - waveYAt(shipX - 26)) / 52;
      const pitch = Math.atan(slope) * 0.72;
      ctx.save();
      ctx.translate(shipX, sy);
      ctx.rotate(pitch);

      // Ahşap tekne gövdesi (geleneksel kavisli yelkenli / sefîne silueti — sıfır figür)
      ctx.fillStyle = "#080c16";
      ctx.beginPath();
      ctx.moveTo(-102, -14);
      ctx.quadraticCurveTo(-76, 30, -36, 34);
      ctx.lineTo(44, 34);
      ctx.quadraticCurveTo(86, 28, 112, -18);
      ctx.quadraticCurveTo(42, -2, -102, -14);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = withAlpha("#fde68a", 0.26 + mercyBreak * 0.2);
      ctx.lineWidth = 1.6;
      ctx.stroke();

      // Ana direk & baş direk
      ctx.strokeStyle = "#101726";
      ctx.lineWidth = 4.5;
      ctx.beginPath();
      ctx.moveTo(-8, -8);
      ctx.lineTo(-14, -158);
      ctx.moveTo(46, -6);
      ctx.lineTo(42, -112);
      ctx.stroke();

      // Rüzgârla şişen ikiz latin yelkenleri (fener ışığını kenardan yakalar)
      const sailBillow = 24 + Math.sin(t * 2.8) * 6;
      const sailG = ctx.createLinearGradient(-45, -145, 50, -16);
      sailG.addColorStop(0, "#1c283d");
      sailG.addColorStop(0.75, "#0d1524");
      sailG.addColorStop(1, withAlpha("#fde68a", 0.34));
      ctx.fillStyle = sailG;
      ctx.beginPath();
      ctx.moveTo(-14, -152);
      ctx.quadraticCurveTo(-56 - sailBillow, -88, -52, -24);
      ctx.quadraticCurveTo(-6, -34, 24, -28);
      ctx.quadraticCurveTo(18, -92, -14, -152);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = withAlpha("#fde68a", 0.28);
      ctx.lineWidth = 1.3;
      ctx.stroke();

      // Ön küçük yelken
      ctx.beginPath();
      ctx.moveTo(42, -108);
      ctx.quadraticCurveTo(72 + sailBillow * 0.5, -66, 86, -24);
      ctx.quadraticCurveTo(54, -30, 32, -26);
      ctx.closePath();
      ctx.fill();

      // Direk ucunda fırtınada sönmeyen sıcak tek gemi feneri
      const lFlk = 0.84 + 0.16 * Math.sin(t * 6.5);
      drawScreenGlow(ctx, -14, -156, 2, 42 * lFlk, "#fef3c7", "#f59e0b", 0.36 * lFlk, 0.13 * lFlk);
      ctx.fillStyle = "#fef3c7";
      ctx.beginPath();
      ctx.arc(-14, -156, 3.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // Dalga kütlesi çizimi
    ctx.save();
    const wGrad = ctx.createLinearGradient(0, baseY - amp, 0, baseY + 260);
    wGrad.addColorStop(0, w === 5 ? "#0b192c" : w % 2 === 0 ? "#122640" : "#0e1f36");
    wGrad.addColorStop(0.38, "#071222");
    wGrad.addColorStop(1, "#02060d");
    ctx.fillStyle = wGrad;
    ctx.beginPath();
    ctx.moveTo(-40, H + 30);
    for (let x = -40; x <= W + 40; x += 20) {
      ctx.lineTo(x, waveYAt(x));
    }
    ctx.lineTo(W + 40, H + 30);
    ctx.closePath();
    ctx.fill();

    // Dalga sırtında ay/fener ışığı köpük parıltısı
    ctx.strokeStyle = withAlpha(hasLighthouse && w >= 2 ? "#fde68a" : "#bae6fd", 0.14 + depth * 0.18);
    ctx.lineWidth = 1.4 + depth * 1.4;
    ctx.beginPath();
    for (let x = -40; x <= W + 40; x += 20) {
      const wy = waveYAt(x);
      if (x === -40) ctx.moveTo(x, wy);
      else ctx.lineTo(x, wy);
    }
    ctx.stroke();
    ctx.restore();
  }

  // 5. KATMAN: Eğik Fırtına Yağmuru Çizgileri (fırtına modlarında)
  if (isStorm) {
    ctx.save();
    ctx.strokeStyle = withAlpha("#bae6fd", 0.16);
    ctx.lineWidth = 1.3;
    for (let r = 0; r < 58; r++) {
      const rx = (((r * 97 + t * 140) % (W + 120)) + (W + 120)) % (W + 120) - 60;
      const ry = ((r * 163 + t * 760) % (H + 80)) - 40;
      ctx.beginPath();
      ctx.moveTo(rx, ry);
      ctx.lineTo(rx - 14, ry + 48);
      ctx.stroke();
    }
    ctx.restore();
  }

  // 6. KATMAN: 3-Nokta Deniz Sineması Işığı + Deniz Serpintisi + Renk Sıcaklığı Derecelendirmesi
  drawThreePointLighting(ctx, W, H, {
    keyX: hasLighthouse ? lhX : skyLightX,
    keyY: hasLighthouse ? lhTopY + 20 : skyLightY,
    keyColor: hasLighthouse || variant === "cudi_ark" ? "#fde68a" : "#bae6fd",
    keyRadius: W * 0.72,
    keyAlpha: 0.16 + mercyBreak * 0.12,
    fillX: W * 0.2,
    fillY: H * 0.35,
    fillColor: "#38bdf8",
    fillRadius: W * 0.62,
    fillAlpha: 0.12,
    rimX: shipX,
    rimY: horizonY + 80,
    rimColor: "#fef3c7",
    rimRadius: W * 0.45,
    rimAlpha: 0.12,
  });

  drawColorTempGrade(ctx, W, H, variant === "cudi_ark" ? 0.22 : -0.34 + mercyBreak * 0.36, 0.4);
}

/**
 * El Emeği Sinema Mekânı 09 (Görev #17):
 * Bereketli Vadi & Cennet Bahçesi (Akan Billur Nehir, Katmanlı Selvi/Zeytin, Su Parıltısı)
 * -----------------------------------------------------------------------------------------
 * %100 Hanefî fıkhı & İslâm ahlâkı: sıfır insan, kuş, kelebek veya hayvan figürü;
 * yalnızca sisli zümrüt vadi tepeleri, kıvrılarak akan billur nehir, katmanlı selvi
 * ve zeytin koruları, su parıltısı ve sabah şebnemi huzmeleri.
 */
function renderParadiseValleyRiver(
  input: CinemaSceneInput,
  variant: "rahmet_valley" | "olive_dawn" | "cypress_night" | "oasis_stream"
): void {
  const { ctx, W, H, t, p, seed, speakBoost } = input;
  const acts = sceneActs(p);
  const dawnProg = clamp01(0.22 + acts.build * 0.46 + acts.climax * 0.32);
  const panX = (p - 0.5) * 24;
  const horizonY = H * 0.525;
  const isNight = variant === "cypress_night";

  // 1. KATMAN: Zümrüt-Altın Bereket Vadisi Gökyüzü + Şafak Güneşi / Yıldızlar
  if (isNight) {
    drawAtmosphericSky(ctx, W, H, horizonY, "#040d14", "#0c2229", "#1d3d3c", "#040b0e");
    drawStarfield(ctx, W, horizonY * 0.88, t, seed + 170, 96, 0.84);
  } else {
    drawAtmosphericSky(ctx, W, H, horizonY, "#071824", "#133a3e", "#946233", "#05110e");
    drawStarfield(ctx, W, horizonY * 0.68, t, seed + 170, 44, clamp01(0.55 - dawnProg * 0.35));
  }

  const sunX = W * 0.52 + panX * 0.2;
  const sunY = horizonY - 36;
  drawScreenGlow(
    ctx,
    sunX,
    sunY,
    20,
    W * (0.54 + dawnProg * 0.24),
    isNight ? "#a7f3d0" : "#fef3c7",
    isNight ? "#10b981" : "#f59e0b",
    (isNight ? 0.2 : 0.28 + dawnProg * 0.22) + speakBoost * 0.04,
    isNight ? 0.09 : 0.12 + dawnProg * 0.1
  );

  // 2. KATMAN: 3 Katmanlı Sisli Zümrüt Vadi Tepeleri & Sabah Sisi
  for (let h = 0; h < 3; h++) {
    const depth = h / 2;
    const baseY = horizonY - 12 + h * 42;
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(-40, H);
    for (let x = -40; x <= W + 40; x += 24) {
      const px = x + panX * (0.25 + depth * 0.5);
      // Ortada nehir vadisi çukuru açılır
      const valleyDip = Math.exp(-Math.pow((x - W * 0.5) / (260 - h * 30), 2)) * (95 - h * 18);
      const hill =
        Math.sin(px * (0.003 + h * 0.0007) + seed * 0.2 + h * 1.6) * (36 + h * 12) +
        valleyDip;
      ctx.lineTo(x, baseY + hill);
    }
    ctx.lineTo(W + 40, H);
    ctx.closePath();
    ctx.fillStyle = isNight
      ? h === 2 ? "#071616" : h === 1 ? "#0c2222" : "#142f30"
      : h === 2 ? "#091c16" : h === 1 ? "#122f26" : "#1f4236";
    ctx.fill();
    ctx.restore();
  }

  drawAtmosphericDepthHaze(ctx, W, H, horizonY + 18, isNight ? "#34d399" : "#fde68a", 0.2 + dawnProg * 0.1, t, 9);

  // 3. KATMAN: Kıvrılarak Akan Billur Nehir & Su Parıltısı ("Altlarından ırmaklar akan...")
  ctx.save();
  const riverTopY = horizonY + 42;
  const riverLeftPts: Array<[number, number]> = [];
  const riverRightPts: Array<[number, number]> = [];
  const riverCenterPts: Array<[number, number, number]> = [];
  const steps = 24;
  for (let i = 0; i <= steps; i++) {
    const u = i / steps;
    const y = riverTopY + u * (H - riverTopY + 20);
    const curve = Math.sin(u * Math.PI * 1.45 + 0.4) * (115 * (0.2 + u * 0.8));
    const cxR = W * 0.51 + curve + panX * (0.25 + u * 0.75);
    const halfW = 16 + Math.pow(u, 1.55) * 345;
    riverLeftPts.push([cxR - halfW, y]);
    riverRightPts.push([cxR + halfW, y]);
    riverCenterPts.push([cxR, y, halfW]);
  }

  const riverG = ctx.createLinearGradient(0, riverTopY, 0, H);
  riverG.addColorStop(0, isNight ? "#1b4d52" : "#6ea89c");
  riverG.addColorStop(0.32, isNight ? "#0e313a" : "#1a5c5c");
  riverG.addColorStop(0.75, "#0a2a30");
  riverG.addColorStop(1, "#041318");
  ctx.fillStyle = riverG;
  ctx.beginPath();
  ctx.moveTo(riverLeftPts[0][0], riverLeftPts[0][1]);
  for (let i = 1; i <= steps; i++) ctx.lineTo(riverLeftPts[i][0], riverLeftPts[i][1]);
  for (let i = steps; i >= 0; i--) ctx.lineTo(riverRightPts[i][0], riverRightPts[i][1]);
  ctx.closePath();
  ctx.fill();

  // Billur su yüzeyinde akan altın/gümüş parıltı çizgileri (waterShimmer)
  ctx.globalCompositeOperation = "screen";
  for (let s = 1; s < steps; s++) {
    const u = s / steps;
    const [rx, ry, rw] = riverCenterPts[s];
    const shimmer = 0.45 + 0.55 * Math.sin(t * 2.8 - s * 0.75);
    const lineW = rw * (0.45 + 0.35 * Math.sin(t * 1.9 + s));
    ctx.strokeStyle = withAlpha(isNight ? "#a7f3d0" : "#fef3c7", (0.14 + u * 0.24) * shimmer);
    ctx.lineWidth = 1.2 + u * 2.4;
    ctx.beginPath();
    ctx.moveTo(rx - lineW * 0.5, ry);
    ctx.lineTo(rx + lineW * 0.5, ry);
    ctx.stroke();
  }
  ctx.restore();

  // 4. KATMAN: Nehir Kıyılarını Çerçeveleyen Katmanlı Selvi (Cypress) ve Zeytin (Olive) Koruları
  ctx.save();
  const drawCypress = (tx: number, baseY: number, h: number, w: number, swayPhase: number, col: string) => {
    const sway = Math.sin(t * 1.05 + swayPhase) * (h * 0.025);
    ctx.fillStyle = col;
    ctx.beginPath();
    ctx.moveTo(tx, baseY - h);
    ctx.bezierCurveTo(tx + w + sway * 0.4, baseY - h * 0.62, tx + w * 0.9, baseY - h * 0.14, tx + w * 0.22, baseY);
    ctx.lineTo(tx - w * 0.22, baseY);
    ctx.bezierCurveTo(tx - w * 0.9, baseY - h * 0.14, tx - w + sway * 0.4, baseY - h * 0.62, tx, baseY - h);
    ctx.closePath();
    ctx.fill();
    // Güneşe bakan ince altın/zümrüt kenar ışığı
    ctx.strokeStyle = withAlpha(isNight ? "#6ee7b7" : "#fde68a", 0.22);
    ctx.lineWidth = 1.3;
    ctx.beginPath();
    ctx.moveTo(tx, baseY - h);
    ctx.quadraticCurveTo(tx + w * 0.55, baseY - h * 0.5, tx + w * 0.25, baseY - h * 0.12);
    ctx.stroke();
  };

  const drawOliveTree = (tx: number, baseY: number, scale: number, swayPhase: number, col: string) => {
    const sway = Math.sin(t * 0.9 + swayPhase) * 4 * scale;
    // Kıvrımlı zeytin gövdesi
    ctx.strokeStyle = "#08120e";
    ctx.lineWidth = 8 * scale;
    ctx.beginPath();
    ctx.moveTo(tx, baseY);
    ctx.quadraticCurveTo(tx + 8 * scale, baseY - 38 * scale, tx + sway * 0.5, baseY - 78 * scale);
    ctx.stroke();
    // Katmanlı yaprak tacı (3 yumuşak organik küme)
    ctx.fillStyle = col;
    for (const [dx, dy, rx, ry] of [
      [-26, -86, 44, 28],
      [22, -90, 42, 26],
      [0, -108, 52, 32],
    ]) {
      ctx.beginPath();
      ctx.ellipse(tx + dx * scale + sway, baseY + dy * scale, rx * scale, ry * scale, 0, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.strokeStyle = withAlpha(isNight ? "#6ee7b7" : "#fde68a", 0.2);
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.arc(tx + sway, baseY - 108 * scale, 48 * scale, Math.PI * 1.15, Math.PI * 1.85);
    ctx.stroke();
  };

  // Uzak kıyı korusu + yakın kıyı korusu (sol ve sağ)
  const treeSpecs: Array<{ kind: "c" | "o"; x: number; y: number; s: number; par: number; col: string }> = [
    { kind: "c", x: W * 0.15, y: horizonY + 130, s: 0.72, par: 0.45, col: "#0b241d" },
    { kind: "o", x: W * 0.24, y: horizonY + 150, s: 0.85, par: 0.48, col: "#112f25" },
    { kind: "c", x: W * 0.82, y: horizonY + 125, s: 0.76, par: 0.45, col: "#0b241d" },
    { kind: "o", x: W * 0.74, y: horizonY + 155, s: 0.82, par: 0.48, col: "#112f25" },
    { kind: "c", x: W * 0.08, y: horizonY + 340, s: 1.18, par: 0.85, col: "#061511" },
    { kind: "o", x: W * 0.19, y: horizonY + 380, s: 1.15, par: 0.88, col: "#081c16" },
    { kind: "c", x: W * 0.91, y: horizonY + 330, s: 1.22, par: 0.85, col: "#061511" },
    { kind: "o", x: W * 0.81, y: horizonY + 375, s: 1.12, par: 0.88, col: "#081c16" },
  ];
  treeSpecs.forEach((tr, idx) => {
    const tx = tr.x + panX * tr.par;
    if (tr.kind === "c") drawCypress(tx, tr.y, 240 * tr.s, 36 * tr.s, idx * 1.1, tr.col);
    else drawOliveTree(tx, tr.y, tr.s, idx * 1.4, tr.col);
  });
  ctx.restore();

  // 5. KATMAN: Çapraz Bereket Şafak Huzmeleri & Süzülen Sabah Şebnemi Zerreleri
  const rayA = (isNight ? 0.07 : 0.1 + dawnProg * 0.12) + speakBoost * 0.03;
  drawVolumetricShaft(ctx, sunX - 40, sunY, 150, W * 0.26, H * 0.96, 330, isNight ? "#6ee7b7" : "#fef3c7", rayA);
  drawVolumetricShaft(ctx, sunX + 30, sunY, 170, W * 0.56, H * 0.98, 380, "#fde68a", rayA * 0.88);
  drawVolumetricShaft(ctx, sunX + 110, sunY + 20, 120, W * 0.84, H * 0.94, 260, "#6ee7b7", rayA * 0.65);

  // 6. KATMAN: 3-Nokta Pastoral Sinema Işığı + Altın Polen / Şebnem Zerreleri + Ön-Plan Çerçeve
  drawThreePointLighting(ctx, W, H, {
    keyX: sunX,
    keyY: sunY,
    keyColor: isNight ? "#6ee7b7" : "#fde68a",
    keyRadius: W * 0.78,
    keyAlpha: isNight ? 0.15 : 0.2 + dawnProg * 0.12,
    fillX: W * 0.5,
    fillY: H * 0.78,
    fillColor: "#10b981",
    fillRadius: W * 0.64,
    fillAlpha: 0.14,
    rimX: W * 0.5,
    rimY: horizonY,
    rimColor: "#fef3c7",
    rimRadius: W * 0.55,
    rimAlpha: 0.12,
  });

  drawDriftingDustAndSmoke(ctx, W, H, t, seed + 175, {
    mode: "sacred_motes",
    color: isNight ? "#6ee7b7" : "#fde68a",
    secondaryColor: "#fef3c7",
    density: 0.66,
    windX: 11,
    riseSpeed: 15,
  });

  drawForegroundFramingSilhouette(
    ctx,
    W,
    H,
    variant === "oasis_stream" ? "palm_fronds" : "stone_parapet",
    panX,
    "#04100d",
    isNight ? "#6ee7b7" : "#fde68a"
  );

  drawColorTempGrade(ctx, W, H, isNight ? -0.18 : 0.08 + dawnProg * 0.36, 0.32);
}

export function renderDogaSuWorld(bgId: string, input: CinemaSceneInput): boolean {
  if (!DOGA_SU_WORLD_IDS.has(bgId)) {
    return false;
  }
  if (bgId === "bg_desert_camp") {
    renderHicretDesertSevr(input, "camp_lanterns");
    return true;
  }
  if (bgId === "bg_sandstorm_golden_dunes") {
    renderHicretDesertSevr(input, "golden_storm");
    return true;
  }
  if (bgId === "bg_canyon_stars") {
    renderHicretDesertSevr(input, "sevr_canyon");
    return true;
  }
  if (bgId === "bg_stormy_sea_lighthouse" || bgId === "bg_coastal_lighthouse") {
    renderStormySeaLighthouse(input, "lighthouse_storm");
    return true;
  }
  if (bgId === "bg_ocean_moon") {
    renderStormySeaLighthouse(input, "moon_ocean");
    return true;
  }
  if (bgId === "bg_nur_40_abyss_stacked_waves") {
    renderStormySeaLighthouse(input, "abyss_waves");
    return true;
  }
  if (bgId === "bg_hud_noah_ark_cudi_dawn") {
    renderStormySeaLighthouse(input, "cudi_ark");
    return true;
  }
  if (bgId === "bg_fatiha_rahmet_valley" || bgId === "bg_sunrise_valley") {
    renderParadiseValleyRiver(input, "rahmet_valley");
    return true;
  }
  if (bgId === "bg_olive_grove_dawn") {
    renderParadiseValleyRiver(input, "olive_dawn");
    return true;
  }
  if (bgId === "bg_forest_cypress") {
    renderParadiseValleyRiver(input, "cypress_night");
    return true;
  }
  if (bgId === "bg_oasis_palm_starlight" || bgId === "bg_bamboo_zen_stream") {
    renderParadiseValleyRiver(input, "oasis_stream");
    return true;
  }
  renderHicretDesertSevr(input, "moon_dunes");
  return true;
}
