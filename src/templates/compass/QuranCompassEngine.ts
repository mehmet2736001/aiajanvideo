/**
 * Rehberim Kur'an — Gerçek 114-Sûre / 6.236-Âyet "Kur'ân Nokta Pusulası" Geometri Motoru
 * ======================================================================================
 * Ekrandaki her bir nokta (0..6235) sırasıyla gerçek bir Kur'ân âyetini temsil eder:
 *   - Varsayılan Mushaf Yönü (`rtl`, Sağdan Sola):
 *       1. nokta = Fâtiha 1:1 (sağ üst köşe: col=78, row=0)
 *       1..7. noktalar = Fâtiha Sûresi (col=78..72, row=0)
 *       8. nokta = Bakara 2:1 (col=71, row=0) -> 8..293. noktalar = Bakara (286 âyet)
 *       6231..6236. noktalar = Nâs Sûresi (114:1..6)
 *
 * Her sûre için çok satırlı birleşik ortogonal poligon (`computeSurahPolygons`) hesaplar;
 * böylece hiçbir komşu sûre noktası asla başka bir sûrenin çerçevesine girmez!
 */

export type CompassDirection = 'rtl' | 'ltr';

export const COMPASS_COLS = 79;
export const COMPASS_ROWS = 79;
export const TOTAL_QURAN_VERSES = 6236;

/** 114 Sûrenin kesin âyet sayıları (Hafs Mushafı — toplam = 6.236) */
export const SURAH_AYAH_COUNTS: readonly number[] = [
  7, 286, 200, 176, 120, 165, 206, 75, 129, 109, 123, 111, 43, 52, 99, 128,
  111, 110, 98, 135, 112, 78, 118, 64, 77, 227, 93, 88, 69, 60, 34, 30,
  73, 54, 45, 83, 182, 88, 75, 85, 54, 53, 89, 59, 37, 35, 38, 29,
  18, 45, 60, 49, 62, 55, 78, 96, 29, 22, 24, 13, 14, 11, 11, 18,
  12, 12, 30, 52, 52, 44, 28, 28, 20, 56, 40, 31, 50, 40, 46, 42,
  29, 19, 36, 25, 22, 17, 19, 26, 30, 20, 15, 21, 11, 8, 8, 19,
  5, 8, 8, 11, 11, 8, 3, 9, 5, 4, 7, 3, 6, 3, 5, 4,
  5, 6,
];

/** Diyanet / İslâmî Türkçe imlâya %100 uygun 114 sûre adı (1..114) */
export const CANONICAL_SURAH_NAMES_TR: readonly string[] = [
  'Fâtiha', 'Bakara', 'Âl-i İmrân', 'Nisâ', 'Mâide', "En'âm", "A'râf", 'Enfâl',
  'Tevbe', 'Yûnus', 'Hûd', 'Yûsuf', "Ra'd", 'İbrâhîm', 'Hicr', 'Nahl',
  'İsrâ', 'Kehf', 'Meryem', 'Tâhâ', 'Enbiyâ', 'Hac', "Mü'minûn", 'Nûr',
  'Furkân', 'Şuarâ', 'Neml', 'Kasas', 'Ankebût', 'Rûm', 'Lokmân', 'Secde',
  'Ahzâb', "Sebe'", 'Fâtır', 'Yâsîn', 'Sâffât', 'Sâd', 'Zümer', "Mü'min",
  'Fussilet', 'Şûrâ', 'Zuhruf', 'Duhân', 'Câsiye', 'Ahkâf', 'Muhammed', 'Fetih',
  'Hucurât', 'Kâf', 'Zâriyât', 'Tûr', 'Necm', 'Kamer', 'Rahmân', 'Vâkıa',
  'Hadîd', 'Mücâdele', 'Haşr', 'Mümtehine', 'Saf', "Cum'a", 'Münâfikûn', 'Tegâbün',
  'Talâk', 'Tahrîm', 'Mülk', 'Kalem', 'Hâkka', 'Meâric', 'Nûh', 'Cin',
  'Müzzemmil', 'Müddessir', 'Kıyâme', 'İnsân', 'Mürselât', "Nebe'", 'Nâziât', 'Abese',
  'Tekvîr', 'İnfitâr', 'Mutaffifîn', 'İnşikâk', 'Burûc', 'Târık', "A'lâ", 'Gâşiye',
  'Fecr', 'Beled', 'Şems', 'Leyl', 'Duhâ', 'İnşirâh', 'Tîn', 'Alak',
  'Kadir', 'Beyyine', 'Zilzâl', 'Âdiyât', 'Kâria', 'Tekâsür', 'Asr', 'Hümeze',
  'Fîl', 'Kureyş', 'Mâûn', 'Kevser', 'Kâfirûn', 'Nasr', 'Tebbet', 'İhlâs',
  'Felak', 'Nâs',
];

