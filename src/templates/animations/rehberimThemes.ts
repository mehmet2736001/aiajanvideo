/**
 * Rehberim Kur'an — Özgün Kurumsal Arka Plan Motoru (`rehberimThemes.ts`)
 * =======================================================================
 * %100 Hanefî figürsüz, prosedürel 2D Canvas kurumsal arka plan kütüphanesi.
 * Kalıcı Marka İmzası (`safir_kehribar` — Saf Yön C: Rehberim Kur'an Canlı Marka Evreni):
 *   - Doğrudan Rehberim Kur'an logosunun canlı renk geçişi:
 *     Parlak Kobalt Safir (#0F3A80 → #165498) → Sıcak Gün Batımı Turuncusu (#C46224 → #8A3C16)
 *   - Merkezde veri sahnesini bölen gereksiz usturlap/çember YOKTUR.
 *   - Yalnızca nefes alan gün batımı halesi, ince altın dış çerçeve ve 4 köşe 8 köşeli Selçuklu yıldızı.
 */

export type RehberimThemeId = 'safir_kehribar' | 'gece_lacivert';

export const DEFAULT_REHBERIM_THEME: RehberimThemeId = 'safir_kehribar';

export interface BackdropDrawOptions {
  /** Geriye dönük uyumluluk için tutulur (Saf Yön C'de merkez daire çizilmez) */
  geometryCenterYRatio?: number;
  /** Dış çerçeve & köşe yıldızları görünürlük çarpanı (varsayılan 1.0) */
  geometryOpacityScale?: number;
}

