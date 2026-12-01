import { withAlpha } from "../mathUtils";
import {
  CinemaSceneInput,
  clamp01,
  drawAtmosphericDepthHaze,
  drawAtmosphericSky,
  drawColorTempGrade,
  drawDriftingDustAndSmoke,
  drawForegroundFramingSilhouette,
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
 * Faz 2A — El Emeği Siyer, Mekke, Kâbe, Hira, Medine ve Kisrâ Sinema Dünyaları
 * ============================================================================
 * %100 Hanefî fıkhı & İslâm ahlâkı (sıfır insan, yüz, beden, melek, hayvan figürü).
 * Her sahne 4-perdeli dramatik ışık akışı, 3-nokta sinema aydınlatması, hava
 * perspektifi ve ön-plan DOF siluet derinliği ile 35mm sinema kalitesinde çizilir.
 */
export const SIYER_MEKKE_WORLD_IDS = new Set<string>([
  "bg_mecca_571_dawn_streets",
  "bg_ibrahim_barren_valley_mecca",
  "bg_kaaba_courtyard",
  "bg_kaaba_sacred_sanctuary",
  "bg_fil_1_kaaba_protected_571",
  "bg_bakara_kaaba_foundations_rise",
  "bg_maide_kaaba_qiyam_pillar",
  "bg_alak_1_hira_iqra_first_revelation",
  "bg_hira_cave_horizon",
  "bg_cave_light",
  "bg_medina_green_dome_dawn",
  "bg_prophets_green_dome",
  "bg_tevbe_quba_mosque_dawn",
  "bg_medina_alley",
  "bg_kisra_palace_extinguished_fire",
  "bg_volcanic_obsidian_mist",
  "bg_aqsa_courtyard_twilight",
  "bg_jerusalem_golden_rock_dawn",
  "bg_isra_haram_to_aqsa_night",
]);

/**
 * El Emeği Sinema Mekânı 01 (Görev #7):
 * Yıl 571 Mekke Sokakları (Gece Sükûneti -> Kutlu Şafak)
 * ----------------------------------------------------------------------------
 * - 1. Katman: Gece laciverdinden 571 şafağına evrilen Hicaz göğü, sönen yıldızlar, ince hilâl
 * - 2. Katman: Ufukta Cebel-i Nûr zirvesi ve 3 katmanlı bazalt Mekke vadisi sırtları
 * - 3. Katman: Tek-kaçış-noktalı kerpiç/taş Mekke evleri, çıkma ahşap kirişler, kemerli kapılar,
 *              sıcak kandil ışıklı meşrebiye pencereler ve rüzgârda salınan üst bez tenteler
 * - 4. Katman: Taş/kum sokak zemini ve kandil ışık havuzları + şafak yansıması
 * - 5. Katman: Derinlik ölçekli 4 sallanan yağ kandili ve sokak arasından süzülen 3 şafak huzmesi
 * - 6. Katman: 3-nokta sinema ışığı, rüzgârda parlayan Hicaz tozu ve ön-plan taş kemer çerçevesi
 */
function renderMecca571Streets(input: CinemaSceneInput, isValleyVariant: boolean): void {
  const { ctx, W, H, t, p, seed, speakBoost } = input;
  const acts = sceneActs(p);
  const dawnProgress = clamp01(0.18 + acts.build * 0.48 + acts.climax * 0.34);
  const dollyX = (p - 0.5) * 28;
  const vx = W * 0.505 + dollyX * 0.25;
  const vy = H * (isValleyVariant ? 0.58 : 0.545);

  // 1. KATMAN: Hicaz Gece -> Kutlu 571 Şafağı Gökyüzü + Yıldızlar + İnce Hilâl
  const zenithCol = dawnProgress > 0.55 ? "#0b132b" : "#050916";
  const midSkyCol = dawnProgress > 0.55 ? "#1e2948" : "#111b36";
  const horizonCol = dawnProgress > 0.6 ? "#6b3a24" : "#342022";
  drawAtmosphericSky(ctx, W, H, vy + 70, zenithCol, midSkyCol, horizonCol, "#090608");

  // Şafak yükselirken nazikçe sönen Hicaz yıldız tarlası
  const starOpacity = clamp01(0.84 - dawnProgress * 0.5);
  drawStarfield(ctx, W, vy * 0.92, t, seed + 571, 82, starOpacity);

  // Üst sol gökte ince gümüş-altın seher hilâli
  const moonX = W * 0.23 + dollyX * 0.12;
  const moonY = H * 0.165;
  drawScreenGlow(ctx, moonX, moonY, 6, 95, "#fef3c7", "#93c5fd", 0.22 * (1 - dawnProgress * 0.35), 0.08);
  ctx.save();
  ctx.fillStyle = withAlpha("#fef3c7", 0.78 - dawnProgress * 0.28);
  ctx.beginPath();
  ctx.arc(moonX, moonY, 18, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = zenithCol;
  ctx.beginPath();
  ctx.arc(moonX + 7.5, moonY - 3.5, 16.5, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // Ufuk arkasından yükselen Kutlu Doğum şafak hâlesi (fotoğrafik screen)
  drawScreenGlow(
    ctx,
    vx,
    vy - 18,
    24,
    W * (0.58 + dawnProgress * 0.26),
    "#fef3c7",
    "#f59e0b",
    0.26 + dawnProgress * 0.26 + speakBoost * 0.06,
    0.11 + dawnProgress * 0.14
  );

  // 2. KATMAN: Cebel-i Nûr Zirvesi & Mekke Vadisi Bazalt Dağ Sırtları
  drawHorizonRidges(ctx, W, H, vy + 24, 3, seed + 17, "#241921", "#120c11", dollyX * 0.35);

  // Cebel-i Nûr karakteristik hörgüç zirvesi (ufuk ortasında)
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(vx - 310, vy + 45);
  ctx.quadraticCurveTo(vx - 140, vy - 55, vx - 36, vy - 122);
  ctx.quadraticCurveTo(vx + 2, vy - 146, vx + 34, vy - 118);
  ctx.quadraticCurveTo(vx + 150, vy - 45, vx + 320, vy + 45);
  ctx.closePath();
  const nurGrad = ctx.createLinearGradient(vx, vy - 145, vx, vy + 45);
  nurGrad.addColorStop(0, "#1c141d");
  nurGrad.addColorStop(1, "#0d090d");
  ctx.fillStyle = nurGrad;
  ctx.fill();
  // Zirve sırtına vuran şafak kenar ışığı (rim light)
  ctx.strokeStyle = withAlpha("#fbbf24", 0.18 + dawnProgress * 0.34);
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  ctx.moveTo(vx - 165, vy - 25);
  ctx.quadraticCurveTo(vx - 36, vy - 122, vx + 2, vy - 144);
  ctx.quadraticCurveTo(vx + 36, vy - 118, vx + 170, vy - 20);
  ctx.stroke();
  ctx.restore();

  // Dağlarla sokak arasında sıcak Hicaz hava perspektifi sisi
  drawAtmosphericDepthHaze(ctx, W, H, vy + 12, "#f59e0b", 0.16 + dawnProgress * 0.16, t, 11);

  // 4. KATMAN (ALT ZEMİN): Perspektif Taş & Sıkıştırılmış Kum Mekke Sokağı
  ctx.save();
  const roadGrad = ctx.createLinearGradient(0, vy, 0, H);
  roadGrad.addColorStop(0, "#2b1d17");
  roadGrad.addColorStop(0.32, "#19110e");
  roadGrad.addColorStop(1, "#070507");
  ctx.fillStyle = roadGrad;
  ctx.beginPath();
  ctx.moveTo(vx - 95, vy + 12);
  ctx.lineTo(vx + 95, vy + 12);
  ctx.lineTo(W + 120, H);
  ctx.lineTo(-120, H);
  ctx.closePath();
  ctx.fill();

  // Sokak ortasına süzülen şafak yol yansıması
  ctx.globalCompositeOperation = "screen";
  const pathGlow = ctx.createLinearGradient(vx, vy + 10, vx, H * 0.94);
  pathGlow.addColorStop(0, withAlpha("#fde68a", 0.18 + dawnProgress * 0.22));
  pathGlow.addColorStop(0.55, withAlpha("#f59e0b", 0.08 + dawnProgress * 0.1));
  pathGlow.addColorStop(1, "transparent");
  ctx.fillStyle = pathGlow;
  ctx.beginPath();
  ctx.moveTo(vx - 46, vy + 12);
  ctx.lineTo(vx + 46, vy + 12);
  ctx.lineTo(vx + 220, H);
  ctx.lineTo(vx - 220, H);
  ctx.closePath();
  ctx.fill();

  // Perspektif taş izleri (ince yatay derinlik çizgileri)
  ctx.globalCompositeOperation = "source-over";
  for (let r = 1; r <= 11; r++) {
    const u = (r / 11) ** 1.75;
    const ry = vy + 24 + u * (H - vy - 24);
    const halfW = 70 + u * 480;
    ctx.strokeStyle = withAlpha("#f59e0b", 0.04 + u * 0.05);
    ctx.lineWidth = 1 + u * 1.4;
    ctx.beginPath();
    ctx.moveTo(vx - halfW, ry);
    ctx.lineTo(vx + halfW, ry);
    ctx.stroke();
  }
  ctx.restore();

  // 3. KATMAN: Tek-Kaçış-Noktalı 571 Mekke Kerpiç & Taş Evleri (6 Derinlik Kademesi, Sol & Sağ)
  const tiers = isValleyVariant ? 4 : 6;
  for (let tier = 0; tier < tiers; tier++) {
    const depth = tier / Math.max(1, tiers - 1); // 0 uzak .. 1 yakın
    const easedD = depth * depth;
    const baseY = vy + 22 + easedD * (H * 0.43);
    const alleyHalf = 78 + easedD * 340;
    const bldgH = 195 + easedD * 540;
    const bldgW = 135 + easedD * 230;
    const stepShift = (tier % 2 === 0 ? 18 : -14) * (0.4 + depth);

    for (const side of [-1, 1]) {
      const innerX = vx + side * alleyHalf + dollyX * (0.15 + easedD * 0.55);
      const outerX = innerX + side * bldgW;
      const topY = baseY - bldgH + stepShift;
      const rectW = Math.abs(outerX - innerX);

      // Kerpiç / taş cephe gövdesi (v3 görsel denetim düzeltmesi: sıcak kumtaşı-kerpiç tonları ve belirgin şafak kenar ışığı)
      const wallGrad = ctx.createLinearGradient(innerX, topY, outerX, baseY);
      const warmRim = depth > 0.35 ? "#63412e" : "#49322a";
      const deepWall = depth > 0.55 ? "#1b1214" : "#271c1f";
      wallGrad.addColorStop(0, warmRim);
      wallGrad.addColorStop(0.32, depth > 0.5 ? "#33211a" : "#3a2926");
      wallGrad.addColorStop(1, deepWall);
      ctx.fillStyle = wallGrad;
      ctx.beginPath();
      ctx.moveTo(innerX, topY);
      ctx.lineTo(outerX, topY - 24 * (0.35 + depth));
      ctx.lineTo(outerX, baseY + 120);
      ctx.lineTo(innerX, baseY + 28);
      ctx.closePath();
      ctx.fill();

      // Kademeli dam parapeti ve ince şafak kenar çizgisi
      ctx.strokeStyle = withAlpha("#fde68a", 0.2 + dawnProgress * 0.26 * (1 - depth * 0.25));
      ctx.lineWidth = 1.6 + depth * 1.3;
      ctx.beginPath();
      ctx.moveTo(innerX, topY);
      ctx.lineTo(innerX, baseY + 20);
      ctx.stroke();

      // Çıkma sedir ahşap kiriş uçları (otantik Hicaz kerpiç mimarisi)
      const beamCount = 3 + (tier % 2);
      ctx.fillStyle = "#080608";
      for (let b = 0; b < beamCount; b++) {
        const bx = innerX + side * (16 + b * (rectW * 0.22));
        const by = topY + 26 + b * 6;
        ctx.fillRect(bx - 4, by, 8 + depth * 4, 4 + depth * 3);
      }

      // Sıcak yağ kandili yanan kemerli meşrebiye üst pencere
      const winX = innerX + side * (rectW * 0.34);
      const winY = topY + bldgH * 0.38;
      const winW = 18 + easedD * 34;
      const winH = 30 + easedD * 54;
      const flick = 0.82 + 0.18 * Math.sin(t * 4.2 + tier * 1.9 + side);
      ctx.save();
      tracePointedArch(ctx, winX, winY, winW, winH);
      ctx.fillStyle = withAlpha("#f59e0b", (0.28 + (1 - dawnProgress * 0.35) * 0.36) * flick);
      ctx.fill();
      ctx.strokeStyle = withAlpha("#0a0709", 0.85);
      ctx.lineWidth = 1.5;
      ctx.stroke();
      // Meşrebiye kafes çizgileri
      ctx.beginPath();
      ctx.moveTo(winX, winY - winH * 0.9);
      ctx.lineTo(winX, winY);
      ctx.moveTo(winX - winW * 0.45, winY - winH * 0.42);
      ctx.lineTo(winX + winW * 0.45, winY - winH * 0.42);
      ctx.stroke();
      ctx.restore();

      // Alt kat derin kemerli avlu kapısı (yalnızca orta/yakın plan binalarda)
      if (tier >= 2) {
        const doorX = innerX + side * (rectW * 0.26);
        const doorW = 24 + easedD * 46;
        const doorH = 48 + easedD * 96;
        ctx.save();
        tracePointedArch(ctx, doorX, baseY + 12, doorW, doorH);
        ctx.fillStyle = "#060406";
        ctx.fill();
        ctx.strokeStyle = withAlpha("#d97706", 0.22);
        ctx.lineWidth = 1.6;
        ctx.stroke();
        ctx.restore();
      }
    }

    // Sokak üstünde iki bina arasına gerili ince bez gölgelikler (rüzgârda hafif salınım)
    if (!isValleyVariant && (tier === 1 || tier === 3)) {
      const canopyY = baseY - bldgH * 0.78;
      const sag = 24 + Math.sin(t * 1.4 + tier) * 7;
      const leftX = vx - alleyHalf + dollyX * (0.15 + easedD * 0.55);
      const rightX = vx + alleyHalf + dollyX * (0.15 + easedD * 0.55);
      ctx.save();
      ctx.fillStyle = withAlpha("#171115", 0.72);
      ctx.beginPath();
      ctx.moveTo(leftX, canopyY);
      ctx.quadraticCurveTo(vx, canopyY + sag, rightX, canopyY + 6);
      ctx.lineTo(rightX, canopyY + 26);
      ctx.quadraticCurveTo(vx, canopyY + sag + 22, leftX, canopyY + 20);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = withAlpha("#fbbf24", 0.14 + dawnProgress * 0.12);
      ctx.lineWidth = 1.2;
      ctx.stroke();
      ctx.restore();
    }
  }

  // 5. KATMAN: Sokak Arasından Çapraz Süzülen 3 Hacimsel Şafak Huzmesi + 4 Yağ Kandili
  const rayAlpha = 0.08 + dawnProgress * 0.14 + speakBoost * 0.03;
  drawVolumetricShaft(ctx, vx - 30, vy - 180, 120, W * 0.28, H * 0.96, 260, "#fde68a", rayAlpha * 0.85);
  drawVolumetricShaft(ctx, vx + 10, vy - 160, 145, W * 0.52, H * 0.98, 340, "#fef3c7", rayAlpha);
  drawVolumetricShaft(ctx, vx + 55, vy - 140, 110, W * 0.78, H * 0.94, 240, "#f59e0b", rayAlpha * 0.72);

  // Derinlik ölçekli 4 sallanan yağ kandili (sol/sağ uzak ve yakın sokak duvarlarından)
  drawHangingLantern(ctx, vx - 145 + dollyX * 0.28, vy - 150, 74, 0.55, t, 0.6, "#fbbf24");
  drawHangingLantern(ctx, vx + 150 + dollyX * 0.28, vy - 142, 78, 0.55, t, 2.1, "#f59e0b");
  drawHangingLantern(ctx, W * 0.18 + dollyX * 0.65, H * 0.22, 138, 0.92, t, 3.8, "#fde68a");
  drawHangingLantern(ctx, W * 0.82 + dollyX * 0.65, H * 0.24, 132, 0.92, t, 5.2, "#fbbf24");

  // 6. KATMAN: 3-Nokta Sinema Işığı + Hicaz Toz Zerreleri + Ön-Plan Taş Kemer DOF Çerçevesi
  drawThreePointLighting(ctx, W, H, {
    keyX: vx,
    keyY: vy - 60,
    keyColor: "#fde68a",
    keyRadius: W * 0.76,
    keyAlpha: 0.16 + dawnProgress * 0.16,
    fillX: W * 0.2,
    fillY: H * 0.2,
    fillColor: "#60a5fa",
    fillRadius: W * 0.65,
    fillAlpha: 0.12 * (1 - dawnProgress * 0.45),
    rimX: vx,
    rimY: H * 0.78,
    rimColor: "#f59e0b",
    rimRadius: W * 0.6,
    rimAlpha: 0.14 + dawnProgress * 0.08,
  });

  drawDriftingDustAndSmoke(ctx, W, H, t, seed + 571, {
    mode: "desert_dust",
    color: "#d97706",
    secondaryColor: "#fef3c7",
    density: 0.68,
    windX: 28,
    riseSpeed: 7,
  });

  // v3 görsel denetim düzeltmesi: arch_frame yan kerpiç evleri kapattığı için temiz stone_parapet kullanılır
  drawForegroundFramingSilhouette(
    ctx,
    W,
    H,
    "stone_parapet",
    dollyX,
    "#0a070b",
    "#fbbf24"
  );

  drawColorTempGrade(ctx, W, H, -0.26 + dawnProgress * 0.64, 0.34);
}

/**
 * El Emeği Sinema Mekânı 02 (Görev #8):
 * Kâbe-i Muazzama & Mescid-i Harâm (3B İki-Kaçışlı Perspektif, Altın Kisve, Revaklar, Seher Huzmesi)
 * --------------------------------------------------------------------------------------------------
 * %100 Hanefî fıkhı & İslâm ahlâkı: sıfır insan, kuş veya canlı figürü; saf mimari heybet ve nur.
 */
function renderKaabaSanctuary3D(
  input: CinemaSceneInput,
  variant: "courtyard" | "sanctuary" | "fil571" | "foundations"
): void {
  const { ctx, W, H, t, p, seed, speakBoost } = input;
  const acts = sceneActs(p);
  const dawnProgress = clamp01(0.16 + acts.build * 0.5 + acts.climax * 0.34);
  const orbitX = (p - 0.5) * 26;
  const cx = W * 0.5 + orbitX * 0.28;
  const horizonY = H * 0.595; // ~1142px (merkez ve alt metin alanıyla uyumlu ufuk)

  // 1. KATMAN: Kutsal Gece -> Seher Şafağı Göğü + Yıldızlar + Semâvî Nur Hâlesi
  const zenithCol = variant === "fil571" ? "#050714" : "#060b1c";
  const midCol = dawnProgress > 0.55 ? "#1b2847" : "#0f1a33";
  const horCol = dawnProgress > 0.5 ? "#5c3621" : "#262030";
  drawAtmosphericSky(ctx, W, H, horizonY, zenithCol, midCol, horCol, "#05070e");
  drawStarfield(ctx, W, horizonY * 0.86, t, seed + 105, 88, clamp01(0.86 - dawnProgress * 0.45));

  // Kâbe'nin arkasından yükselen fotoğrafik şafak ve semâvî nur hâlesi (screen)
  drawScreenGlow(
    ctx,
    cx,
    horizonY - 125,
    30,
    W * (0.56 + dawnProgress * 0.22),
    "#fef3c7",
    "#f59e0b",
    0.22 + dawnProgress * 0.2 + speakBoost * 0.05,
    0.1 + dawnProgress * 0.11
  );

  // 2. KATMAN: Uzak Mekke Bazalt Dağ Halkası + Mescid-i Harâm Revakları & Zarif Minareler
  drawHorizonRidges(ctx, W, H, horizonY - 26, 3, seed + 571, "#1e1a28", "#0c0d16", orbitX * 0.35);

  // Sol ve sağ uzak Mescid-i Harâm ince Hicaz minareleri
  ctx.save();
  for (const side of [-1, 1]) {
    const mx = cx + side * (W * 0.37) + orbitX * 0.22;
    const mBase = horizonY - 10;
    const mTop = horizonY - 355;
    const mGrad = ctx.createLinearGradient(mx - 14, mTop, mx + 14, mBase);
    mGrad.addColorStop(0, "#191c2b");
    mGrad.addColorStop(0.5, "#0d101c");
    mGrad.addColorStop(1, "#070910");
    ctx.fillStyle = mGrad;
    ctx.fillRect(mx - 12, mTop + 42, 24, mBase - mTop - 42);
    // Külah & altın alem hilâli
    ctx.beginPath();
    ctx.moveTo(mx - 14, mTop + 44);
    ctx.lineTo(mx, mTop);
    ctx.lineTo(mx + 14, mTop + 44);
    ctx.closePath();
    ctx.fill();
    // İki şerefe balkonu + sıcak şerefe ışıkları
    for (const sy of [mTop + 105, mTop + 195]) {
      ctx.fillStyle = "#141826";
      ctx.fillRect(mx - 18, sy, 36, 9);
      ctx.strokeStyle = withAlpha("#fde68a", 0.55);
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(mx - 16, sy + 2);
      ctx.lineTo(mx + 16, sy + 2);
      ctx.stroke();
      drawScreenGlow(ctx, mx, sy + 4, 2, 34, "#fef3c7", "#f59e0b", 0.26, 0.1);
    }
    // Altın alem çubuğu
    ctx.strokeStyle = withAlpha("#fde68a", 0.72);
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.moveTo(mx, mTop);
    ctx.lineTo(mx, mTop - 22);
    ctx.stroke();
  }

  // Arka revak kemerleri (11 kemerli Mescid-i Harâm avlusu çevresi)
  const archCount = 11;
  const archSpan = (W + 120) / archCount;
  const revakTopY = horizonY - 122;
  ctx.fillStyle = "#0b0e18";
  ctx.fillRect(-60, revakTopY + 18, W + 120, 118);
  // Revak üstü küçük kubbeler + sıcak iç avlu kemerleri
  for (let a = 0; a < archCount; a++) {
    const ax = -60 + (a + 0.5) * archSpan + orbitX * 0.35;
    // Küçük revak kubbesi
    ctx.fillStyle = "#111524";
    ctx.beginPath();
    ctx.arc(ax, revakTopY + 20, archSpan * 0.34, Math.PI, 0);
    ctx.fill();
    ctx.strokeStyle = withAlpha("#fbbf24", 0.16 + dawnProgress * 0.12);
    ctx.lineWidth = 1.1;
    ctx.stroke();
    // Sivri revak kemeri boşluğu + sıcak kandil parıltısı
    tracePointedArch(ctx, ax, horizonY + 8, archSpan * 0.68, 86);
    ctx.fillStyle = "#060810";
    ctx.fill();
    const lampF = 0.8 + 0.2 * Math.sin(t * 3.1 + a * 1.4);
    drawScreenGlow(ctx, ax, horizonY - 40, 2, 28, "#fef3c7", "#f59e0b", 0.22 * lampF, 0.08 * lampF);
  }
  ctx.restore();

  drawAtmosphericDepthHaze(ctx, W, H, horizonY - 8, "#fbbf24", 0.14 + dawnProgress * 0.14, t, 9);

  // 3. KATMAN: Cilalı Mermer Mataf Avlusu + Eş-Merkezli Tavaf Halkaları + Kâbe Yansıması
  ctx.save();
  const floorG = ctx.createLinearGradient(0, horizonY, 0, H);
  floorG.addColorStop(0, "#151a28");
  floorG.addColorStop(0.32, "#0d111c");
  floorG.addColorStop(1, "#04060c");
  ctx.fillStyle = floorG;
  ctx.fillRect(0, horizonY, W, H - horizonY);

  // Eş-merkezli eliptik mermer tavaf kılavuz halkaları (saf geometrik mimari)
  const kBaseY = horizonY + 118;
  for (let r = 1; r <= 7; r++) {
    const rx = 185 + r * 86;
    const ry = 44 + r * 26;
    ctx.strokeStyle = withAlpha(r % 2 === 0 ? "#fde68a" : "#94a3b8", 0.06 + (1 - r / 9) * 0.08);
    ctx.lineWidth = r === 1 ? 2.0 : 1.25;
    ctx.beginPath();
    ctx.ellipse(cx, kBaseY + 16, rx, ry, 0, 0, Math.PI * 2);
    ctx.stroke();
  }

  // Mermer zeminde yumuşak altın Kâbe & şafak yansıması
  ctx.globalCompositeOperation = "screen";
  const reflG = ctx.createRadialGradient(cx, kBaseY + 88, 22, cx, kBaseY + 135, 340);
  reflG.addColorStop(0, withAlpha("#fde68a", 0.14 + dawnProgress * 0.12));
  reflG.addColorStop(0.55, withAlpha("#f59e0b", 0.06));
  reflG.addColorStop(1, "transparent");
  ctx.fillStyle = reflG;
  ctx.beginPath();
  ctx.ellipse(cx, kBaseY + 110, 310, 115, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // 4. KATMAN: GERÇEK 3B İKİ-KAÇIŞLI KÂBE-İ MUAZZAMA (Şadırvan, Hatîm, İpek Kisve, Altın Hizam, Bâb-ı Kâbe, Makam-ı İbrahim)
  const cornerX = cx - 26 + orbitX * 0.45; // Ön köşe (Hacerü'l-Esved köşesi hafif sola kayık 3B açı)
  const leftW = 148 - orbitX * 0.25;
  const rightW = 198 + orbitX * 0.25;
  const kHeight = 328;
  const topRiseL = 32;
  const topRiseR = 40;
  const botDropL = 34;
  const botDropR = 42;

  // Köşe koordinatları
  const cTopY = kBaseY - kHeight;
  const cBotY = kBaseY;
  const lX = cornerX - leftW;
  const lTopY = cTopY + topRiseL;
  const lBotY = cBotY - botDropL;
  const rX = cornerX + rightW;
  const rTopY = cTopY + topRiseR;
  const rBotY = cBotY - botDropR;

  // Hatîm (Hicr-i İsmail) sol yanda alçak yarım daire mermer duvarı
  ctx.save();
  ctx.strokeStyle = withAlpha("#cbd5e1", 0.34);
  ctx.lineWidth = 10;
  ctx.beginPath();
  ctx.ellipse(lX - 38, lBotY + 6, 72, 22, -0.06, Math.PI * 0.55, Math.PI * 1.55);
  ctx.stroke();
  ctx.strokeStyle = withAlpha("#fde68a", 0.22);
  ctx.lineWidth = 2;
  ctx.stroke();

  // Şadırvan (Kâbe'nin tabanındaki kademeli açık mermer kaide)
  ctx.fillStyle = "#1c2230";
  ctx.beginPath();
  ctx.moveTo(lX - 10, lBotY + 10);
  ctx.lineTo(cornerX, cBotY + 14);
  ctx.lineTo(rX + 10, rBotY + 10);
  ctx.lineTo(rX + 6, rBotY - 2);
  ctx.lineTo(cornerX, cBotY - 2);
  ctx.lineTo(lX - 6, lBotY - 2);
  ctx.closePath();
  ctx.fill();

  // Sol Yüzey (Gölge / Soğuk Çivit Dolgu Işığı Yüzeyi)
  const leftFaceG = ctx.createLinearGradient(lX, lTopY, cornerX, cBotY);
  leftFaceG.addColorStop(0, "#10131d");
  leftFaceG.addColorStop(0.55, "#080a10");
  leftFaceG.addColorStop(1, "#05060a");
  ctx.fillStyle = leftFaceG;
  ctx.beginPath();
  ctx.moveTo(lX, lTopY);
  ctx.lineTo(cornerX, cTopY);
  ctx.lineTo(cornerX, cBotY);
  ctx.lineTo(lX, lBotY);
  ctx.closePath();
  ctx.fill();

  // Sağ / Ön Yüzey (Şafak Ana Işığı Yüzeyi — Derin İpek Kisve Dokusu)
  const rightFaceG = ctx.createLinearGradient(cornerX, cTopY, rX, rBotY);
  rightFaceG.addColorStop(0, "#1a1924");
  rightFaceG.addColorStop(0.45, "#0e1018");
  rightFaceG.addColorStop(1, "#08090f");
  ctx.fillStyle = rightFaceG;
  ctx.beginPath();
  ctx.moveTo(cornerX, cTopY);
  ctx.lineTo(rX, rTopY);
  ctx.lineTo(rX, rBotY);
  ctx.lineTo(cornerX, cBotY);
  ctx.closePath();
  ctx.fill();

  // İpek Kisve hafif dikey dokuma kıvrımları (rüzgârda zarif nefes)
  for (let f = 1; f <= 7; f++) {
    const u = f / 8;
    const fx = cornerX + (rX - cornerX) * u;
    const fyTop = cTopY + (rTopY - cTopY) * u;
    const fyBot = cBotY + (rBotY - cBotY) * u;
    const wave = Math.sin(t * 1.4 + f * 0.9) * 0.025;
    ctx.strokeStyle = withAlpha("#fef3c7", 0.04 + Math.max(0, wave));
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(fx, fyTop + 6);
    ctx.lineTo(fx, fyBot - 6);
    ctx.stroke();
  }

  // Bakara 2:127 Temel Yükselişi varyantında tabanda ılık taş örgü ışık katmanı
  if (variant === "foundations") {
    const riseRatio = 0.22 + acts.build * 0.16;
    ctx.fillStyle = withAlpha("#b45309", 0.22);
    ctx.beginPath();
    ctx.moveTo(cornerX, cBotY);
    ctx.lineTo(rX, rBotY);
    ctx.lineTo(rX, rBotY - kHeight * riseRatio);
    ctx.lineTo(cornerX, cBotY - kHeight * riseRatio);
    ctx.closePath();
    ctx.fill();
  }

  // Altın Hizam Kuşağı (Her iki 3B yüzeyde tam perspektif açısıyla uzanan altın hat şeridi)
  const drawPerspectiveBand = (yFracTop: number, bandH: number, alphaL: number, alphaR: number) => {
    const yCL1 = cTopY + kHeight * yFracTop;
    const yCL2 = yCL1 + bandH;
    const yLL1 = lTopY + (lBotY - lTopY) * yFracTop;
    const yLL2 = yLL1 + bandH * 0.92;
    const yRL1 = rTopY + (rBotY - rTopY) * yFracTop;
    const yRL2 = yRL1 + bandH * 0.92;

    // Sol Hizam
    const gL = ctx.createLinearGradient(lX, yLL1, cornerX, yCL1);
    gL.addColorStop(0, withAlpha("#b45309", alphaL * 0.85));
    gL.addColorStop(1, withAlpha("#f59e0b", alphaL));
    ctx.fillStyle = gL;
    ctx.beginPath();
    ctx.moveTo(lX, yLL1);
    ctx.lineTo(cornerX, yCL1);
    ctx.lineTo(cornerX, yCL2);
    ctx.lineTo(lX, yLL2);
    ctx.closePath();
    ctx.fill();

    // Sağ/Ön Hizam (daha parlak altın yaldız)
    const gR = ctx.createLinearGradient(cornerX, yCL1, rX, yRL1);
    gR.addColorStop(0, withAlpha("#fef08a", alphaR));
    gR.addColorStop(0.55, withAlpha("#f59e0b", alphaR * 0.95));
    gR.addColorStop(1, withAlpha("#b45309", alphaR * 0.8));
    ctx.fillStyle = gR;
    ctx.beginPath();
    ctx.moveTo(cornerX, yCL1);
    ctx.lineTo(rX, yRL1);
    ctx.lineTo(rX, yRL2);
    ctx.lineTo(cornerX, yCL2);
    ctx.closePath();
    ctx.fill();
  };

  const hizamGlow = 0.72 + dawnProgress * 0.24;
  drawPerspectiveBand(0.24, 24, 0.58 * hizamGlow, 0.88 * hizamGlow);
  drawPerspectiveBand(0.325, 5, 0.42 * hizamGlow, 0.72 * hizamGlow);

  // Hizam altında zarif altın kartuş (Samadiyya) madalyonları
  for (let m = 0; m < 3; m++) {
    const u = 0.2 + m * 0.3;
    const mx = cornerX + (rX - cornerX) * u;
    const my = cTopY + (rTopY - cTopY) * u + kHeight * 0.44;
    ctx.strokeStyle = withAlpha("#fde68a", 0.58 * hizamGlow);
    ctx.lineWidth = 1.6;
    ctx.strokeRect(mx - 14, my - 9, 28, 18);
  }

  // Bâb-ı Kâbe (Altın Kapı & Sitâre Perdesi — ön sağ yüzde)
  const dU1 = 0.22;
  const dU2 = 0.46;
  const dx1 = cornerX + (rX - cornerX) * dU1;
  const dx2 = cornerX + (rX - cornerX) * dU2;
  const dTop1 = cTopY + (rTopY - cTopY) * dU1 + kHeight * 0.46;
  const dTop2 = cTopY + (rTopY - cTopY) * dU2 + kHeight * 0.46;
  const dBot1 = cBotY + (rBotY - cBotY) * dU1 - 36;
  const dBot2 = cBotY + (rBotY - cBotY) * dU2 - 36;
  const doorG = ctx.createLinearGradient(dx1, dTop1, dx2, dBot2);
  doorG.addColorStop(0, "#fef3c7");
  doorG.addColorStop(0.35, "#d97706");
  doorG.addColorStop(0.75, "#92400e");
  doorG.addColorStop(1, "#f59e0b");
  ctx.fillStyle = doorG;
  ctx.beginPath();
  ctx.moveTo(dx1, dTop1);
  ctx.lineTo(dx2, dTop2);
  ctx.lineTo(dx2, dBot2);
  ctx.lineTo(dx1, dBot1);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = withAlpha("#fef3c7", 0.65);
  ctx.lineWidth = 1.4;
  ctx.stroke();

  // Hacerü'l-Esved (Ön köşede gümüş çerçeveli zarif niş parıltısı)
  const heY = cBotY - 82;
  ctx.fillStyle = "#e2e8f0";
  ctx.beginPath();
  ctx.ellipse(cornerX + 4, heY, 7, 11, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#090b10";
  ctx.beginPath();
  ctx.ellipse(cornerX + 4, heY, 4.2, 7.2, 0, 0, Math.PI * 2);
  ctx.fill();

  // Üst dam kenarı ince şafak rim-light çizgisi
  ctx.strokeStyle = withAlpha("#fde68a", 0.34 + dawnProgress * 0.34);
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  ctx.moveTo(lX, lTopY);
  ctx.lineTo(cornerX, cTopY);
  ctx.lineTo(rX, rTopY);
  ctx.stroke();

  // Makam-ı İbrahim (sağ orta avluda zarif altın kafes kubbe)
  const mqX = rX + 115;
  const mqY = rBotY + 34;
  ctx.fillStyle = "#1a1714";
  ctx.fillRect(mqX - 16, mqY - 46, 32, 46);
  ctx.fillStyle = withAlpha("#f59e0b", 0.8);
  ctx.beginPath();
  ctx.arc(mqX, mqY - 46, 16, Math.PI, 0);
  ctx.fill();
  drawScreenGlow(ctx, mqX, mqY - 36, 4, 48, "#fef3c7", "#f59e0b", 0.28, 0.1);
  ctx.restore();

  // 5. KATMAN: Semâdan Kâbe'ye İnen 3 Çapraz Seher Nur Huzmesi + 2 Ön Revak Kandili
  const beamA = 0.08 + dawnProgress * 0.13 + speakBoost * 0.03;
  drawVolumetricShaft(ctx, cx - 120, 0, 140, cx - 10, kBaseY + 90, 320, "#fef3c7", beamA);
  drawVolumetricShaft(ctx, cx + 60, 0, 175, cx + 110, kBaseY + 120, 380, "#fde68a", beamA * 0.9);
  drawVolumetricShaft(ctx, cx + 220, 0, 120, cx + 270, kBaseY + 70, 260, "#f59e0b", beamA * 0.65);

  drawHangingLantern(ctx, W * 0.14 + orbitX * 0.6, H * 0.08, 155, 0.9, t, 1.1, "#fde68a");
  drawHangingLantern(ctx, W * 0.86 + orbitX * 0.6, H * 0.08, 150, 0.9, t, 3.7, "#fbbf24");

  // 6. KATMAN: 3-Nokta Sinema Işığı + Yükselen Altın Nur Zerreleri + Ön-Plan Revak Sütunları
  drawThreePointLighting(ctx, W, H, {
    keyX: cx + 180,
    keyY: horizonY - 220,
    keyColor: "#fde68a",
    keyRadius: W * 0.78,
    keyAlpha: 0.16 + dawnProgress * 0.14,
    fillX: W * 0.18,
    fillY: H * 0.24,
    fillColor: "#60a5fa",
    fillRadius: W * 0.62,
    fillAlpha: 0.12,
    rimX: cx,
    rimY: cTopY - 20,
    rimColor: "#fef3c7",
    rimRadius: W * 0.52,
    rimAlpha: 0.16 + dawnProgress * 0.1,
  });

  drawDriftingDustAndSmoke(ctx, W, H, t, seed + 127, {
    mode: "sacred_motes",
    color: "#fbbf24",
    secondaryColor: "#fef3c7",
    density: 0.62,
    windX: 8,
    riseSpeed: 22,
  });

  drawForegroundFramingSilhouette(ctx, W, H, "courtyard_columns", orbitX, "#060811", "#fde68a");
  drawColorTempGrade(ctx, W, H, -0.18 + dawnProgress * 0.52, 0.34);
}

/**
 * El Emeği Sinema Mekânı 03 (Görev #9):
 * Hira Mağarası & Nur Dağı (Mağara İçi Kaya Çerçevesi, Uzak Mekke Vadisi, İlk Vahiy Şafağı)
 * -----------------------------------------------------------------------------------------
 * %100 Hanefî fıkhı & İslâm ahlâkı: sıfır insan/melek/hayvan figürü; mağara içinden
 * uzak Mekke vadisine ve Kâbe yönüne açılan sükûnet dolu ilk vahiy şafağı.
 */
function renderHiraCaveNurMountain(input: CinemaSceneInput, isIqraVariant: boolean): void {
  const { ctx, W, H, t, p, seed, speakBoost } = input;
  const acts = sceneActs(p);
  const dawnProgress = clamp01((isIqraVariant ? 0.24 : 0.16) + acts.build * 0.46 + acts.climax * 0.36);
  const glideX = (p - 0.5) * 24;
  const vx = W * 0.5 + glideX * 0.22;
  const horizonY = H * 0.56;

  // 1. KATMAN: Kadir Gecesi -> İlk Vahiy Şafağı Göğü + Yıldızlar + İnce Ramazan Hilâli
  const zenithCol = dawnProgress > 0.55 ? "#091228" : "#040714";
  const midCol = dawnProgress > 0.55 ? "#1c2c52" : "#0e1a36";
  const horCol = dawnProgress > 0.5 ? "#7a4422" : "#30212b";
  drawAtmosphericSky(ctx, W, H, horizonY + 45, zenithCol, midCol, horCol, "#060509");
  drawStarfield(ctx, W, horizonY * 0.88, t, seed + 961, 92, clamp01(0.88 - dawnProgress * 0.48));

  // Mağara açıklığının üst sağında ince Ramazan hilâli
  const moonX = W * 0.61 + glideX * 0.1;
  const moonY = H * 0.23;
  drawScreenGlow(ctx, moonX, moonY, 5, 82, "#fef3c7", "#93c5fd", 0.2 * (1 - dawnProgress * 0.35), 0.08);
  ctx.save();
  ctx.fillStyle = withAlpha("#fef3c7", 0.78 - dawnProgress * 0.3);
  ctx.beginPath();
  ctx.arc(moonX, moonY, 15, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = zenithCol;
  ctx.beginPath();
  ctx.arc(moonX + 6.5, moonY - 3, 13.8, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // Ufuk çizgisinden yükselen İlk Vahiy Şafak Hâlesi (fotoğrafik screen)
  drawScreenGlow(
    ctx,
    vx,
    horizonY - 22,
    24,
    W * (0.52 + dawnProgress * 0.25),
    "#fef3c7",
    "#f59e0b",
    0.24 + dawnProgress * 0.26 + speakBoost * 0.05,
    0.1 + dawnProgress * 0.14
  );

  // 2. KATMAN: Uzak Mekke Vadisi, 4 Katmanlı Hicaz Bazalt Tepeleri & Vadi Işıkları
  drawHorizonRidges(ctx, W, H, horizonY + 18, 4, seed + 96, "#231a24", "#0e0b11", glideX * 0.32);

  // Uzak vadide gece kandil noktaları ve Kâbe yönündeki mütevazı uzak siluet
  ctx.save();
  for (let k = 0; k < 22; k++) {
    const u = ((k * 73 + seed) % 100) / 100;
    const lx = W * (0.28 + u * 0.44) + glideX * 0.24;
    const ly = horizonY + 56 + ((k * 37) % 68);
    const flk = 0.45 + 0.55 * Math.sin(t * 2.7 + k * 1.3);
    ctx.fillStyle = withAlpha("#fbbf24", flk * 0.42);
    ctx.beginPath();
    ctx.arc(lx, ly, 1.3 + (k % 2) * 0.6, 0, Math.PI * 2);
    ctx.fill();
  }
  // Uzak Mekke vadisinin kalbinde Kâbe yönü silueti + ince altın nokta
  const farKaabaX = vx;
  const farKaabaY = horizonY + 72;
  ctx.fillStyle = "#07080d";
  ctx.fillRect(farKaabaX - 10, farKaabaY - 12, 20, 14);
  ctx.fillStyle = withAlpha("#fde68a", 0.55 + dawnProgress * 0.3);
  ctx.fillRect(farKaabaX - 10, farKaabaY - 8, 20, 2);
  drawScreenGlow(ctx, farKaabaX, farKaabaY - 6, 3, 46, "#fef3c7", "#f59e0b", 0.24 + dawnProgress * 0.12, 0.08);
  ctx.restore();

  // Vadi ile mağara ağzı arasında sıcak hava perspektifi sisi
  drawAtmosphericDepthHaze(ctx, W, H, horizonY + 46, "#f59e0b", 0.18 + dawnProgress * 0.16, t, 8);

  // 3. KATMAN: Hira Mağarası İç Taş Zemini & Basamaklı Bazalt Kaya Eşiği
  ctx.save();
  const floorTopY = H * 0.725;
  const floorG = ctx.createLinearGradient(0, floorTopY, 0, H);
  floorG.addColorStop(0, "#1c1518");
  floorG.addColorStop(0.28, "#120d11");
  floorG.addColorStop(1, "#050408");
  ctx.fillStyle = floorG;
  ctx.beginPath();
  ctx.moveTo(0, floorTopY + 34);
  ctx.quadraticCurveTo(W * 0.26, floorTopY + 8, W * 0.5, floorTopY);
  ctx.quadraticCurveTo(W * 0.76, floorTopY + 12, W, floorTopY + 38);
  ctx.lineTo(W, H);
  ctx.lineTo(0, H);
  ctx.closePath();
  ctx.fill();

  // Kaya zemininde şafak ışığını yakalayan katmanlı bazalt yüzeyler
  ctx.globalCompositeOperation = "screen";
  const floorGlow = ctx.createRadialGradient(vx, floorTopY + 48, 20, vx, floorTopY + 140, 390);
  floorGlow.addColorStop(0, withAlpha("#fde68a", 0.16 + dawnProgress * 0.2));
  floorGlow.addColorStop(0.55, withAlpha("#f59e0b", 0.07 + dawnProgress * 0.08));
  floorGlow.addColorStop(1, "transparent");
  ctx.fillStyle = floorGlow;
  ctx.beginPath();
  ctx.ellipse(vx, floorTopY + 125, 360, 140, 0, 0, Math.PI * 2);
  ctx.fill();

  // Doğal bazalt taş çatlak ve kademe çizgileri
  ctx.globalCompositeOperation = "source-over";
  for (let r = 0; r < 6; r++) {
    const ry = floorTopY + 26 + r * 68;
    ctx.strokeStyle = withAlpha("#f59e0b", 0.05 + dawnProgress * 0.06 * (1 - r * 0.12));
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(W * 0.18, ry + 12);
    ctx.quadraticCurveTo(vx, ry - 10, W * 0.82, ry + 14);
    ctx.stroke();
  }
  ctx.restore();

  // 4. KATMAN: Mağara Ağzından İçeriye Süzülen 3 Hacimsel İlk Vahiy Şafak Huzmesi
  const beamA = 0.09 + dawnProgress * 0.15 + speakBoost * 0.03;
  drawVolumetricShaft(ctx, vx - 70, H * 0.14, 150, W * 0.34, H * 0.96, 330, "#fef3c7", beamA);
  drawVolumetricShaft(ctx, vx + 35, H * 0.16, 175, W * 0.56, H * 0.98, 390, "#fde68a", beamA * 0.92);
  drawVolumetricShaft(ctx, vx + 115, H * 0.2, 115, W * 0.76, H * 0.92, 260, "#f59e0b", beamA * 0.65);

  // 5. KATMAN: Orta-Plan Kaya Tüneli Kalınlığı (Şafak Kenar Işıklı İç Kaya Kaburgası)
  ctx.save();
  const midPx = glideX * 0.65;
  ctx.fillStyle = "#161117";
  // Sol orta kaya duvarı (mağaranın derinliğini gösterir)
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.lineTo(W * 0.32 + midPx, 0);
  ctx.bezierCurveTo(W * 0.22 + midPx, H * 0.24, W * 0.27 + midPx, H * 0.5, W * 0.22 + midPx, H * 0.75);
  ctx.lineTo(W * 0.33 + midPx, H);
  ctx.lineTo(0, H);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = withAlpha("#fbbf24", 0.22 + dawnProgress * 0.26);
  ctx.lineWidth = 2.4;
  ctx.stroke();

  // Sağ orta kaya duvarı
  ctx.beginPath();
  ctx.moveTo(W, 0);
  ctx.lineTo(W * 0.68 + midPx, 0);
  ctx.bezierCurveTo(W * 0.78 + midPx, H * 0.26, W * 0.72 + midPx, H * 0.52, W * 0.79 + midPx, H * 0.76);
  ctx.lineTo(W * 0.67 + midPx, H);
  ctx.lineTo(W, H);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = withAlpha("#f59e0b", 0.2 + dawnProgress * 0.24);
  ctx.lineWidth = 2.2;
  ctx.stroke();

  // Sol kaya rafında sessizce yanan tek toprak zeytinyağı kandili (saf nesne, sıfır figür)
  const lampX = W * 0.245 + midPx;
  const lampY = H * 0.715;
  const flk = 0.84 + 0.16 * Math.sin(t * 5.8 + 1.2);
  drawScreenGlow(ctx, lampX + 12, lampY - 8, 4, 88 * flk, "#fef3c7", "#f59e0b", 0.34 * flk, 0.14 * flk);
  ctx.fillStyle = "#2b1c14";
  ctx.beginPath();
  ctx.ellipse(lampX + 10, lampY, 16, 7, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = withAlpha("#fef3c7", 0.9 * flk);
  ctx.beginPath();
  ctx.ellipse(lampX + 14, lampY - 9, 4.2, 8.5 * flk, 0.08, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // 6. KATMAN: 3-Nokta Sinema Işığı + Mağara Sükûnetinde Süzülen Altın Toz + Ön-Plan Kaya Ağzı DOF Çerçevesi
  drawThreePointLighting(ctx, W, H, {
    keyX: vx,
    keyY: H * 0.38,
    keyColor: "#fef3c7",
    keyRadius: W * 0.72,
    keyAlpha: 0.16 + dawnProgress * 0.16,
    fillX: W * 0.22,
    fillY: H * 0.68,
    fillColor: "#60a5fa",
    fillRadius: W * 0.52,
    fillAlpha: 0.1,
    rimX: vx,
    rimY: horizonY,
    rimColor: "#fbbf24",
    rimRadius: W * 0.58,
    rimAlpha: 0.18 + dawnProgress * 0.1,
  });

  drawDriftingDustAndSmoke(ctx, W, H, t, seed + 961, {
    mode: "sacred_motes",
    color: "#fde68a",
    secondaryColor: "#fef3c7",
    density: 0.65,
    windX: 9,
    riseSpeed: 16,
  });

  drawForegroundFramingSilhouette(ctx, W, H, "cave_mouth", glideX, "#050408", "#fbbf24");
  drawColorTempGrade(ctx, W, H, -0.22 + dawnProgress * 0.6, 0.38);
}

/**
 * El Emeği Sinema Mekânı 04 (Görev #10):
 * Medine-i Münevvere & Kubbe-i Hadrâ (Hurmalık Silueti, Yeşil Kubbe Nuru, Kandil Avizeleri)
 * ------------------------------------------------------------------------------------------
 * %100 Hanefî fıkhı & İslâm ahlâkı: sıfır insan/kuş/canlı figürü; Ravza huzuru, Kubbe-i Hadrâ,
 * Cebel-i Uhud ufku, Medine hurmalıkları ve pirinç kandil avizeleriyle saf mimari sinema.
 */
function renderMedinaGreenDome(
  input: CinemaSceneInput,
  variant: "green_dome" | "quba" | "medina_alley"
): void {
  const { ctx, W, H, t, p, seed, speakBoost } = input;
  const acts = sceneActs(p);
  const dawnProgress = clamp01(0.2 + acts.build * 0.48 + acts.climax * 0.32);
  const panX = (p - 0.5) * 24;
  const cx = W * 0.5 + panX * 0.28;
  const horizonY = H * 0.605;
  const isQuba = variant === "quba";

  // 1. KATMAN: Ravza Zümrüt-Gecesi -> Altın Medine Seheri Gökyüzü + Yıldızlar + Kubbe Hâlesi
  const zenithCol = isQuba ? "#081426" : "#041214";
  const midCol = dawnProgress > 0.55 ? "#133538" : "#0a2227";
  const horCol = dawnProgress > 0.5 ? "#694626" : "#213330";
  drawAtmosphericSky(ctx, W, H, horizonY, zenithCol, midCol, horCol, "#040a0c");
  drawStarfield(ctx, W, horizonY * 0.85, t, seed + 622, 82, clamp01(0.84 - dawnProgress * 0.46));

  // Kubbe-i Hadrâ arkasından yayılan zümrüt-altın şafak nuru (fotoğrafik screen)
  drawScreenGlow(
    ctx,
    cx,
    horizonY - 150,
    28,
    W * (0.58 + dawnProgress * 0.22),
    "#fef3c7",
    isQuba ? "#f59e0b" : "#10b981",
    0.22 + dawnProgress * 0.2 + speakBoost * 0.05,
    0.1 + dawnProgress * 0.12
  );

  // 2. KATMAN: Uzak Cebel-i Uhud Silueti + İki Yanda Salınan Medine Hurmalık Bahçeleri
  drawHorizonRidges(ctx, W, H, horizonY - 24, 3, seed + 625, "#152524", "#081213", panX * 0.32);

  // Sol ve sağ orta-plan Medine hurmalık siluetleri (saf botanik siluet)
  ctx.save();
  const palmPositions = [
    { x: W * 0.09, s: 0.95 },
    { x: W * 0.17, s: 0.78 },
    { x: W * 0.83, s: 0.8 },
    { x: W * 0.91, s: 0.96 },
  ];
  for (let idxP = 0; idxP < palmPositions.length; idxP++) {
    const pp = palmPositions[idxP];
    const px = pp.x + panX * (0.35 + (idxP % 2) * 0.15);
    const trunkH = 220 * pp.s;
    const baseY = horizonY + 12;
    const sway = Math.sin(t * 0.9 + idxP * 1.4) * 7 * pp.s;
    const topX = px + (px < W * 0.5 ? 14 : -14) * pp.s + sway;
    const topY = baseY - trunkH;

    // Gövde
    ctx.strokeStyle = "#061011";
    ctx.lineWidth = 10 * pp.s;
    ctx.beginPath();
    ctx.moveTo(px, baseY);
    ctx.quadraticCurveTo(px + sway * 0.4, baseY - trunkH * 0.5, topX, topY);
    ctx.stroke();

    // 7 yayvan hurma dalı
    ctx.lineWidth = 3.2 * pp.s;
    for (let f = 0; f < 7; f++) {
      const ang = -Math.PI + (f / 6) * Math.PI + Math.sin(t * 1.1 + f) * 0.04;
      const len = (62 + (f % 3) * 14) * pp.s;
      const ex = topX + Math.cos(ang) * len;
      const ey = topY + Math.sin(ang) * len + 26 * pp.s;
      ctx.beginPath();
      ctx.moveTo(topX, topY);
      ctx.quadraticCurveTo(topX + Math.cos(ang) * len * 0.55, topY + Math.sin(ang) * len * 0.4 - 10, ex, ey);
      ctx.stroke();
    }
  }
  ctx.restore();

  drawAtmosphericDepthHaze(ctx, W, H, horizonY - 8, isQuba ? "#fbbf24" : "#34d399", 0.15 + dawnProgress * 0.13, t, 8);

  // 3. KATMAN: Mescid-i Nebevî & Kubbe-i Hadrâ (veya Kubâ) + İki Zarif Minare + 9 Kemerli Avlu Cephesi
  ctx.save();
  const baseArchY = horizonY + 14;
  const facadeTopY = horizonY - 128;

  // İki yan zarif Medine minaresi
  for (const side of [-1, 1]) {
    const mx = cx + side * 295 + panX * 0.34;
    const mTop = horizonY - 405;
    const mGrad = ctx.createLinearGradient(mx - 16, mTop, mx + 16, baseArchY);
    mGrad.addColorStop(0, isQuba ? "#d6cfc2" : "#223030");
    mGrad.addColorStop(0.45, isQuba ? "#6e685f" : "#111c1e");
    mGrad.addColorStop(1, "#070d0f");
    ctx.fillStyle = mGrad;
    ctx.fillRect(mx - 13, mTop + 56, 26, baseArchY - mTop - 56);
    // Külah
    ctx.beginPath();
    ctx.moveTo(mx - 15, mTop + 58);
    ctx.lineTo(mx, mTop);
    ctx.lineTo(mx + 15, mTop + 58);
    ctx.closePath();
    ctx.fill();
    // 3 zarif şerefe + kandil şeridi
    for (const sy of [mTop + 112, mTop + 195, mTop + 278]) {
      ctx.fillStyle = "#162426";
      ctx.fillRect(mx - 20, sy, 40, 10);
      ctx.strokeStyle = withAlpha("#fde68a", 0.62);
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(mx - 18, sy + 2);
      ctx.lineTo(mx + 18, sy + 2);
      ctx.stroke();
      drawScreenGlow(ctx, mx, sy + 4, 2, 38, "#fef3c7", "#fbbf24", 0.25, 0.09);
    }
    // Altın alem hilâli
    ctx.strokeStyle = withAlpha("#fde68a", 0.8);
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(mx, mTop);
    ctx.lineTo(mx, mTop - 24);
    ctx.stroke();
  }

  // Ana Kubbe-i Hadrâ (3B küresel zümrüt gölgeleme + sağdan vuran sıcak şafak kenar ışığı)
  const domeR = variant === "medina_alley" ? 132 : 162;
  const domeBaseY = facadeTopY + 12;
  const domeGrad = ctx.createRadialGradient(
    cx + domeR * 0.34,
    domeBaseY - domeR * 0.56,
    14,
    cx - domeR * 0.12,
    domeBaseY - domeR * 0.25,
    domeR * 1.28
  );
  if (isQuba) {
    domeGrad.addColorStop(0, "#fef3c7");
    domeGrad.addColorStop(0.35, "#cbd5e1");
    domeGrad.addColorStop(0.75, "#475569");
    domeGrad.addColorStop(1, "#1e293b");
  } else {
    domeGrad.addColorStop(0, "#6ee7b7");
    domeGrad.addColorStop(0.28, "#10b981");
    domeGrad.addColorStop(0.68, "#065f46");
    domeGrad.addColorStop(1, "#022c22");
  }

  // Kubbe kasnağı (pencereli silindirik alt bant)
  ctx.fillStyle = isQuba ? "#334155" : "#0b2422";
  ctx.fillRect(cx - domeR * 0.98, domeBaseY - 26, domeR * 1.96, 30);
  // Kubbe gövdesi (sivri Medine kubbe profili)
  ctx.fillStyle = domeGrad;
  ctx.beginPath();
  ctx.moveTo(cx - domeR, domeBaseY - 22);
  ctx.bezierCurveTo(
    cx - domeR * 1.02,
    domeBaseY - domeR * 0.92,
    cx - domeR * 0.38,
    domeBaseY - domeR * 1.16,
    cx,
    domeBaseY - domeR * 1.24
  );
  ctx.bezierCurveTo(
    cx + domeR * 0.38,
    domeBaseY - domeR * 1.16,
    cx + domeR * 1.02,
    domeBaseY - domeR * 0.92,
    cx + domeR,
    domeBaseY - 22
  );
  ctx.closePath();
  ctx.fill();

  // Kubbe sırtına vuran sıcak altın şafak konturu
  ctx.strokeStyle = withAlpha("#fde68a", 0.32 + dawnProgress * 0.36);
  ctx.lineWidth = 2.4;
  ctx.stroke();

  // Kubbe-i Hadrâ altın alemi & hilâl tacı
  const apexY = domeBaseY - domeR * 1.24;
  ctx.strokeStyle = "#fde68a";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(cx, apexY);
  ctx.lineTo(cx, apexY - 56);
  ctx.stroke();
  for (const [dy, rad] of [[14, 6], [28, 4.5], [40, 3.5]]) {
    ctx.fillStyle = "#fef08a";
    ctx.beginPath();
    ctx.arc(cx, apexY - dy, rad, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.beginPath();
  ctx.arc(cx, apexY - 64, 10, 0.35, Math.PI * 1.85);
  ctx.stroke();

  // Kubbe kasnağındaki sıcak ışıklı küçük pencereler
  for (let w = -4; w <= 4; w++) {
    const wx = cx + w * (domeR * 0.19);
    ctx.fillStyle = withAlpha("#fde68a", 0.65);
    ctx.beginPath();
    ctx.arc(wx, domeBaseY - 12, 4.2, Math.PI, 0);
    ctx.fillRect(wx - 4.2, domeBaseY - 12, 8.4, 9);
    ctx.fill();
  }

  // İki yan yardımcı kubbe (Kubâ ve Mescid-i Nebevî dengesi)
  for (const side of [-1, 1]) {
    const sx = cx + side * (domeR * 1.42);
    const sr = domeR * 0.44;
    ctx.fillStyle = isQuba ? "#475569" : "#064e3b";
    ctx.beginPath();
    ctx.arc(sx, domeBaseY - 4, sr, Math.PI, 0);
    ctx.fill();
    ctx.strokeStyle = withAlpha("#fde68a", 0.25);
    ctx.lineWidth = 1.4;
    ctx.stroke();
  }

  // Alt Mescid Revak Cephesi (9 sivri kemer + içeriden taşan sıcak Ravza kandil ışığı)
  const facadeW = W * 0.88;
  const facadeLeft = cx - facadeW * 0.5;
  ctx.fillStyle = isQuba ? "#1a2230" : "#09181a";
  ctx.fillRect(facadeLeft, facadeTopY, facadeW, baseArchY - facadeTopY);
  ctx.strokeStyle = withAlpha("#fde68a", 0.28);
  ctx.lineWidth = 2;
  ctx.strokeRect(facadeLeft, facadeTopY, facadeW, 8);

  const archN = 9;
  const archW = facadeW / archN;
  for (let a = 0; a < archN; a++) {
    const ax = facadeLeft + (a + 0.5) * archW;
    const isCenterDoor = a === 4;
    tracePointedArch(ctx, ax, baseArchY, archW * (isCenterDoor ? 0.78 : 0.66), isCenterDoor ? 104 : 84);
    ctx.fillStyle = isCenterDoor ? "#1a140d" : "#050d0f";
    ctx.fill();
    ctx.strokeStyle = withAlpha("#fde68a", isCenterDoor ? 0.52 : 0.22);
    ctx.lineWidth = isCenterDoor ? 2 : 1.2;
    ctx.stroke();
    const fl = 0.82 + 0.18 * Math.sin(t * 2.9 + a * 1.1);
    drawScreenGlow(ctx, ax, baseArchY - 42, 3, isCenterDoor ? 58 : 34, "#fef3c7", "#f59e0b", (isCenterDoor ? 0.34 : 0.22) * fl, 0.09);
  }
  ctx.restore();

  // 4. KATMAN: Cilalı Mermer Ravza Avlusu + Perspektif Hattı + Zümrüt-Altın Yansıma
  ctx.save();
  const floorG = ctx.createLinearGradient(0, baseArchY, 0, H);
  floorG.addColorStop(0, "#102124");
  floorG.addColorStop(0.38, "#081215");
  floorG.addColorStop(1, "#030709");
  ctx.fillStyle = floorG;
  ctx.fillRect(0, baseArchY, W, H - baseArchY);

  // Perspektif mermer avlu çizgileri
  for (let k = -5; k <= 5; k++) {
    ctx.strokeStyle = withAlpha("#34d399", 0.08);
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(cx + k * 48, baseArchY);
    ctx.lineTo(cx + k * 195, H);
    ctx.stroke();
  }
  for (let r = 1; r <= 7; r++) {
    const u = (r / 7) ** 1.65;
    const ry = baseArchY + u * (H - baseArchY);
    ctx.strokeStyle = withAlpha("#fde68a", 0.05 + u * 0.05);
    ctx.lineWidth = 1 + u * 1.1;
    ctx.beginPath();
    ctx.moveTo(0, ry);
    ctx.lineTo(W, ry);
    ctx.stroke();
  }

  // Avlu mermerinde Kubbe-i Hadrâ zümrüt-altın yansıması
  ctx.globalCompositeOperation = "screen";
  const refl = ctx.createRadialGradient(cx, baseArchY + 120, 24, cx, baseArchY + 150, 340);
  refl.addColorStop(0, withAlpha(isQuba ? "#fde68a" : "#34d399", 0.16 + dawnProgress * 0.1));
  refl.addColorStop(0.55, withAlpha("#f59e0b", 0.07));
  refl.addColorStop(1, "transparent");
  ctx.fillStyle = refl;
  ctx.beginPath();
  ctx.ellipse(cx, baseArchY + 135, 310, 120, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // 5. KATMAN: 3 Çapraz Medine Seher Huzmesi + 3 Pirinç Kandil Avizesi
  const rayA = 0.08 + dawnProgress * 0.12 + speakBoost * 0.03;
  drawVolumetricShaft(ctx, cx + 190, 0, 150, cx - 80, H * 0.96, 320, "#fef3c7", rayA);
  drawVolumetricShaft(ctx, cx + 320, 0, 140, cx + 90, H * 0.94, 300, "#6ee7b7", rayA * 0.72);
  drawVolumetricShaft(ctx, cx - 120, 0, 120, cx - 220, H * 0.9, 240, "#fde68a", rayA * 0.6);

  drawHangingLantern(ctx, W * 0.18 + panX * 0.55, H * 0.04, 165, 0.92, t, 0.7, "#fde68a");
  drawHangingLantern(ctx, W * 0.5 + panX * 0.4, H * 0.01, 108, 0.76, t, 2.3, "#6ee7b7");
  drawHangingLantern(ctx, W * 0.82 + panX * 0.55, H * 0.04, 160, 0.92, t, 4.1, "#fbbf24");

  // 6. KATMAN: 3-Nokta Sinema Işığı + Zümrüt-Altın Nur Zerreleri + Ön-Plan Hurma Dalları DOF
  drawThreePointLighting(ctx, W, H, {
    keyX: cx + 220,
    keyY: horizonY - 260,
    keyColor: "#fde68a",
    keyRadius: W * 0.76,
    keyAlpha: 0.15 + dawnProgress * 0.14,
    fillX: cx - 200,
    fillY: horizonY - 120,
    fillColor: isQuba ? "#93c5fd" : "#10b981",
    fillRadius: W * 0.62,
    fillAlpha: 0.14,
    rimX: cx,
    rimY: apexY,
    rimColor: "#fef3c7",
    rimRadius: W * 0.5,
    rimAlpha: 0.16 + dawnProgress * 0.1,
  });

  drawDriftingDustAndSmoke(ctx, W, H, t, seed + 622, {
    mode: "sacred_motes",
    color: isQuba ? "#fde68a" : "#34d399",
    secondaryColor: "#fef3c7",
    density: 0.64,
    windX: 10,
    riseSpeed: 20,
  });

  drawForegroundFramingSilhouette(ctx, W, H, "palm_fronds", panX, "#040c0d", "#6ee7b7");
  drawColorTempGrade(ctx, W, H, -0.14 + dawnProgress * 0.48, 0.34);
}

/**
 * v3 Görsel Denetim Düzeltmesi (Görev #13):
 * Özgün Medine Kandilli Hurmalık Sokağı (`bg_medina_alley`)
 * Geniş Kubbe-i Hadrâ kadrajından tamamen farklı, kemerli Medine avlusu ve
 * kandilli sokak perspektifinin ucunda uzaktan parlayan küçük yeşil kubbe kompozisyonu.
 */
function renderMedinaLanternAlley(input: CinemaSceneInput): void {
  const { ctx, W, H, t, p, seed, speakBoost } = input;
  const acts = sceneActs(p);
  const glowProg = clamp01(0.24 + acts.build * 0.44 + acts.climax * 0.32);
  const dollyX = (p - 0.5) * 26;
  const vx = W * 0.5 + dollyX * 0.22;
  const vy = H * 0.55;

  drawAtmosphericSky(ctx, W, H, vy + 40, "#041418", "#0d2930", "#3d3324", "#060a0d");
  drawStarfield(ctx, W, vy * 0.85, t, seed + 623, 74, 0.72);
  drawScreenGlow(ctx, vx, vy - 30, 18, W * 0.46, "#6ee7b7", "#fbbf24", 0.24 + glowProg * 0.16 + speakBoost * 0.04, 0.1);

  // Uzak sokak ucunda küçük Kubbe-i Hadrâ silueti + ince minare (geniş plandan tamamen ayrı)
  ctx.save();
  ctx.fillStyle = "#065f46";
  ctx.beginPath();
  ctx.arc(vx, vy + 8, 56, Math.PI, 0);
  ctx.fill();
  ctx.strokeStyle = withAlpha("#fde68a", 0.42);
  ctx.lineWidth = 1.8;
  ctx.stroke();
  ctx.fillStyle = "#0c1d20";
  ctx.fillRect(vx + 76, vy - 115, 11, 125);
  ctx.restore();

  // Taş döşeli Medine sokağı zemini ve sıcak zümrüt-altın kandil yansımaları
  ctx.save();
  const roadG = ctx.createLinearGradient(0, vy, 0, H);
  roadG.addColorStop(0, "#1c2725");
  roadG.addColorStop(0.4, "#101819");
  roadG.addColorStop(1, "#05090b");
  ctx.fillStyle = roadG;
  ctx.beginPath();
  ctx.moveTo(vx - 88, vy + 10);
  ctx.lineTo(vx + 88, vy + 10);
  ctx.lineTo(W + 100, H);
  ctx.lineTo(-100, H);
  ctx.closePath();
  ctx.fill();
  ctx.restore();

  // Sol ve sağda 5 kademeli Medine kerpiç avlu duvarları + kemerli kapılar + üstte sarkan hurma dalları
  for (let tier = 0; tier < 5; tier++) {
    const d = tier / 4;
    const ed = d * d;
    const baseY = vy + 16 + ed * (H * 0.44);
    const halfA = 84 + ed * 340;
    const wallH = 180 + ed * 500;
    const wallW = 140 + ed * 220;
    for (const side of [-1, 1]) {
      const ix = vx + side * halfA + dollyX * (0.18 + ed * 0.55);
      const ox = ix + side * wallW;
      const topY = baseY - wallH;
      const wg = ctx.createLinearGradient(ix, topY, ox, baseY);
      wg.addColorStop(0, "#4a3c2d");
      wg.addColorStop(0.35, "#231e1c");
      wg.addColorStop(1, "#0d0f12");
      ctx.fillStyle = wg;
      ctx.beginPath();
      ctx.moveTo(ix, topY);
      ctx.lineTo(ox, topY - 22 * (0.4 + d));
      ctx.lineTo(ox, baseY + 110);
      ctx.lineTo(ix, baseY + 24);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = withAlpha("#fde68a", 0.18 + glowProg * 0.14);
      ctx.lineWidth = 1.5 + d;
      ctx.beginPath();
      ctx.moveTo(ix, topY);
      ctx.lineTo(ix, baseY + 18);
      ctx.stroke();

      // Kemerli sıcak kapı/pencere oyuğu
      const ax = ix + side * (Math.abs(ox - ix) * 0.32);
      tracePointedArch(ctx, ax, baseY + 8, 28 + ed * 48, 56 + ed * 98);
      ctx.fillStyle = "#080c0f";
      ctx.fill();
      drawScreenGlow(ctx, ax, baseY - 24 - ed * 36, 3, 36 + ed * 34, "#fef3c7", "#f59e0b", 0.28, 0.1);
    }
  }

  // Sokak boyunca perspektif dizilmiş 6 sıcak pirinç Medine kandili
  drawHangingLantern(ctx, vx - 125 + dollyX * 0.25, vy - 125, 68, 0.52, t, 0.5, "#fde68a");
  drawHangingLantern(ctx, vx + 125 + dollyX * 0.25, vy - 125, 68, 0.52, t, 1.9, "#6ee7b7");
  drawHangingLantern(ctx, W * 0.24 + dollyX * 0.5, H * 0.24, 118, 0.78, t, 3.1, "#fbbf24");
  drawHangingLantern(ctx, W * 0.76 + dollyX * 0.5, H * 0.24, 118, 0.78, t, 4.4, "#fde68a");
  drawHangingLantern(ctx, W * 0.14 + dollyX * 0.75, H * 0.1, 146, 0.96, t, 5.2, "#fde68a");
  drawHangingLantern(ctx, W * 0.86 + dollyX * 0.75, H * 0.1, 146, 0.96, t, 6.1, "#6ee7b7");

  drawVolumetricShaft(ctx, vx, vy - 220, 140, vx, H * 0.96, 340, "#fde68a", 0.12 + glowProg * 0.1);
  drawAtmosphericDepthHaze(ctx, W, H, vy + 18, "#34d399", 0.16, t, 8);
  drawDriftingDustAndSmoke(ctx, W, H, t, seed + 624, {
    mode: "sacred_motes",
    color: "#fde68a",
    secondaryColor: "#6ee7b7",
    density: 0.62,
    windX: 12,
    riseSpeed: 18,
  });
  drawForegroundFramingSilhouette(ctx, W, H, "palm_fronds", dollyX, "#050d0e", "#fde68a");
  drawColorTempGrade(ctx, W, H, 0.08 + glowProg * 0.28, 0.34);
}

/**
 * El Emeği Sinema Mekânı 05 (Görev #11):
 * Kisrâ Sarayı Eyvânı & Sönen Bin Yıllık Ateş (Yıl 571 Gecesi)
 * --------------------------------------------------------------------------
 * %100 Hanefî fıkhı & İslâm ahlâkı: sıfır insan/put/hayvan figürü; yalnızca
 * anıtsal Medâin kemeri (Tâk-ı Kisrâ), 14 sarsılan burç, çatlayan taş duvarlar,
 * sönen bin yıllık taş ateş ocağının yükselen dumanı ve kemerden doğan hak şafağı.
 */
function renderKisraPalaceExtinguishedFire(input: CinemaSceneInput): void {
  const { ctx, W, H, t, p, seed, speakBoost } = input;
  const acts = sceneActs(p);

  // 4-Perdeli Dramatik Evrim:
  // 1) fireLife: 1.0 -> 0.06 (bin yıllık ateş söner)
  // 2) crackProg: 0.0 -> 1.0 (14 burç ve büyük eyvan kemeri sarsılıp çatlar)
  // 3) truthDawn: 0.0 -> 1.0 (büyük kemerden durdurulamaz altın hak şafağı doğar)
  const fireLife = clamp01(1 - acts.build * 0.85 - acts.climax * 0.12);
  const crackProg = clamp01(acts.opening * 0.25 + acts.build * 0.75);
  const truthDawn = clamp01(acts.climax * 0.88 + acts.settle * 0.12);

  // Perde 2 sırasında hafif 571 sarsıntı titreşimi (p: 0.16..0.54 arasında sönümlenen tremor)
  const quakeEnv = Math.sin(clamp01((p - 0.14) / 0.42) * Math.PI);
  const tremorX = Math.sin(t * 26) * quakeEnv * 3.8;
  const tremorY = Math.cos(t * 31) * quakeEnv * 2.2;
  const cx = W * 0.5 + tremorX * 0.5;
  const horizonY = H * 0.625;

  // 1. KATMAN: Fırtınalı Kızıl-Siyah 571 Gecesi -> Hak Şafağı Gökyüzü
  const zenithCol = truthDawn > 0.5 ? "#0b142c" : "#0b060c";
  const midCol = truthDawn > 0.45 ? "#262840" : "#221015";
  const horCol = truthDawn > 0.45 ? "#7a4c26" : "#4a1b16";
  drawAtmosphericSky(ctx, W, H, horizonY, zenithCol, midCol, horCol, "#060408");
  drawStarfield(ctx, W, horizonY * 0.78, t, seed + 5710, 62, clamp01(0.68 - truthDawn * 0.35));

  // Kemer açıklığının ardındaki uzak ufuk: önce sönen kızıllık, sonra dengeli altın hak şafağı (tipografi patlamasını önler)
  drawScreenGlow(
    ctx,
    cx,
    horizonY - 90,
    24,
    W * (0.44 + truthDawn * 0.24),
    truthDawn > 0.35 ? "#fde68a" : "#fb923c",
    truthDawn > 0.35 ? "#d97706" : "#b91c1c",
    0.12 + fireLife * 0.11 + truthDawn * 0.14 + speakBoost * 0.03,
    0.05 + truthDawn * 0.08
  );

  // 2. KATMAN: Uzak Medâin Dicle Ufku & Dumanlı Hava Perspektifi
  drawHorizonRidges(ctx, W, H, horizonY - 8, 2, seed + 572, "#24171c", "#0c080d", tremorX * 0.4);
  drawAtmosphericDepthHaze(
    ctx,
    W,
    H,
    horizonY - 12,
    truthDawn > 0.4 ? "#fbbf24" : "#9a3412",
    0.2 + (1 - truthDawn) * 0.12,
    t,
    13
  );

  // 3. KATMAN: Anıtsal Tâk-ı Kisrâ (Eyvân-ı Kisrâ) Parabolik Tuğla Kemeri & 14 Sarsılan Burç
  ctx.save();
  ctx.translate(tremorX, tremorY);

  const palaceTopY = H * 0.205;
  const vaultBaseY = horizonY + 34;
  const archHalfW = W * 0.295;
  const archApexY = H * 0.335;

  // Ana saray cephe kütlesi (büyük parabolik eyvan boşluğu evenodd ile oyulur)
  const facadeG = ctx.createLinearGradient(0, palaceTopY, 0, vaultBaseY);
  facadeG.addColorStop(0, "#24191b");
  facadeG.addColorStop(0.5, "#150f13");
  facadeG.addColorStop(1, "#0a070b");
  ctx.fillStyle = facadeG;
  ctx.beginPath();
  ctx.rect(-30, palaceTopY, W + 60, vaultBaseY - palaceTopY);
  // Büyük parabolik Tâk-ı Kisrâ kemeri boşluğu
  ctx.moveTo(cx - archHalfW, vaultBaseY + 4);
  ctx.bezierCurveTo(
    cx - archHalfW * 0.96,
    archApexY + 60,
    cx - archHalfW * 0.42,
    archApexY,
    cx,
    archApexY
  );
  ctx.bezierCurveTo(
    cx + archHalfW * 0.42,
    archApexY,
    cx + archHalfW * 0.96,
    archApexY + 60,
    cx + archHalfW,
    vaultBaseY + 4
  );
  ctx.closePath();
  ctx.fill("evenodd");

  // Kemer içi 3B derinlik tonozu (kalın tuğla kemer kaburgası)
  ctx.strokeStyle = withAlpha(truthDawn > 0.4 ? "#fde68a" : "#fb923c", 0.24 + truthDawn * 0.26);
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(cx - archHalfW, vaultBaseY);
  ctx.bezierCurveTo(cx - archHalfW * 0.96, archApexY + 60, cx - archHalfW * 0.42, archApexY, cx, archApexY);
  ctx.bezierCurveTo(cx + archHalfW * 0.42, archApexY, cx + archHalfW * 0.96, archApexY + 60, cx + archHalfW, vaultBaseY);
  ctx.stroke();

  // İki yan cephede Sasani kör kemer nişleri (2 katlı anıtsal duvar ritmi)
  for (const side of [-1, 1]) {
    for (let row = 0; row < 2; row++) {
      for (let col = 0; col < 2; col++) {
        const nx = cx + side * (archHalfW + 84 + col * 92);
        const ny = palaceTopY + 185 + row * 190;
        tracePointedArch(ctx, nx, ny, 56, 118);
        ctx.fillStyle = "#08060a";
        ctx.fill();
        ctx.strokeStyle = withAlpha("#f59e0b", 0.12);
        ctx.lineWidth = 1.4;
        ctx.stroke();
      }
    }
  }

  // Üst çatı boyunca 14 Sasani Burcu (571 gecesi sarsılan ve yıkılmaya yüz tutan 14 şerefe)
  const battlementCount = 14;
  const spanW = W * 0.94;
  const startBX = (W - spanW) * 0.5;
  const bStep = spanW / battlementCount;
  for (let b = 0; b < battlementCount; b++) {
    const bx = startBX + (b + 0.5) * bStep;
    const isFalling = b >= 4 && b <= 9;
    const fallOffset = isFalling ? crackProg * (14 + ((b * 13) % 24)) : crackProg * 3;
    const tilt = isFalling ? crackProg * ((b % 2 === 0 ? 1 : -1) * 0.16) : 0;
    ctx.save();
    ctx.translate(bx, palaceTopY + fallOffset);
    ctx.rotate(tilt);
    ctx.fillStyle = "#1c1417";
    ctx.beginPath();
    ctx.moveTo(-bStep * 0.32, 6);
    ctx.lineTo(-bStep * 0.32, -26);
    ctx.lineTo(-bStep * 0.14, -26);
    ctx.lineTo(-bStep * 0.14, -44);
    ctx.lineTo(bStep * 0.14, -44);
    ctx.lineTo(bStep * 0.14, -26);
    ctx.lineTo(bStep * 0.32, -26);
    ctx.lineTo(bStep * 0.32, 6);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = withAlpha("#fbbf24", 0.16 + truthDawn * 0.14);
    ctx.lineWidth = 1.2;
    ctx.stroke();
    ctx.restore();
  }

  // Kemer kilit taşından duvarlara yürüyen dramatik 571 çatlak hatları
  if (crackProg > 0.04) {
    const cracks: Array<Array<[number, number]>> = [
      [[cx, archApexY], [cx - 12, archApexY - 46], [cx + 8, archApexY - 98], [cx - 18, palaceTopY + 12]],
      [[cx - archHalfW * 0.72, archApexY + 75], [cx - archHalfW * 0.95, archApexY + 25], [cx - archHalfW * 1.18, palaceTopY + 70]],
      [[cx + archHalfW * 0.72, archApexY + 82], [cx + archHalfW * 1.02, archApexY + 34], [cx + archHalfW * 1.22, palaceTopY + 86]],
    ];
    for (const pts of cracks) {
      const segLimit = Math.max(1, Math.floor(crackProg * (pts.length - 1)) + 1);
      ctx.strokeStyle = "#040306";
      ctx.lineWidth = 4.2;
      ctx.beginPath();
      ctx.moveTo(pts[0][0], pts[0][1]);
      for (let k = 1; k < Math.min(pts.length, segLimit + 1); k++) {
        ctx.lineTo(pts[k][0], pts[k][1]);
      }
      ctx.stroke();
      // Çatlak içinden sızan ince şafak ışığı
      ctx.strokeStyle = withAlpha("#fde68a", 0.25 + truthDawn * 0.45);
      ctx.lineWidth = 1.3;
      ctx.stroke();
    }
  }

  // Sarsıntıda dökülen küçük taş kırıntıları
  if (quakeEnv > 0.05) {
    ctx.fillStyle = "#120d10";
    for (let d = 0; d < 18; d++) {
      const dx = cx + ((d * 67) % 520) - 260;
      const dy = palaceTopY + 18 + (((t * 190 + d * 83) % 420));
      ctx.fillRect(dx, dy, 4 + (d % 4), 4 + (d % 3));
    }
  }
  ctx.restore();

  // 4. KATMAN: Saray Taş Avlusu & Merkezde Sönen Bin Yıllık Taş Ateş Ocağı (Ateşgede)
  ctx.save();
  const floorG = ctx.createLinearGradient(0, vaultBaseY - 6, 0, H);
  floorG.addColorStop(0, "#191216");
  floorG.addColorStop(0.4, "#0d0a0e");
  floorG.addColorStop(1, "#040307");
  ctx.fillStyle = floorG;
  ctx.fillRect(0, vaultBaseY - 6, W, H - vaultBaseY + 6);

  // Merkezdeki taş ateş ocağı kaidesi (basamaklı taş sunak + geniş çanak)
  const altarX = cx;
  const altarY = H * 0.745;
  ctx.fillStyle = "#161116";
  ctx.fillRect(altarX - 132, altarY + 34, 264, 24);
  ctx.fillRect(altarX - 104, altarY + 12, 208, 24);
  ctx.fillStyle = "#221a1f";
  ctx.beginPath();
  ctx.moveTo(altarX - 96, altarY - 22);
  ctx.lineTo(altarX + 96, altarY - 22);
  ctx.lineTo(altarX + 76, altarY + 16);
  ctx.lineTo(altarX - 76, altarY + 16);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = withAlpha(truthDawn > 0.4 ? "#fde68a" : "#ea580c", 0.25);
  ctx.lineWidth = 2;
  ctx.stroke();

  // Sönen kor yatağı (Act 1'de titreyen son kızıllık -> Act 3'te soğuyan siyah-gri kül)
  const emberFlicker = 0.8 + 0.2 * Math.sin(t * 9.5);
  ctx.fillStyle = "#141114";
  ctx.beginPath();
  ctx.ellipse(altarX, altarY - 22, 82, 16, 0, 0, Math.PI * 2);
  ctx.fill();
  if (fireLife > 0.04) {
    // Son can çekişen küçük alev dilleri & kızıl kor hâlesi
    drawScreenGlow(
      ctx,
      altarX,
      altarY - 36,
      8,
      195 * fireLife + 35,
      "#fb923c",
      "#dc2626",
      0.42 * fireLife * emberFlicker,
      0.16 * fireLife * emberFlicker
    );
    for (let f = -2; f <= 2; f++) {
      const fx = altarX + f * 22 + Math.sin(t * 7 + f) * 5;
      const fh = (42 + (2 - Math.abs(f)) * 24) * fireLife * emberFlicker;
      const fw = 12 * (0.4 + fireLife * 0.6);
      const flG = ctx.createLinearGradient(fx, altarY - 20, fx, altarY - 20 - fh);
      flG.addColorStop(0, withAlpha("#fef08a", 0.8 * fireLife));
      flG.addColorStop(0.45, withAlpha("#ea580c", 0.68 * fireLife));
      flG.addColorStop(1, "transparent");
      ctx.fillStyle = flG;
      ctx.beginPath();
      ctx.moveTo(fx - fw, altarY - 20);
      ctx.quadraticCurveTo(fx + Math.sin(t * 11 + f) * 8, altarY - 20 - fh * 0.6, fx, altarY - 20 - fh);
      ctx.quadraticCurveTo(fx - Math.sin(t * 10 + f) * 6, altarY - 20 - fh * 0.5, fx + fw, altarY - 20);
      ctx.closePath();
      ctx.fill();
    }
  }
  ctx.restore();

  // 5. KATMAN: Sönen Ocaktan Yükselen Soğuk Kül Dumanı + Kemerden Doğan Hak Şafağı Huzmesi
  drawDriftingDustAndSmoke(ctx, W, H, t, seed + 571, {
    mode: "extinguished_fire_smoke",
    color: "#94a3b8",
    secondaryColor: fireLife > 0.25 ? "#fb923c" : "#fde68a",
    density: 0.55 + (1 - fireLife) * 0.35,
    windX: 14,
    riseSpeed: 38,
    originX: altarX,
    originY: altarY - 26,
  });

  if (truthDawn > 0.05) {
    const beamA = truthDawn * (0.11 + speakBoost * 0.03);
    drawVolumetricShaft(ctx, cx, archApexY - 30, 170, cx, H * 0.96, 400, "#fde68a", beamA);
    drawVolumetricShaft(ctx, cx + 90, archApexY, 120, cx + 190, H * 0.94, 280, "#fbbf24", beamA * 0.65);
  }

  // 6. KATMAN: 3-Nokta Sinema Işığı + Ön-Plan Saray Sütun Çerçevesi + Renk Sıcaklığı Evrimi
  drawThreePointLighting(ctx, W, H, {
    keyX: cx,
    keyY: truthDawn > 0.35 ? archApexY + 60 : altarY - 40,
    keyColor: truthDawn > 0.35 ? "#fde68a" : "#ea580c",
    keyRadius: W * 0.74,
    keyAlpha: 0.16 + truthDawn * 0.14 + fireLife * 0.08,
    fillX: W * 0.18,
    fillY: H * 0.28,
    fillColor: "#64748b",
    fillRadius: W * 0.58,
    fillAlpha: 0.12,
    rimX: cx,
    rimY: palaceTopY,
    rimColor: "#fbbf24",
    rimRadius: W * 0.54,
    rimAlpha: 0.12 + truthDawn * 0.14,
  });

  drawForegroundFramingSilhouette(ctx, W, H, "courtyard_columns", tremorX * 0.8, "#050408", truthDawn > 0.4 ? "#fde68a" : "#ea580c");
  drawColorTempGrade(ctx, W, H, -0.18 + truthDawn * 0.46, 0.4);
}

/**
 * El Emeği Sinema Mekânı 11 (Görev #19):
 * Kudüs & Mescid-i Aksâ (İsrâ Gecesi, Kubbetü's-Sahra Altın Yansıması, Mevâzin Kemeri & Merdiven Derinliği)
 * ---------------------------------------------------------------------------------------------------------
 * %100 Hanefî fıkhı & İslâm ahlâkı: sıfır insan/kuş/canlı figürü; sekizgen çini kasnaklı Kubbetü's-Sahra,
 * altın kubbe ışıltısı, Mescid-i Kıblî silueti, 4 kemerli Mevâzin (Kanâtır) ve geniş Kudüs taş merdivenleri.
 */
function drawAqsaAblaqArchColonnade(
  ctx: CanvasRenderingContext2D,
  W: number,
  H: number,
  panX: number,
  t: number,
  lightProg: number
): void {
  // Ablak (alternatif krem/koyu taş şeritli) 3 Kudüs taş kemer revakı & zeytin ağacı dalları
  const baseColY = H * 0.64;
  const colPositions = [W * 0.14, W * 0.5, W * 0.86];
  ctx.save();
  ctx.translate(panX * 0.45, 0);

  // Uzakta Kudüs zeytin ağacı gölgeleri (yalnızca bitki/doğa, sıfır canlı)
  for (const [ox, oy, rad] of [[W * 0.22, baseColY - 22, 68], [W * 0.78, baseColY - 18, 76]]) {
    ctx.fillStyle = "#0b1412";
    ctx.fillRect(ox - 7, oy - 12, 14, 52);
    for (let k = -2; k <= 2; k++) {
      ctx.beginPath();
      ctx.arc(ox + k * 18, oy - 14 - Math.abs(k) * 4, rad * (0.48 - Math.abs(k) * 0.06), 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // Ön planda anıtsal Kudüs ablak kemer duvarı (kemer aralıkları açık -> arkadaki avlu ve Kıblî kubbesi görünür)
  ctx.fillStyle = "#090b12";
  ctx.fillRect(-40, 0, W + 80, H * 0.14);
  const archHalf = W * 0.17;
  for (let i = 0; i < 3; i++) {
    const acx = colPositions[i];
    const archH = i === 1 ? H * 0.34 : H * 0.3;
    const pillarX = acx - archHalf;
    // Kemer sütunu (sol taş gövde + ablak şeritleri)
    ctx.fillStyle = "#181922";
    ctx.fillRect(pillarX - 18, baseColY - archH, 36, archH + 30);
    for (let stripe = 0; stripe < 6; stripe++) {
      ctx.fillStyle = stripe % 2 === 0 ? withAlpha("#cbd5e1", 0.18) : withAlpha("#475569", 0.14);
      ctx.fillRect(pillarX - 18, baseColY - archH + stripe * 44, 36, 18);
    }
    ctx.strokeStyle = withAlpha("#fde68a", 0.28 + lightProg * 0.18);
    ctx.lineWidth = 2.6;
    tracePointedArch(ctx, acx, baseColY, archHalf * 1.9, archH);
    ctx.stroke();

    // Kemer altından sarkan Kudüs kandilleri
    const sw = Math.sin(t * 0.9 + i * 1.7) * 5;
    drawHangingLantern(ctx, acx + sw, baseColY - archH + 22, 86, 0.72, t, i * 2.1, "#fde68a");
  }
  // Sağ son sütun
  ctx.fillStyle = "#181922";
  ctx.fillRect(W * 0.86 + archHalf - 18, baseColY - H * 0.3, 36, H * 0.3 + 30);
  ctx.restore();
}

function renderQudsAqsaIsra(
  input: CinemaSceneInput,
  variant: "isra_night" | "aqsa_twilight" | "golden_dawn"
): void {
  const { ctx, W, H, t, p, seed, speakBoost } = input;
  const acts = sceneActs(p);
  const lightProg = clamp01(0.2 + acts.build * 0.46 + acts.climax * 0.34);
  const panX = (p - 0.5) * 24;
  const cx = W * 0.5 + panX * 0.25;
  const isIsra = variant === "isra_night";
  const isAqsa = variant === "aqsa_twilight";

  if (isIsra) {
    // KOMPOZİSYON 1 (`isra_night`): Ultra-Geniş İsrâ Gecesi Ufku, Hilâl & Nur Yolu + Harem-i Şerîf Silueti + Ayna Yansıma Havuzu
    const horizonY = H * 0.625;
    drawAtmosphericSky(ctx, W, H, horizonY, "#020512", "#091736", "#1d3560", "#03060e");
    drawStarfield(ctx, W, horizonY * 0.9, t, seed + 171, 130, 0.94);

    // Semâda sağ-üst ince gümüş-altın hilâl & Mekke->Kudüs İsrâ ışık kavsi
    ctx.save();
    const moonX = W * 0.77 + panX * 0.12;
    const moonY = H * 0.2;
    ctx.strokeStyle = withAlpha("#fef3c7", 0.86);
    ctx.lineWidth = 3.2;
    ctx.beginPath();
    ctx.arc(moonX, moonY, 24, 0.45, Math.PI * 1.78);
    ctx.stroke();
    drawScreenGlow(ctx, moonX, moonY, 8, 95, "#fef3c7", "#60a5fa", 0.24, 0.1);

    const bridgeG = ctx.createLinearGradient(W * 0.08, horizonY - 240, W * 0.92, H * 0.18);
    bridgeG.addColorStop(0, "transparent");
    bridgeG.addColorStop(0.5, withAlpha("#fef3c7", 0.14 + lightProg * 0.14));
    bridgeG.addColorStop(1, "transparent");
    ctx.strokeStyle = bridgeG;
    ctx.lineWidth = 42;
    ctx.beginPath();
    ctx.moveTo(W * 0.04, horizonY - 40);
    ctx.quadraticCurveTo(cx, H * 0.22, W * 0.94, H * 0.14);
    ctx.stroke();
    ctx.restore();

    drawHorizonRidges(ctx, W, H, horizonY - 6, 3, seed + 174, "#14223d", "#070c18", panX * 0.22);

    // Uzak Kudüs Harem ufku (sağda minyatür Kubbe silueti + solda Mescid-i Kıblî; merkez göğe açık nefes!)
    ctx.save();
    const leftMosqueX = cx - 230 + panX * 0.25;
    ctx.fillStyle = "#0b1220";
    ctx.fillRect(leftMosqueX - 105, horizonY - 46, 210, 48);
    ctx.beginPath();
    ctx.arc(leftMosqueX - 18, horizonY - 46, 36, Math.PI, 0);
    ctx.fill();
    ctx.fillRect(leftMosqueX + 54, horizonY - 128, 16, 128);
    const rockRightX = cx + 215 + panX * 0.25;
    ctx.fillStyle = "#0e1729";
    ctx.fillRect(rockRightX - 74, horizonY - 42, 148, 44);
    ctx.fillStyle = "#b48a28";
    ctx.beginPath();
    ctx.arc(rockRightX, horizonY - 42, 34, Math.PI, 0);
    ctx.fill();
    ctx.restore();

    // Alt taş avlu & yıldızlı sükûnet ayna havuzu yansıması
    const poolG = ctx.createLinearGradient(0, horizonY, 0, H);
    poolG.addColorStop(0, "#0b1324");
    poolG.addColorStop(0.45, "#060b16");
    poolG.addColorStop(1, "#02040a");
    ctx.fillStyle = poolG;
    ctx.fillRect(0, horizonY, W, H - horizonY);
    drawVolumetricShaft(ctx, cx, H * 0.12, 110, cx, H * 0.94, 280, "#93c5fd", 0.08 + lightProg * 0.09);
    drawDriftingDustAndSmoke(ctx, W, H, t, seed + 173, {
      mode: "sacred_motes",
      color: "#bae6fd",
      secondaryColor: "#fde68a",
      density: 0.56,
      windX: 11,
      riseSpeed: 18,
    });
    drawColorTempGrade(ctx, W, H, -0.22 + lightProg * 0.24, 0.34);
    return;
  }

  if (isAqsa) {
    // KOMPOZİSYON 3 (`aqsa_twilight`): Mescid-i Kıblî Gümüş Kurşun Kubbe + Ablak Taş Kemer Revakları & Zeytin Avlusu
    const courtY = H * 0.64;
    drawAtmosphericSky(ctx, W, H, courtY, "#090d1f", "#242246", "#6b4739", "#05070e");
    drawStarfield(ctx, W, courtY * 0.85, t, seed + 176, 68, 0.62);
    drawScreenGlow(ctx, cx, courtY - 125, 22, W * 0.52, "#fed7aa", "#6366f1", 0.2 + lightProg * 0.18 + speakBoost * 0.04, 0.1);
    drawHorizonRidges(ctx, W, H, courtY - 8, 2, seed + 177, "#1a192a", "#0b0d17", panX * 0.25);

    // Merkezde Gümüş Kurşun Kubbeli Mescid-i Kıblî (Al-Aqsa Güney Camii) — Altın Kubbe yerine özgü gümüş-kurşun siluet!
    ctx.save();
    const kibliX = cx + panX * 0.24;
    ctx.fillStyle = "#191c26";
    ctx.fillRect(kibliX - 185, courtY - 102, 370, 106);
    for (let k = -2; k <= 2; k++) {
      tracePointedArch(ctx, kibliX + k * 66, courtY - 2, 48, 72);
      ctx.strokeStyle = withAlpha("#e2d4b7", 0.34);
      ctx.lineWidth = 2;
      ctx.stroke();
    }
    const leadG = ctx.createRadialGradient(kibliX + 24, courtY - 148, 8, kibliX - 12, courtY - 124, 92);
    leadG.addColorStop(0, "#e2e8f0");
    leadG.addColorStop(0.42, "#64748b");
    leadG.addColorStop(1, "#1e293b");
    ctx.fillStyle = leadG;
    ctx.beginPath();
    ctx.arc(kibliX, courtY - 102, 74, Math.PI, 0);
    ctx.fill();
    ctx.strokeStyle = withAlpha("#f8fafc", 0.4);
    ctx.lineWidth = 1.6;
    ctx.stroke();
    ctx.restore();

    drawAqsaAblaqArchColonnade(ctx, W, H, panX, t, lightProg);
    const tileFloorG = ctx.createLinearGradient(0, courtY, 0, H);
    tileFloorG.addColorStop(0, "#1c1922");
    tileFloorG.addColorStop(0.45, "#0d0f18");
    tileFloorG.addColorStop(1, "#04060c");
    ctx.fillStyle = tileFloorG;
    ctx.fillRect(0, courtY, W, H - courtY);
    drawDriftingDustAndSmoke(ctx, W, H, t, seed + 178, {
      mode: "sacred_motes",
      color: "#fde68a",
      secondaryColor: "#c4b5fd",
      density: 0.54,
      windX: 7,
      riseSpeed: 18,
    });
    drawColorTempGrade(ctx, W, H, -0.06 + lightProg * 0.28, 0.34);
    return;
  }

  // KOMPOZİSYON 2 (`golden_dawn`): Kubbetü's-Sahra Şafak Kahraman Kadrajı (4 Mevâzin & Kudüs Taş Merdivenleri)
  const terraceY = H * 0.565;

  // 1. KATMAN: Zeytindağı Kudüs Şafağı Göğü + Yıldızlar + Kubbe Nur Hâlesi
  drawAtmosphericSky(ctx, W, H, terraceY, "#08142b", "#1e345c", "#8f5a2b", "#070910");
  drawStarfield(ctx, W, terraceY * 0.88, t, seed + 171, 52, 0.5);

  // Kubbetü's-Sahra arkasından yükselen Şafak altın hâlesi (fotoğrafik screen)
  drawScreenGlow(
    ctx,
    cx,
    terraceY - 175,
    26,
    W * (0.56 + lightProg * 0.22),
    "#fef3c7",
    "#f59e0b",
    0.22 + lightProg * 0.2 + speakBoost * 0.05,
    0.1 + lightProg * 0.1
  );

  // 2. KATMAN: Uzak Zeytindağı Tepeleri, Kudüs Surları & Servi Siluetleri + Uzak Mescid-i Kıblî
  drawHorizonRidges(ctx, W, H, terraceY - 12, 3, seed + 172, "#192338", "#0a0e19", panX * 0.3);

  // Sol arka terasta Mescid-i Kıblî kurşun kubbesi ve Kudüs taş minaresi
  ctx.save();
  const aqsaX = cx - 325 + panX * 0.28;
  ctx.fillStyle = "#121826";
  ctx.fillRect(aqsaX - 75, terraceY - 68, 150, 72);
  ctx.fillStyle = "#263145";
  ctx.beginPath();
  ctx.arc(aqsaX, terraceY - 68, 44, Math.PI, 0);
  ctx.fill();
  ctx.strokeStyle = withAlpha("#bae6fd", 0.3);
  ctx.lineWidth = 1.5;
  ctx.stroke();
  // Sağ arka Kudüs taş minaresi (kare gövdeli Memlûk üslubu)
  const minX = cx + 335 + panX * 0.28;
  ctx.fillStyle = "#161b26";
  ctx.fillRect(minX - 16, terraceY - 260, 32, 260);
  ctx.fillStyle = "#222938";
  ctx.fillRect(minX - 22, terraceY - 210, 44, 12);
  ctx.beginPath();
  ctx.arc(minX, terraceY - 260, 16, Math.PI, 0);
  ctx.fill();
  drawScreenGlow(ctx, minX, terraceY - 204, 2, 34, "#fef3c7", "#f59e0b", 0.24, 0.09);

  // Harem-i Şerîf terasını iki yandan çerçeveleyen ince Kudüs servileri
  for (const [sx, sh] of [[cx - 235, 138], [cx - 205, 112], [cx + 218, 128], [cx + 250, 148]]) {
    ctx.fillStyle = "#081214";
    ctx.beginPath();
    ctx.moveTo(sx + panX * 0.32, terraceY - sh);
    ctx.quadraticCurveTo(sx + panX * 0.32 + 16, terraceY - sh * 0.45, sx + panX * 0.32 + 6, terraceY);
    ctx.lineTo(sx + panX * 0.32 - 6, terraceY);
    ctx.quadraticCurveTo(sx + panX * 0.32 - 16, terraceY - sh * 0.45, sx + panX * 0.32, terraceY - sh);
    ctx.closePath();
    ctx.fill();
  }
  ctx.restore();

  drawAtmosphericDepthHaze(ctx, W, H, terraceY - 4, "#fbbf24", 0.15 + lightProg * 0.1, t, 8);

  // 3. KATMAN: KUBBETÜ'S-SAHRA (Sekizgen Çini Gövde + Pencereli Kasnak + 3B Altın Kubbe & Alem)
  ctx.save();
  const baseY = terraceY + 2;
  const octTopY = baseY - 118;
  const centerW = 148;
  const sideW = 94;

  // Sekizgen gövdenin 3 görünen 3B cephesi (sol gölgeli, orta aydınlık, sağ şafak ışıklı)
  const drawFacet = (x1: number, x2: number, tileCol: string, stoneCol: string, archN: number) => {
    const fw = x2 - x1;
    // Alt Kudüs kireçtaşı mermer kaplama
    ctx.fillStyle = stoneCol;
    ctx.fillRect(x1, octTopY + 56, fw, baseY - (octTopY + 56));
    // Üst kobalt-firuze Kudüs çini kuşağı
    ctx.fillStyle = tileCol;
    ctx.fillRect(x1, octTopY, fw, 56);
    // Üst altın hat frizi
    ctx.fillStyle = withAlpha("#fde68a", 0.52);
    ctx.fillRect(x1, octTopY + 4, fw, 5);
    // Kör kemer nişleri
    const step = fw / archN;
    for (let a = 0; a < archN; a++) {
      const ax = x1 + (a + 0.5) * step;
      tracePointedArch(ctx, ax, baseY - 6, step * 0.66, 78);
      ctx.strokeStyle = withAlpha("#fde68a", 0.24);
      ctx.lineWidth = 1.2;
      ctx.stroke();
    }
  };

  drawFacet(cx - centerW * 0.5 - sideW, cx - centerW * 0.5, "#0c3a54", "#3b3530", 2);
  drawFacet(cx - centerW * 0.5, cx + centerW * 0.5, "#0e5c78", "#574d42", 3);
  drawFacet(cx + centerW * 0.5, cx + centerW * 0.5 + sideW, "#134e6f", "#4c433a", 2);

  // Silindirik pencereli kubbe kasnağı
  const drumW = 196;
  const drumH = 54;
  const drumTopY = octTopY - drumH;
  const drumG = ctx.createLinearGradient(cx - drumW * 0.5, drumTopY, cx + drumW * 0.5, drumTopY);
  drumG.addColorStop(0, "#0b354d");
  drumG.addColorStop(0.5, "#0f5b78");
  drumG.addColorStop(1, "#0b3a54");
  ctx.fillStyle = drumG;
  ctx.fillRect(cx - drumW * 0.5, drumTopY, drumW, drumH);
  for (let w = -3; w <= 3; w++) {
    const wx = cx + w * 24;
    ctx.fillStyle = withAlpha("#fef3c7", 0.72);
    ctx.beginPath();
    ctx.arc(wx, drumTopY + 24, 4.4, Math.PI, 0);
    ctx.fillRect(wx - 4.4, drumTopY + 24, 8.8, 12);
    ctx.fill();
  }

  // İkonik Altın Kubbetü's-Sahra (3B metalik altın küresel gölgeleme)
  const domeR = 112;
  const domeBaseY = drumTopY + 4;
  const goldG = ctx.createRadialGradient(
    cx + domeR * 0.34,
    domeBaseY - domeR * 0.62,
    10,
    cx - domeR * 0.14,
    domeBaseY - domeR * 0.25,
    domeR * 1.26
  );
  goldG.addColorStop(0, "#fef9c3");
  goldG.addColorStop(0.26, "#facc15");
  goldG.addColorStop(0.65, "#ca8a04");
  goldG.addColorStop(1, "#713f12");
  ctx.fillStyle = goldG;
  ctx.beginPath();
  ctx.moveTo(cx - domeR, domeBaseY);
  ctx.bezierCurveTo(cx - domeR * 1.04, domeBaseY - domeR * 0.92, cx - domeR * 0.44, domeBaseY - domeR * 1.24, cx, domeBaseY - domeR * 1.26);
  ctx.bezierCurveTo(cx + domeR * 0.44, domeBaseY - domeR * 1.24, cx + domeR * 1.04, domeBaseY - domeR * 0.92, cx + domeR, domeBaseY);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = withAlpha("#fef9c3", 0.55);
  ctx.lineWidth = 2;
  ctx.stroke();

  // Altın hilâl alemi
  const apexY = domeBaseY - domeR * 1.26;
  ctx.strokeStyle = "#fef08a";
  ctx.lineWidth = 2.8;
  ctx.beginPath();
  ctx.moveTo(cx, apexY);
  ctx.lineTo(cx, apexY - 46);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(cx, apexY - 54, 9.5, 0.35, Math.PI * 1.85);
  ctx.stroke();
  ctx.restore();

  // 4. KATMAN: Harem-i Şerîf 4 Kemerli Mevâzin (Kanâtır) & 10 Basamaklı Kudüs Taş Merdiven Derinliği
  ctx.save();
  // Üst teras taş istinat duvarı
  const wallG = ctx.createLinearGradient(0, terraceY, 0, terraceY + 95);
  wallG.addColorStop(0, "#2c2825");
  wallG.addColorStop(1, "#141317");
  ctx.fillStyle = wallG;
  ctx.fillRect(0, terraceY, W, 92);

  // Merdiven başındaki ünlü serbest duran 4 kemerli Mevâzin (Qanatir) geçidi
  const qSpan = 340;
  const qLeft = cx - qSpan * 0.5;
  const qTopY = terraceY - 74;
  ctx.fillStyle = "#222024";
  ctx.fillRect(qLeft, qTopY, qSpan, 14);
  for (let a = 0; a < 4; a++) {
    const ax = qLeft + (a + 0.5) * (qSpan / 4);
    ctx.strokeStyle = withAlpha("#e2d4b7", 0.52);
    ctx.lineWidth = 4;
    tracePointedArch(ctx, ax, terraceY + 6, (qSpan / 4) * 0.84, 68);
    ctx.stroke();
  }

  // Alt avlu zemini (yağmur/çiy yansımalı Kudüs kireçtaşı)
  const courtG = ctx.createLinearGradient(0, terraceY + 90, 0, H);
  courtG.addColorStop(0, "#1c1c24");
  courtG.addColorStop(0.45, "#0f121a");
  courtG.addColorStop(1, "#05070d");
  ctx.fillStyle = courtG;
  ctx.fillRect(0, terraceY + 90, W, H - (terraceY + 90));

  // Perspektifle öne doğru genişleyen 10 Kudüs taş merdiven basamağı
  const stepCount = 10;
  for (let st = 0; st < stepCount; st++) {
    const u = st / stepCount;
    const sy = terraceY + 6 + u * 215;
    const halfW = 165 + u * 265;
    const stepH = 14 + u * 12;
    const stG = ctx.createLinearGradient(0, sy, 0, sy + stepH);
    stG.addColorStop(0, "#3b352f");
    stG.addColorStop(0.35, "#242124");
    stG.addColorStop(1, "#121218");
    ctx.fillStyle = stG;
    ctx.fillRect(cx - halfW, sy, halfW * 2, stepH);
    // Basamak dudağında altın kubbe ışık parıltısı
    ctx.strokeStyle = withAlpha("#fde68a", 0.14 + (1 - u) * 0.22);
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(cx - halfW, sy + 1);
    ctx.lineTo(cx + halfW, sy + 1);
    ctx.stroke();
  }

  // Alt taş avluda Kubbetü's-Sahra altın yansıması (fotoğrafik screen)
  ctx.globalCompositeOperation = "screen";
  const reflG = ctx.createRadialGradient(cx, H * 0.82, 22, cx, H * 0.84, 340);
  reflG.addColorStop(0, withAlpha("#facc15", 0.16 + lightProg * 0.12));
  reflG.addColorStop(0.55, withAlpha("#0ea5e9", 0.06));
  reflG.addColorStop(1, "transparent");
  ctx.fillStyle = reflG;
  ctx.beginPath();
  ctx.ellipse(cx, H * 0.84, 310, 120, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // 5. KATMAN: İsrâ Gecesi Semâvî Yükseliş Nur Huzmeleri & 2 Kudüs Pirinç Kandili
  const rayA = (isIsra ? 0.13 : 0.09) + lightProg * 0.12 + speakBoost * 0.03;
  drawVolumetricShaft(ctx, cx, 0, 155, cx, H * 0.96, 360, "#fef3c7", rayA);
  drawVolumetricShaft(ctx, cx - 120, 0, 115, cx - 190, H * 0.92, 260, isIsra ? "#93c5fd" : "#fde68a", rayA * 0.68);
  drawVolumetricShaft(ctx, cx + 130, 0, 115, cx + 210, H * 0.92, 260, "#fde68a", rayA * 0.68);

  drawHangingLantern(ctx, W * 0.15 + panX * 0.55, H * 0.05, 148, 0.88, t, 1.4, "#fde68a");
  drawHangingLantern(ctx, W * 0.85 + panX * 0.55, H * 0.05, 148, 0.88, t, 4.2, "#fbbf24");

  // 6. KATMAN: 3-Nokta Sinema Işığı + Altın Zerreler + Ön-Plan Kudüs Taş Sütunları
  drawThreePointLighting(ctx, W, H, {
    keyX: cx,
    keyY: apexY,
    keyColor: "#fef08a",
    keyRadius: W * 0.72,
    keyAlpha: 0.16 + lightProg * 0.14,
    fillX: W * 0.18,
    fillY: H * 0.28,
    fillColor: "#38bdf8",
    fillRadius: W * 0.6,
    fillAlpha: 0.14,
    rimX: cx,
    rimY: terraceY + 140,
    rimColor: "#f59e0b",
    rimRadius: W * 0.52,
    rimAlpha: 0.12,
  });

  drawDriftingDustAndSmoke(ctx, W, H, t, seed + 173, {
    mode: "sacred_motes",
    color: "#fde68a",
    secondaryColor: "#bae6fd",
    density: 0.62,
    windX: 9,
    riseSpeed: 20,
  });

  drawForegroundFramingSilhouette(ctx, W, H, "courtyard_columns", panX, "#060812", "#fde68a");
  drawColorTempGrade(ctx, W, H, isIsra ? -0.18 + lightProg * 0.28 : 0.04 + lightProg * 0.36, 0.36);
}

export function renderSiyerMekkeWorld(bgId: string, input: CinemaSceneInput): boolean {
  if (!SIYER_MEKKE_WORLD_IDS.has(bgId)) {
    return false;
  }
  if (bgId === "bg_mecca_571_dawn_streets") {
    renderMecca571Streets(input, false);
    return true;
  }
  if (bgId === "bg_ibrahim_barren_valley_mecca") {
    renderMecca571Streets(input, true);
    return true;
  }
  if (bgId === "bg_kaaba_courtyard") {
    renderKaabaSanctuary3D(input, "courtyard");
    return true;
  }
  if (bgId === "bg_kaaba_sacred_sanctuary" || bgId === "bg_maide_kaaba_qiyam_pillar") {
    renderKaabaSanctuary3D(input, "sanctuary");
    return true;
  }
  if (bgId === "bg_fil_1_kaaba_protected_571") {
    renderKaabaSanctuary3D(input, "fil571");
    return true;
  }
  if (bgId === "bg_bakara_kaaba_foundations_rise") {
    renderKaabaSanctuary3D(input, "foundations");
    return true;
  }
  if (bgId === "bg_alak_1_hira_iqra_first_revelation") {
    renderHiraCaveNurMountain(input, true);
    return true;
  }
  if (bgId === "bg_hira_cave_horizon" || bgId === "bg_cave_light") {
    renderHiraCaveNurMountain(input, false);
    return true;
  }
  if (bgId === "bg_medina_green_dome_dawn" || bgId === "bg_prophets_green_dome") {
    renderMedinaGreenDome(input, "green_dome");
    return true;
  }
  if (bgId === "bg_tevbe_quba_mosque_dawn") {
    renderMedinaGreenDome(input, "quba");
    return true;
  }
  if (bgId === "bg_medina_alley") {
    renderMedinaLanternAlley(input);
    return true;
  }
  if (bgId === "bg_kisra_palace_extinguished_fire" || bgId === "bg_volcanic_obsidian_mist") {
    renderKisraPalaceExtinguishedFire(input);
    return true;
  }
  if (bgId === "bg_isra_haram_to_aqsa_night") {
    renderQudsAqsaIsra(input, "isra_night");
    return true;
  }
  if (bgId === "bg_jerusalem_golden_rock_dawn") {
    renderQudsAqsaIsra(input, "golden_dawn");
    return true;
  }
  if (bgId === "bg_aqsa_courtyard_twilight") {
    renderQudsAqsaIsra(input, "aqsa_twilight");
    return true;
  }
  return false;
}