export interface SurahSpan {
  surahId: number;     // 1..114
  surahName: string;
  ayahCount: number;
  startIndex: number;  // 0..6235
  endIndex: number;    // 0..6235
}

export interface GridPoint {
  gx: number; // grid corner coordinate (0..cols)
  gy: number; // grid corner coordinate (0..rows)
}

export interface SurahCompassGeometry {
  span: SurahSpan;
  /** Her kapalı sınır döngüsü saat yönünde grid köşe noktaları olarak verilir */
  loops: GridPoint[][];
  /** Sûrenin görsel ağırlık merkezi (etiket/ok yerleştirmek için grid birimi) */
  centroidCol: number;
  centroidRow: number;
}

/** 114 sûrenin kesin Mushaf başlangıç-bitiş tablosu */
export const SURAH_SPANS: readonly SurahSpan[] = (() => {
  const out: SurahSpan[] = [];
  let cursor = 0;
  for (let i = 0; i < SURAH_AYAH_COUNTS.length; i++) {
    const cnt = SURAH_AYAH_COUNTS[i];
    out.push({
      surahId: i + 1,
      surahName: CANONICAL_SURAH_NAMES_TR[i],
      ayahCount: cnt,
      startIndex: cursor,
      endIndex: cursor + cnt - 1,
    });
    cursor += cnt;
  }
  return out;
})();

/** 0..6235 indeksini 1..114 sûre ve 1..N âyet adresine çevirir */
export const mushafIndexToSurahAyah = (
  index: number,
): { surahId: number; surahName: string; ayahId: number; span: SurahSpan } => {
  const clamped = Math.max(0, Math.min(TOTAL_QURAN_VERSES - 1, Math.floor(index)));
  // İkili arama (114 sûre -> en fazla 7 adım)
  let lo = 0;
  let hi = SURAH_SPANS.length - 1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    const sp = SURAH_SPANS[mid];
    if (clamped < sp.startIndex) hi = mid - 1;
    else if (clamped > sp.endIndex) lo = mid + 1;
    else {
      return {
        surahId: sp.surahId,
        surahName: sp.surahName,
        ayahId: clamped - sp.startIndex + 1,
        span: sp,
      };
    }
  }
  const last = SURAH_SPANS[SURAH_SPANS.length - 1];
  return { surahId: last.surahId, surahName: last.surahName, ayahId: last.ayahCount, span: last };
};

/** 0..6235 indeksini (col, row) pusula hücresine çevirir (varsayılan: RTL Mushaf yönü) */
export const mushafIndexToGrid = (
  index: number,
  cols: number = COMPASS_COLS,
  direction: CompassDirection = 'rtl',
): { col: number; row: number } => {
  const clamped = Math.max(0, Math.min(TOTAL_QURAN_VERSES - 1, Math.floor(index)));
  const row = Math.floor(clamped / cols);
  const posInRow = clamped % cols;
  const col = direction === 'rtl' ? cols - 1 - posInRow : posInRow;
  return { col, row };
};

interface DirectedEdge {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  dir: number; // 0=R, 1=D, 2=L, 3=U
  used: boolean;
}