/** Zarif 8 köşeli Selçuklu köşe yıldızı çizer */
function drawCornerEightStar(
  ctx: CanvasRenderingContext2D,
  px: number,
  py: number,
  r: number,
  strokeStyle: string,
  lineWidth = 2.0,
): void {
  ctx.beginPath();
  for (let k = 0; k < 16; k++) {
    const a = (k * Math.PI) / 8;
    const rad = k % 2 === 0 ? r : r * 0.56;
    const x = px + Math.cos(a) * rad;
    const y = py + Math.sin(a) * rad;
    if (k === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.closePath();
  ctx.strokeStyle = strokeStyle;
  ctx.lineWidth = lineWidth;
  ctx.stroke();
}

/**
 * 1080×1920 dikey tuvalde **Saf Yön C — Canlı Logo Safir-Kehribar**
 * arka planını merkezde gereksiz daire/kalabalık olmadan pürüzsüz çizer.
 */
export function drawRehberimBackdrop(
  ctx: CanvasRenderingContext2D,
  W: number,
  H: number,
  t: number,
  themeId: RehberimThemeId = DEFAULT_REHBERIM_THEME,
  opts: BackdropDrawOptions = {},
): void {
  const cx = W * 0.5;
  const geoScale = opts.geometryOpacityScale ?? 1.0;

  if (themeId === 'gece_lacivert') {
    const bgGrad = ctx.createRadialGradient(cx, H * 0.46, 40, cx, H * 0.46, H * 0.66);
    bgGrad.addColorStop(0, '#10223C');
    bgGrad.addColorStop(0.45, '#091527');
    bgGrad.addColorStop(0.85, '#050C18');
    bgGrad.addColorStop(1, '#030710');
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, W, H);
    return;
  }

  // ==========================================================================
  // SAF YÖN C: REHBERİM KUR'AN CANLI MARKA EVRENİ (KOBALT SAFİR → KEHRİBAR)
  // ==========================================================================
  const skyGrad = ctx.createLinearGradient(0, 0, 0, H);
  skyGrad.addColorStop(0.0, '#0F3A80');   // Parlak Kobalt Safir (üst)
  skyGrad.addColorStop(0.46, '#165498');  // Canlı Safir Kubbe (orta-üst)
  skyGrad.addColorStop(0.62, '#4A5A76');  // Yumuşak Safir-Kehribar Şafak Geçişi
  skyGrad.addColorStop(0.78, '#C46224');  // Logonun Sıcak Gün Batımı Turuncusu
  skyGrad.addColorStop(1.0, '#8A3C16');   // Derin Bakır-Kehribar (alt)
  ctx.fillStyle = skyGrad;
  ctx.fillRect(0, 0, W, H);

  // Ufuk çizgisinde yumuşak nefes alan sıcak altın-kehribar gün batımı halesi
  const pulse = 0.92 + 0.08 * Math.sin(t * 0.42);
  const horBloom = ctx.createRadialGradient(cx, H * 0.76, 30, cx, H * 0.76, W * 0.76);
  horBloom.addColorStop(0, `rgba(255, 174, 88, ${(0.34 * pulse).toFixed(3)})`);
  horBloom.addColorStop(0.5, `rgba(232, 126, 48, ${(0.14 * pulse).toFixed(3)})`);
  horBloom.addColorStop(1, 'rgba(196, 98, 36, 0)');
  ctx.fillStyle = horBloom;
  ctx.fillRect(0, H * 0.45, W, H * 0.55);

  // Üst gök kubbede hafif safir derinlik ışığı
  const topBloom = ctx.createRadialGradient(cx, H * 0.32, 20, cx, H * 0.32, W * 0.65);
  topBloom.addColorStop(0, 'rgba(66, 146, 232, 0.22)');
  topBloom.addColorStop(1, 'rgba(22, 84, 152, 0)');
  ctx.fillStyle = topBloom;
  ctx.fillRect(0, 0, W, H * 0.68);

  // ==========================================================================
  // SADE İNCE ALTIN KENAR ÇERÇEVESİ & 4 KÖŞE SELÇUKLU YILDIZI (DAİRESİZ!)
  // ==========================================================================
  if (geoScale > 0.01) {
    ctx.save();
    const pad = 28;
    ctx.strokeStyle = `rgba(255, 230, 164, ${(0.42 * geoScale).toFixed(3)})`;
    ctx.lineWidth = 2.2;
    ctx.strokeRect(pad, pad, W - pad * 2, H - pad * 2);

    const cornerOff = 54;
    const starCol = `rgba(255, 230, 164, ${(0.52 * geoScale).toFixed(3)})`;
    for (const [sx, sy] of [
      [cornerOff, cornerOff],
      [W - cornerOff, cornerOff],
      [cornerOff, H - cornerOff],
      [W - cornerOff, H - cornerOff],
    ] as const) {
      drawCornerEightStar(ctx, sx, sy, 26, starCol, 1.8);
    }
    ctx.restore();
  }
}

/**
 * 6.236 noktalı Kur'ân Nokta Pusulası'nın canlı safir-kehribar arka plan üstünde
 * %100 jilet gibi okunması için yalnızca pusulanın arkasına buzlu safir odak çerçevesi çizer.
 */
export function drawFrostedMatrixSanctuary(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  opacity: number,
): void {
  if (opacity <= 0.01) return;
  const pad = 28;
  const rx = x - pad;
  const ry = y - pad;
  const rw = w + pad * 2;
  const rh = h + pad * 2;
  const r = 28;

  ctx.save();
  ctx.beginPath();
  ctx.moveTo(rx + r, ry);
  ctx.lineTo(rx + rw - r, ry);
  ctx.quadraticCurveTo(rx + rw, ry, rx + rw, ry + r);
  ctx.lineTo(rx + rw, ry + rh - r);
  ctx.quadraticCurveTo(rx + rw, ry + rh, rx + rw - r, ry + rh);
  ctx.lineTo(rx + r, ry + rh);
  ctx.quadraticCurveTo(rx, ry + rh, rx, ry + rh - r);
  ctx.lineTo(rx, ry + r);
  ctx.quadraticCurveTo(rx, ry, rx + r, ry);
  ctx.closePath();

  ctx.fillStyle = `rgba(6, 20, 44, ${(0.52 * opacity).toFixed(3)})`;
  ctx.fill();
  ctx.strokeStyle = `rgba(255, 226, 154, ${(0.46 * opacity).toFixed(3)})`;
  ctx.lineWidth = 2.0;
  ctx.stroke();
  ctx.restore();
}