/**
 * Herhangi bir sûrenin (`startIndex..endIndex`) kapsadığı tüm `(col, row)` hücrelerinin
 * TAM BİRLEŞİK ORTOGONAL SINIR POLİGON(LAR)INI yönlü kenar zincirleme (boundary tracing)
 * algoritmasıyla sıfır hata ve sıfır komşu taşması ile hesaplar.
 */
export const computeSurahPolygons = (
  span: SurahSpan,
  cols: number = COMPASS_COLS,
  direction: CompassDirection = 'rtl',
): SurahCompassGeometry => {
  const occupied = new Set<string>();
  const cells: Array<{ c: number; r: number }> = [];
  let sumC = 0;
  let sumR = 0;

  for (let idx = span.startIndex; idx <= span.endIndex; idx++) {
    const { col, row } = mushafIndexToGrid(idx, cols, direction);
    occupied.add(`${col},${row}`);
    cells.push({ c: col, r: row });
    sumC += col;
    sumR += row;
  }

  // Her dolu hücrenin boş komşuya bakan kenarlarını saat yönünde (CW) ekle
  const edges: DirectedEdge[] = [];
  const byStart = new Map<string, DirectedEdge[]>();
  const addEdge = (x1: number, y1: number, x2: number, y2: number, dir: number) => {
    const e: DirectedEdge = { x1, y1, x2, y2, dir, used: false };
    edges.push(e);
    const key = `${x1},${y1}`;
    const list = byStart.get(key);
    if (list) list.push(e);
    else byStart.set(key, [e]);
  };

  for (const { c, r } of cells) {
    if (!occupied.has(`${c},${r - 1}`)) addEdge(c, r, c + 1, r, 0);         // Üst kenar: sağa
    if (!occupied.has(`${c + 1},${r}`)) addEdge(c + 1, r, c + 1, r + 1, 1); // Sağ kenar: aşağı
    if (!occupied.has(`${c},${r + 1}`)) addEdge(c + 1, r + 1, c, r + 1, 2); // Alt kenar: sola
    if (!occupied.has(`${c - 1},${r}`)) addEdge(c, r + 1, c, r, 3);         // Sol kenar: yukarı
  }

  const loops: GridPoint[][] = [];
  for (const startEdge of edges) {
    if (startEdge.used) continue;
    const rawPts: GridPoint[] = [];
    let curr: DirectedEdge | undefined = startEdge;
    let guard = 0;
    const maxSteps = edges.length + 4;

    while (curr && !curr.used && guard < maxSteps) {
      curr.used = true;
      rawPts.push({ gx: curr.x1, gy: curr.y1 });
      const candidates: DirectedEdge[] = (byStart.get(`${curr.x2},${curr.y2}`) || []).filter(
        (e: DirectedEdge) => !e.used,
      );
      if (candidates.length === 0) break;
      if (candidates.length === 1) {
        curr = candidates[0];
      } else {
        // Çapraz temas köşesinde en dar sağa dönüşü seç (çakışmasız basit poligon)
        const prevDir: number = curr.dir;
        const turnOrder: number[] = [
          (prevDir + 1) % 4,
          prevDir,
          (prevDir + 3) % 4,
          (prevDir + 2) % 4,
        ];
        candidates.sort(
          (a: DirectedEdge, b: DirectedEdge) =>
            turnOrder.indexOf(a.dir) - turnOrder.indexOf(b.dir),
        );
        curr = candidates[0];
      }
      guard++;
    }

    // Doğrusal ara noktaları sadeleştir (temiz köşe poligonu)
    if (rawPts.length >= 4) {
      const simplified: GridPoint[] = [];
      const n = rawPts.length;
      for (let i = 0; i < n; i++) {
        const prev = rawPts[(i - 1 + n) % n];
        const pt = rawPts[i];
        const next = rawPts[(i + 1) % n];
        const collinearX = prev.gx === pt.gx && pt.gx === next.gx;
        const collinearY = prev.gy === pt.gy && pt.gy === next.gy;
        if (!collinearX && !collinearY) {
          simplified.push(pt);
        }
      }
      if (simplified.length >= 3) {
        loops.push(simplified);
      }
    }
  }

  const count = Math.max(1, cells.length);
  return {
    span,
    loops,
    centroidCol: sumC / count,
    centroidRow: sumR / count,
  };
};

/** Tüm 114 sûrenin sınır poligonlarını tek seferde önceden hesaplar (O(6236) -> < 4 ms) */
export const buildAllSurahGeometries = (
  cols: number = COMPASS_COLS,
  direction: CompassDirection = 'rtl',
): SurahCompassGeometry[] => {
  return SURAH_SPANS.map((span) => computeSurahPolygons(span, cols, direction));
};

/**
 * Bir sûrenin tam ortogonal sınır poligonunu (%20 şeffaf dolgu + keskin çerçeve)
 * köşeleri mikro-yuvarlatılmış (`cornerRadius`) müze kalitesinde çizer.
 */
export const drawSurahPolygonRegion = (
  ctx: CanvasRenderingContext2D,
  geom: SurahCompassGeometry,
  originX: number,
  originY: number,
  step: number,
  opts: {
    fillStyle?: string;
    strokeStyle?: string;
    lineWidth?: number;
    glowColor?: string;
    glowBlur?: number;
    cornerRadius?: number;
    insetPx?: number;
  },
): void => {
  const cr = Math.min(opts.cornerRadius ?? 3.5, step * 0.42);
  const inset = opts.insetPx ?? 0;

  ctx.save();
  if (opts.glowColor && (opts.glowBlur ?? 0) > 0) {
    ctx.shadowColor = opts.glowColor;
    ctx.shadowBlur = opts.glowBlur ?? 10;
  }

  for (const loop of geom.loops) {
    const n = loop.length;
    if (n < 3) continue;

    // Grid köşelerini (gx, gy) kesin piksel koordinatlarına dönüştür
    // Hücre (c, r) merkezi: (originX + c*step, originY + r*step)
    // Hücre kutusu: [c - 0.5, c + 0.5] x [r - 0.5, r + 0.5]
    const pts = loop.map((p) => ({
      x: originX + (p.gx - 0.5) * step,
      y: originY + (p.gy - 0.5) * step,
    }));

    ctx.beginPath();
    for (let i = 0; i < n; i++) {
      const prev = pts[(i - 1 + n) % n];
      const curr = pts[i];
      const next = pts[(i + 1) % n];

      const dx1 = curr.x - prev.x;
      const dy1 = curr.y - prev.y;
      const len1 = Math.hypot(dx1, dy1) || 1;

      const dx2 = next.x - curr.x;
      const dy2 = next.y - curr.y;
      const len2 = Math.hypot(dx2, dy2) || 1;

      const r = Math.min(cr, len1 * 0.42, len2 * 0.42);
      const pStartX = curr.x - (dx1 / len1) * r;
      const pStartY = curr.y - (dy1 / len1) * r;
      const pEndX = curr.x + (dx2 / len2) * r;
      const pEndY = curr.y + (dy2 / len2) * r;

      if (i === 0) ctx.moveTo(pStartX, pStartY);
      else ctx.lineTo(pStartX, pStartY);

      ctx.quadraticCurveTo(curr.x, curr.y, pEndX, pEndY);
    }
    ctx.closePath();

    if (opts.fillStyle) {
      ctx.fillStyle = opts.fillStyle;
      ctx.fill();
    }
    if (opts.strokeStyle && (opts.lineWidth ?? 1.5) > 0) {
      ctx.strokeStyle = opts.strokeStyle;
      ctx.lineWidth = Math.max(0.5, (opts.lineWidth ?? 1.6) - inset * 0.1);
      ctx.lineJoin = 'round';
      ctx.stroke();
    }
  }
  ctx.restore();
};
