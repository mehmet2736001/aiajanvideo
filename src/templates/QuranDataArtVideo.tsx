import React, { useLayoutEffect, useMemo, useRef } from 'react';
import { AbsoluteFill, Audio, Img, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { AyetEndRosette } from '../components/AyetEndRosette';
import { EDITORIAL_SERIF, ZAKIRUN_ARABIC_FONT } from '../fonts';
import { clamp, finiteOr } from './animations/mathUtils';
import {
  DEFAULT_REHBERIM_THEME,
  drawFrostedMatrixSanctuary,
  drawRehberimBackdrop,
  type RehberimThemeId,
} from './animations/rehberimThemes';
import {
  buildAllSurahGeometries,
  drawSurahPolygonRegion,
  mushafIndexToGrid,
  mushafIndexToSurahAyah,
  SURAH_SPANS,
  type CompassDirection,
} from './compass/QuranCompassEngine';

export const HANEFI_NON_FIGURATIVE_LOCK = true as const;

export interface QuranWordOccurrence {
  seq: number;
  mushafIndex: number;
  surahId: number;
  surahName: string;
  ayahId: number;
  arabicWord?: string;
  sameAyahIndex?: number;
  sameAyahTotal?: number;
}

export interface QuranProofAyah {
  surahNo: number;
  ayahNo: number;
  refLabel: string;
  arabicText: string;
  turkishText: string;
  mealSource?: string;
  arabicGoldWords?: string[];
  arabicBlueWords?: string[];
  turkishGoldWords?: string[];
  turkishBlueWords?: string[];
  revealSec?: number;
}

export interface QuranPairSide {
  arabic: string;
  translit: string;
  meaning: string;
  count: number;
  distinctSurahCount?: number;
  distinctAyahCount?: number;
  verseIndices: number[];
  occurrences?: QuranWordOccurrence[];
}

export interface QuranSymmetryPair {
  id: string;
  startSec: number;
  scanStartSec: number;
  leftScanStartSec?: number;
  leftScanEndSec?: number;
  rightScanStartSec?: number;
  rightScanEndSec?: number;
  scanEndSec: number;
  impactSec: number;
  endSec: number;
  left: QuranPairSide;
  right: QuranPairSide;
  proofAyah?: QuranProofAyah;
}

export interface QuranOrbitalBeat {
  id: string;
  startSec: number;
  scanStartSec: number;
  scanEndSec: number;
  orbitLockSec: number;
  proofRevealSec: number;
  endSec: number;
  arabic: string;
  translit: string;
  meaning: string;
  count: number;
  distinctSurahCount?: number;
  distinctAyahCount?: number;
  verseIndices: number[];
  occurrences?: QuranWordOccurrence[];
  proofAyah: QuranProofAyah;
}

export interface QuranClimaxBeat {
  startSec: number;
  sweepStartSec: number;
  sweepEndSec: number;
  proofRevealSec: number;
  dissolveStartSec: number;
  endSec: number;
  proofAyah: QuranProofAyah;
  footnote?: string;
}

export interface QuranOutroBeat {
  startSec: number;
  lockSec: number;
  endSec: number;
  brandLogo?: string;
  arabicEmblem: string;
  brandTitle: string;
  brandSubtitle: string;
}

export interface QuranCalibrationBeats {
  fatihaClickStartSec: number;
  fatihaClickEndSec: number;
  fatihaBoxLockSec: number;
  bakaraDot8Sec: number;
  bakaraPolygonSec: number;
  allSurahsSweepStartSec: number;
}

export interface QuranDataArtProps {
  slug: string;
  title: string;
  totalVerses?: number;
  matrixCols?: number;
  matrixRows?: number;
  compassDirection?: CompassDirection;
  enableCalibrationZoom?: boolean;
  hookLines?: string[];
  calibrationLines?: string[];
  calibrationHighlight?: string;
  firstVerseLabel?: string;
  themeId?: RehberimThemeId;
  audioFile?: string;
  audioMode?: 'acoustic_pure' | 'narrated_hybrid';
  timeline: {
    fps?: number;
    totalDurationSec: number;
    coalesceStart: number;
    coalesceEnd: number;
    calibrationStart: number;
    calibrationEnd: number;
    calibration?: QuranCalibrationBeats;
    pairs: QuranSymmetryPair[];
    orbital: QuranOrbitalBeat;
    climax: QuranClimaxBeat;
    outro: QuranOutroBeat;
  };
}

// ============================================================================
// DETERMINISTIC MATH & EASING HELPERS
// ============================================================================
const smoothstep = (edge0: number, edge1: number, x: number): number => {
  if (edge1 <= edge0) return x >= edge1 ? 1 : 0;
  const p = clamp((x - edge0) / (edge1 - edge0), 0, 1);
  return p * p * (3 - 2 * p);
};

const easeOutCubic = (x: number): number => {
  const c = clamp(x, 0, 1);
  return 1 - (1 - c) ** 3;
};

const easeInOutCubic = (x: number): number => {
  const c = clamp(x, 0, 1);
  return c < 0.5 ? 4 * c * c * c : 1 - ((-2 * c + 2) ** 3) / 2;
};

const easeOutExpo = (x: number): number => {
  const c = clamp(x, 0, 1);
  return c >= 1 ? 1 : 1 - Math.pow(2, -10 * c);
};

const createPrng = (seed: number) => {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
};

const resolveAudioSrc = (raw?: string): string => {
  if (!raw || typeof raw !== 'string') return '';
  const trimmed = raw.trim();
  if (!trimmed || trimmed.includes('\x00') || trimmed.includes('..')) return '';
  if (/^(https?:|data:|blob:)/i.test(trimmed)) return trimmed;
  try {
    return staticFile(trimmed.replace(/^\/?public\//, '').replace(/^\//, ''));
  } catch {
    return trimmed;
  }
};

export const computeQuranDataArtFrames = (props: Partial<QuranDataArtProps>, fps = 30): number => {
  const sec = finiteOr(props?.timeline?.totalDurationSec ?? 58.0, 58.0);
  return Math.max(90, Math.ceil(sec * fps));
};

// ============================================================================
// PALETTE (CELESTIAL AMBER-GOLD & SAPPHIRE-ICE DISCIPLINE)
// ============================================================================
const GOLD_PRIMARY = '#F2CA72';
const GOLD_BRIGHT = '#FFF2C8';
const GOLD_GLOW = 'rgba(242, 202, 114, 0.56)';
const BLUE_PRIMARY = '#95CCFF';
const BLUE_BRIGHT = '#E6F4FF';
const BLUE_GLOW = 'rgba(149, 204, 255, 0.58)';
const TEXT_WHITE = '#F4F8FF';
const TEXT_MUTED = 'rgba(202, 219, 240, 0.84)';

// ============================================================================
// PRECOMPUTED 6,236 VERSE PARTICLES (MUSHAF RTL DIRECTION BY DEFAULT)
// ============================================================================
interface VerseDotMeta {
  idx: number;
  col: number;
  row: number;
  rowNorm: number;
  surahId: number;
  scatterX: number;
  scatterY: number;
  scatterDelay: number;
  dissolveAngle: number;
  dissolveRadius: number;
  dissolveSpin: number;
}

const buildVerseDots = (
  totalVerses: number,
  cols: number,
  direction: CompassDirection,
): VerseDotMeta[] => {
  const rnd = createPrng(0x6236a7e1);
  const rows = Math.ceil(totalVerses / cols);
  const list: VerseDotMeta[] = new Array(totalVerses);
  for (let i = 0; i < totalVerses; i++) {
    const { col, row } = mushafIndexToGrid(i, cols, direction);
    const rowNorm = row / Math.max(1, rows - 1);
    const { surahId } = mushafIndexToSurahAyah(i);

    const angle = rnd() * Math.PI * 2;
    const dist = 240 + rnd() * 760;
    const scatterX = 540 + Math.cos(angle) * dist * 0.92;
    const scatterY = 980 + Math.sin(angle) * dist * 0.85 + (rnd() - 0.35) * 380;

    list[i] = {
      idx: i,
      col,
      row,
      rowNorm,
      surahId,
      scatterX,
      scatterY,
      scatterDelay: (1 - rowNorm) * 0.42 + rnd() * 0.22,
      dissolveAngle: rnd() * Math.PI * 2,
      dissolveRadius: 110 + rnd() * 420,
      dissolveSpin: (rnd() > 0.5 ? 1 : -1) * (1.2 + rnd() * 2.1),
    };
  }
  return list;
};

interface GrainDot {
  x: number;
  y: number;
  a: number;
  r: number;
}

const buildAmbientDust = (): GrainDot[] => {
  const rnd = createPrng(0x114f903c);
  const arr: GrainDot[] = [];
  for (let i = 0; i < 280; i++) {
    arr.push({
      x: rnd() * 1080,
      y: rnd() * 1920,
      a: 0.03 + rnd() * 0.07,
      r: 0.7 + rnd() * 1.35,
    });
  }
  return arr;
};

/** Ensures every side has a full normalized `QuranWordOccurrence[]` list even on legacy props */
const ensureOccurrences = (
  side: Pick<QuranPairSide, 'verseIndices' | 'occurrences' | 'arabic'>,
): QuranWordOccurrence[] => {
  if (side.occurrences && side.occurrences.length > 0) {
    return side.occurrences;
  }
  const indices = side.verseIndices || [];
  const totals = new Map<number, number>();
  for (const idx of indices) totals.set(idx, (totals.get(idx) || 0) + 1);
  const seen = new Map<number, number>();
  return indices.map((mIdx, k) => {
    const info = mushafIndexToSurahAyah(mIdx);
    const cur = (seen.get(mIdx) || 0) + 1;
    seen.set(mIdx, cur);
    return {
      seq: k + 1,
      mushafIndex: mIdx,
      surahId: info.surahId,
      surahName: info.surahName,
      ayahId: info.ayahId,
      arabicWord: side.arabic,
      sameAyahIndex: cur,
      sameAyahTotal: totals.get(mIdx) || 1,
    };
  });
};

/** Resolves sequential left/right scan windows (backwards compatible with legacy pair props) */
const resolvePairScanWindows = (pair: QuranSymmetryPair) => {
  const hasExplicit =
    typeof pair.leftScanStartSec === 'number' &&
    typeof pair.leftScanEndSec === 'number' &&
    typeof pair.rightScanStartSec === 'number' &&
    typeof pair.rightScanEndSec === 'number';
  if (hasExplicit) {
    return {
      leftStart: pair.leftScanStartSec as number,
      leftEnd: pair.leftScanEndSec as number,
      rightStart: pair.rightScanStartSec as number,
      rightEnd: pair.rightScanEndSec as number,
    };
  }
  const mid = pair.scanStartSec + (pair.scanEndSec - pair.scanStartSec) * 0.48;
  return {
    leftStart: pair.scanStartSec,
    leftEnd: Math.max(pair.scanStartSec + 0.5, mid - 0.12),
    rightStart: mid,
    rightEnd: pair.scanEndSec,
  };
};

/** Resolves exact calibration sub-beat timestamps */
const resolveCalibrationBeats = (
  calStart: number,
  calEnd: number,
  cal?: QuranCalibrationBeats,
): QuranCalibrationBeats => {
  if (cal) return cal;
  const dur = Math.max(2.0, calEnd - calStart);
  return {
    fatihaClickStartSec: calStart + dur * 0.08,
    fatihaClickEndSec: calStart + dur * 0.34,
    fatihaBoxLockSec: calStart + dur * 0.36,
    bakaraDot8Sec: calStart + dur * 0.56,
    bakaraPolygonSec: calStart + dur * 0.64,
    allSurahsSweepStartSec: calStart + dur * 0.80,
  };
};

// ============================================================================
// MONUMENTAL DUAL-COLOR HIGHLIGHTED TYPOGRAPHY HELPERS
// ============================================================================
const normalizeToken = (tok: string): string =>
  tok
    .replace(/[.,;:!?«»"“”'’()ۖۗۘۙۚۛۜ]/g, '')
    .trim()
    .toLowerCase();

const renderHighlightedTokens = (
  text: string,
  goldWords: string[] = [],
  blueWords: string[] = [],
  revealProgress = 1,
  isArabic = false,
) => {
  const tokens = (text || '').trim().split(/\s+/).filter(Boolean);
  const goldSet = new Set(goldWords.map(normalizeToken));
  const blueSet = new Set(blueWords.map(normalizeToken));

  return tokens.map((tok, idx) => {
    const norm = normalizeToken(tok);
    const isGold = goldSet.has(norm) || goldWords.some((g) => g && tok.includes(g));
    const isBlue = !isGold && (blueSet.has(norm) || blueWords.some((b) => b && tok.includes(b)));
    const tokenThreshold = tokens.length <= 1 ? 0 : idx / tokens.length;
    const tokAlpha = clamp((revealProgress - tokenThreshold * 0.72) / 0.28, 0, 1);

    let color = TEXT_WHITE;
    let textShadow = '0 4px 20px rgba(0, 0, 0, 0.55)';
    if (isGold) {
      color = GOLD_PRIMARY;
      textShadow = `0 0 26px ${GOLD_GLOW}, 0 2px 12px rgba(0,0,0,0.65)`;
    } else if (isBlue) {
      color = BLUE_PRIMARY;
      textShadow = `0 0 26px ${BLUE_GLOW}, 0 2px 12px rgba(0,0,0,0.65)`;
    }

    return (
      <span
        key={`${idx}-${tok}`}
        style={{
          color,
          textShadow,
          opacity: tokAlpha,
          display: 'inline-block',
          marginLeft: isArabic ? '0.26em' : undefined,
          marginRight: isArabic ? undefined : '0.24em',
          transform: `translateY(${(1 - tokAlpha) * 8}px)`,
        }}
      >
        {tok}
      </span>
    );
  });
};

// ============================================================================
// DEFAULT FALLBACK BLUEPRINT (FOR REMOTION STUDIO PREVIEW)
// ============================================================================
export const DEFAULT_QURAN_DATA_ART_PROPS: QuranDataArtProps = {
  slug: 'ref01-kuran-matematik-matrisi',
  title: "Kur'ân'daki Her Kelimeyi Saydık — 6.236 Âyet Kur'ân Nokta Pusulası",
  totalVerses: 6236,
  matrixCols: 79,
  matrixRows: 79,
  compassDirection: 'rtl',
  enableCalibrationZoom: true,
  hookLines: ["Kur'ân'daki her bir kelimeyi", 'eksiksiz saydık.'],
  calibrationLines: ['Her nokta bir âyet.', 'Tam 6.236 âyet.'],
  calibrationHighlight: '6.236',
  firstVerseLabel: 'FÂTİHA · 1–7',
  themeId: DEFAULT_REHBERIM_THEME,
  audioFile: '',
  audioMode: 'acoustic_pure',
  timeline: {
    fps: 30,
    totalDurationSec: 58.0,
    coalesceStart: 0.0,
    coalesceEnd: 3.0,
    calibrationStart: 3.0,
    calibrationEnd: 9.0,
    pairs: [
      {
        id: 'dunya_akhira',
        startSec: 9.0,
        scanStartSec: 9.4,
        leftScanStartSec: 9.4,
        leftScanEndSec: 12.1,
        rightScanStartSec: 12.35,
        rightScanEndSec: 15.05,
        scanEndSec: 15.05,
        impactSec: 15.25,
        endSec: 17.6,
        left: {
          arabic: 'الدُّنْيَا',
          translit: 'ED-DÜNYÂ',
          meaning: 'bu dünya',
          count: 115,
          verseIndices: Array.from({ length: 115 }, (_, i) => Math.floor((i * 5800) / 115) + 91),
        },
        right: {
          arabic: 'الْاٰخِرَةُ',
          translit: 'EL-ÂHİRE',
          meaning: 'âhiret yurdu',
          count: 115,
          verseIndices: Array.from({ length: 115 }, (_, i) => Math.floor((i * 6000) / 115) + 10),
        },
      },
      {
        id: 'qul_qalu',
        startSec: 17.6,
        scanStartSec: 18.0,
        leftScanStartSec: 18.0,
        leftScanEndSec: 20.6,
        rightScanStartSec: 20.85,
        rightScanEndSec: 23.45,
        scanEndSec: 23.45,
        impactSec: 23.65,
        endSec: 25.8,
        left: {
          arabic: 'قُلْ',
          translit: 'KUL',
          meaning: '“De ki”',
          count: 332,
          verseIndices: Array.from({ length: 332 }, (_, i) => Math.floor((i * 6140) / 332) + 86),
        },
        right: {
          arabic: 'قَالُوا',
          translit: 'KÂLÛ',
          meaning: '“Dediler”',
          count: 332,
          verseIndices: Array.from({ length: 332 }, (_, i) => Math.floor((i * 5850) / 332) + 17),
        },
      },
      {
        id: 'isa_adam',
        startSec: 25.8,
        scanStartSec: 26.2,
        leftScanStartSec: 26.2,
        leftScanEndSec: 28.6,
        rightScanStartSec: 28.85,
        rightScanEndSec: 31.25,
        scanEndSec: 31.25,
        impactSec: 31.45,
        endSec: 37.8,
        left: {
          arabic: 'ع۪يسٰى',
          translit: 'ÎSÂ',
          meaning: 'Hz. Îsâ',
          count: 25,
          verseIndices: Array.from({ length: 25 }, (_, i) => Math.floor((i * 5000) / 25) + 93),
        },
        right: {
          arabic: 'اٰدَمَ',
          translit: 'ÂDEM',
          meaning: 'Hz. Âdem',
          count: 25,
          verseIndices: Array.from({ length: 25 }, (_, i) => Math.floor((i * 3700) / 25) + 37),
        },
        proofAyah: {
          revealSec: 32.5,
          surahNo: 3,
          ayahNo: 59,
          refLabel: 'ÂL-İ İMRÂN 3:59',
          arabicText: 'اِنَّ مَثَلَ ع۪يسٰى عِنْدَ اللّٰهِ كَمَثَلِ اٰدَمَ',
          turkishText: "Allah nezdinde Îsâ'nın durumu, Âdem'in durumu gibidir.",
          arabicGoldWords: ['ع۪يسٰى'],
          arabicBlueWords: ['اٰدَمَ'],
          turkishGoldWords: ["Îsâ'nın"],
          turkishBlueWords: ["Âdem'in"],
        },
      },
    ],
    orbital: {
      id: 'shahr_12',
      startSec: 37.8,
      scanStartSec: 38.2,
      scanEndSec: 40.6,
      orbitLockSec: 41.8,
      proofRevealSec: 42.6,
      endSec: 46.8,
      arabic: 'شَهْرٌ',
      translit: 'ŞEHR',
      meaning: '“ay”, tekil hâliyle',
      count: 12,
      verseIndices: [191, 191, 200, 200, 223, 670, 765, 1270, 3617, 3617, 4524, 6127],
      proofAyah: {
        surahNo: 9,
        ayahNo: 36,
        refLabel: 'TEVBE 9:36',
        arabicText: 'اِنَّ عِدَّةَ الشُّهُورِ عِنْدَ اللّٰهِ اثْنَا عَشَرَ شَهْراً',
        turkishText: 'Allah katında ayların sayısı on ikidir.',
        arabicGoldWords: ['اثْنَا', 'عَشَرَ'],
        turkishGoldWords: ['on', 'ikidir.'],
      },
    },
    climax: {
      startSec: 46.8,
      sweepStartSec: 47.0,
      sweepEndSec: 49.3,
      proofRevealSec: 48.2,
      dissolveStartSec: 53.2,
      endSec: 54.8,
      proofAyah: {
        surahNo: 4,
        ayahNo: 82,
        refLabel: 'NİSÂ 4:82',
        arabicText:
          'اَفَلَا يَتَدَبَّرُونَ الْقُرْاٰنَۜ وَلَوْ كَانَ مِنْ عِنْدِ غَيْرِ اللّٰهِ لَوَجَدُوا ف۪يهِ اخْتِلَافاً كَث۪يراً',
        turkishText:
          "Hâlâ Kur'ân üzerinde gereği gibi düşünmeyecekler mi? Eğer o, Allah'tan başkası tarafından gelmiş olsaydı onda birçok tutarsızlık bulurlardı.",
        arabicBlueWords: ['يَتَدَبَّرُونَ'],
        arabicGoldWords: ['اخْتِلَافاً', 'كَث۪يراً'],
        turkishBlueWords: ['düşünmeyecekler'],
        turkishGoldWords: ['birçok', 'tutarsızlık'],
      },
      footnote: "Sayım: 114 Sûre · 6.236 Âyet · 77.429 Kelime · Hafs Mushafı · Diyanet Vakfı Meâli",
    },
    outro: {
      startSec: 54.0,
      lockSec: 55.25,
      endSec: 58.0,
      brandLogo: 'assets/branding/rehberim_kuran_logo.png',
      arabicEmblem: 'نُور',
      brandTitle: "REHBERİM KUR'AN",
      brandSubtitle: "KARE KARE KUR'ÂN-I KERÎM",
    },
  },
};

/** Helper: draw rounded rect clip path matching drawFrostedMatrixSanctuary */
const clipRoundedRect = (
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number,
) => {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
  ctx.clip();
};

/** Helper: draw crisp canvas pill badge with pointer arrow (stays pixel-locked inside calibration zoom!) */
const drawCanvasCalloutPill = (
  ctx: CanvasRenderingContext2D,
  text: string,
  centerX: number,
  centerY: number,
  targetX: number,
  targetY: number,
  tint: 'amber' | 'sapphire',
  alpha: number,
) => {
  if (alpha <= 0.02) return;
  ctx.save();
  ctx.globalAlpha = clamp(alpha, 0, 1);

  ctx.font = `600 21px "Segoe UI", "Inter", system-ui, sans-serif`;
  const textW = ctx.measureText(text).width;
  const padX = 20;
  const pillW = textW + padX * 2;
  const pillH = 42;
  const px = clamp(centerX - pillW * 0.5, 196, 884 - pillW);
  const py = centerY - pillH * 0.5;
  const r = 14;

  const isAmber = tint === 'amber';
  const strokeCol = isAmber ? 'rgba(248, 206, 108, 0.95)' : 'rgba(149, 206, 255, 0.95)';
  const fillCol = isAmber ? 'rgba(24, 18, 8, 0.86)' : 'rgba(8, 22, 46, 0.86)';
  const textCol = isAmber ? '#FFF0C2' : '#E6F4FF';

  // Connector line from pill edge toward target dot/box
  const fromX = clamp(targetX, px + 20, px + pillW - 20);
  const fromY = targetY > centerY ? py + pillH : py;
  ctx.strokeStyle = strokeCol;
  ctx.lineWidth = 2.0;
  ctx.beginPath();
  ctx.moveTo(fromX, fromY);
  ctx.lineTo(targetX, targetY);
  ctx.stroke();

  // Target anchor dot
  ctx.fillStyle = strokeCol;
  ctx.beginPath();
  ctx.arc(targetX, targetY, 4.5, 0, Math.PI * 2);
  ctx.fill();

  // Pill body
  ctx.beginPath();
  ctx.moveTo(px + r, py);
  ctx.lineTo(px + pillW - r, py);
  ctx.quadraticCurveTo(px + pillW, py, px + pillW, py + r);
  ctx.lineTo(px + pillW, py + pillH - r);
  ctx.quadraticCurveTo(px + pillW, py + pillH, px + pillW - r, py + pillH);
  ctx.lineTo(px + r, py + pillH);
  ctx.quadraticCurveTo(px, py + pillH, px, py + pillH - r);
  ctx.lineTo(px, py + r);
  ctx.quadraticCurveTo(px, py, px + r, py);
  ctx.closePath();

  ctx.fillStyle = fillCol;
  ctx.fill();
  ctx.strokeStyle = strokeCol;
  ctx.lineWidth = 1.8;
  ctx.stroke();

  // Text
  ctx.fillStyle = textCol;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(text, px + pillW * 0.5, centerY + 1);
  ctx.restore();
};

// ============================================================================
// MAIN REMOTION COMPOSITION — KUR'ÂN NOKTA PUSULASI + SEQUENTIAL SURAH PROOF
// ============================================================================
export const QuranDataArtVideo: React.FC<Partial<QuranDataArtProps>> = (rawProps) => {
  const frame = Math.max(0, finiteOr(useCurrentFrame(), 0));
  const { fps, width, height } = useVideoConfig();
  const t = frame / Math.max(1, fps);

  const props: QuranDataArtProps = {
    ...DEFAULT_QURAN_DATA_ART_PROPS,
    ...rawProps,
    timeline: {
      ...DEFAULT_QURAN_DATA_ART_PROPS.timeline,
      ...(rawProps?.timeline || {}),
    },
  };

  const totalVerses = clamp(finiteOr(props.totalVerses ?? 6236, 6236), 100, 7000);
  const cols = clamp(finiteOr(props.matrixCols ?? 79, 79), 10, 120);
  const direction: CompassDirection = props.compassDirection || 'rtl';
  const enableCalibrationZoom = props.enableCalibrationZoom !== false;
  const tl = props.timeline;
  const calBeats = useMemo(
    () => resolveCalibrationBeats(tl.calibrationStart, tl.calibrationEnd, tl.calibration),
    [tl.calibrationStart, tl.calibrationEnd, tl.calibration],
  );

  const dots = useMemo(
    () => buildVerseDots(totalVerses, cols, direction),
    [totalVerses, cols, direction],
  );
  const surahGeometries = useMemo(
    () => buildAllSurahGeometries(cols, direction),
    [cols, direction],
  );
  const ambientDust = useMemo(() => buildAmbientDust(), []);

  // Pre-normalize rich occurrences for every pair and orbital beat
  const pairNormalized = useMemo(() => {
    return (tl.pairs || []).map((pair) => {
      const leftOccs = ensureOccurrences(pair.left);
      const rightOccs = ensureOccurrences(pair.right);
      const windows = resolvePairScanWindows(pair);
      return { pair, leftOccs, rightOccs, windows };
    });
  }, [tl.pairs]);

  const orbitalOccs = useMemo(() => ensureOccurrences(tl.orbital), [tl.orbital]);

  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  // ==========================================================================
  // LIVE SEQUENTIAL TELEMETRY STATE (SYNCHRONIZED BETWEEN CANVAS & HUD)
  // ==========================================================================
  const activePairIndex = (tl.pairs || []).findIndex((p) => t >= p.startSec && t < p.endSec);
  const activePairPack = activePairIndex >= 0 ? pairNormalized[activePairIndex] : null;
  const activePair = activePairPack ? activePairPack.pair : null;

  const computeSequentialProgress = (
    occs: QuranWordOccurrence[],
    scanStart: number,
    scanEnd: number,
  ) => {
    const n = occs.length;
    if (n === 0 || t < scanStart) {
      return { ignitedCount: 0, activeIndex: -1, activeOcc: null as QuranWordOccurrence | null, activePulse: 0 };
    }
    const dur = Math.max(0.25, scanEnd - scanStart);
    const p = clamp((t - scanStart) / dur, 0, 1);
    const ignitedCount = t >= scanEnd ? n : Math.min(n, Math.floor(p * n) + 1);
    const activeIndex = Math.max(0, ignitedCount - 1);
    const stepDur = dur / Math.max(1, n);
    const lastHitTime = scanStart + (activeIndex / Math.max(1, n)) * dur;
    const activePulse =
      t <= scanEnd + 0.32 ? Math.exp(-Math.max(0, t - lastHitTime) / Math.max(0.06, stepDur * 1.4)) : 0;
    return {
      ignitedCount,
      activeIndex,
      activeOcc: occs[activeIndex] || null,
      activePulse,
    };
  };

  const leftProg = activePairPack
    ? computeSequentialProgress(
        activePairPack.leftOccs,
        activePairPack.windows.leftStart,
        activePairPack.windows.leftEnd,
      )
    : { ignitedCount: 0, activeIndex: -1, activeOcc: null, activePulse: 0 };

  const rightProg = activePairPack
    ? computeSequentialProgress(
        activePairPack.rightOccs,
        activePairPack.windows.rightStart,
        activePairPack.windows.rightEnd,
      )
    : { ignitedCount: 0, activeIndex: -1, activeOcc: null, activePulse: 0 };

  const isOrbitalActive = t >= tl.orbital.startSec && t < tl.orbital.endSec;
  const orbProg = isOrbitalActive
    ? computeSequentialProgress(orbitalOccs, tl.orbital.scanStartSec, tl.orbital.scanEndSec)
    : { ignitedCount: 0, activeIndex: -1, activeOcc: null, activePulse: 0 };

  // Determine which side currently owns the Live Mushaf Telemetry HUD
  type HudSnapshot = {
    tint: 'amber' | 'sapphire' | 'unified';
    mainLine: string;
    arabicWord?: string;
    subLine: string;
    badge?: string;
  };

  const liveHud: HudSnapshot | null = (() => {
    // 1. Calibration live proof HUD
    if (t >= tl.calibrationStart + 0.08 && t < tl.calibrationEnd - 0.08) {
      if (t < calBeats.bakaraDot8Sec) {
        const fDur = Math.max(0.3, calBeats.fatihaClickEndSec - calBeats.fatihaClickStartSec);
        const litFatiha =
          t < calBeats.fatihaClickStartSec
            ? 0
            : Math.min(7, Math.floor(((t - calBeats.fatihaClickStartSec) / fDur) * 7) + 1);
        const locked = t >= calBeats.fatihaBoxLockSec;
        return {
          tint: 'amber',
          mainLine: locked
            ? 'FÂTİHA SÛRESİ · 1–7. NOKTALAR (7 ÂYET)'
            : litFatiha > 0
              ? `FÂTİHA 1:${litFatiha} · ${litFatiha}. NOKTA`
              : 'MUSHAF YÖNÜ (← SAĞDAN SOLA) · 1. NOKTA',
          subLine: locked
            ? '1. Sûre Sınırı Kilitlendi · %20 Kehribar Alan'
            : 'Her nokta sırasıyla gerçek bir Kur’ân âyetidir',
        };
      }
      if (t < calBeats.allSurahsSweepStartSec) {
        return {
          tint: 'sapphire',
          mainLine: '8. NOKTA = BAKARA 2:1 · 286 ÂYET (8–293)',
          subLine: '2. Sûre Sınırı · 4 Satırlık Kesin Pusula Poligonu',
        };
      }
      const sweepP = clamp(
        (t - calBeats.allSurahsSweepStartSec) / Math.max(0.25, tl.calibrationEnd - calBeats.allSurahsSweepStartSec - 0.12),
        0,
        1,
      );
      const curSurahIdx = Math.min(113, Math.floor(sweepP * 114));
      const curSpan = SURAH_SPANS[curSurahIdx];
      return {
        tint: 'amber',
        mainLine: `${curSpan.surahId} / 114 · ${curSpan.surahName.toLocaleUpperCase('tr-TR')} (${curSpan.ayahCount} ÂYET)`,
        subLine: `Noktalar: ${(curSpan.startIndex + 1).toLocaleString('tr-TR')} – ${(curSpan.endIndex + 1).toLocaleString('tr-TR')} / 6.236`,
      };
    }

    // 2. Active Symmetry Pair Sequential Live HUD
    if (activePairPack && activePair) {
      const { windows, leftOccs, rightOccs } = activePairPack;
      const proofShowing =
        activePair.proofAyah?.revealSec !== undefined && t >= activePair.proofAyah.revealSec - 0.25;
      if (proofShowing) return null;

      if (t >= activePair.impactSec - 0.04) {
        const lSurahs =
          activePair.left.distinctSurahCount || new Set(leftOccs.map((o) => o.surahId)).size;
        const rSurahs =
          activePair.right.distinctSurahCount || new Set(rightOccs.map((o) => o.surahId)).size;
        return {
          tint: 'unified',
          mainLine: `${activePair.left.translit} (${leftOccs.length})  =  ${activePair.right.translit} (${rightOccs.length})`,
          subLine: `${lSurahs} Sûrede ${leftOccs.length} Geçiş  ·  ${rSurahs} Sûrede ${rightOccs.length} Geçiş`,
        };
      }

      if (t >= windows.rightStart && rightProg.activeOcc) {
        const occ = rightProg.activeOcc;
        const soFar = rightOccs.slice(0, rightProg.ignitedCount);
        const sCnt = new Set(soFar.map((o) => o.surahId)).size;
        const aCnt = new Set(soFar.map((o) => o.mushafIndex)).size;
        return {
          tint: 'sapphire',
          mainLine: `${String(rightProg.ignitedCount).padStart(String(rightOccs.length).length, '0')} / ${rightOccs.length} · ${occ.surahName.toLocaleUpperCase('tr-TR')} ${occ.surahId}:${occ.ayahId}`,
          arabicWord: occ.arabicWord,
          badge: (occ.sameAyahTotal || 1) > 1 ? `AYNI ÂYETTE ×${occ.sameAyahTotal}` : undefined,
          subLine: `${activePair.right.meaning.toLocaleUpperCase('tr-TR')} · ${sCnt} Sûre · ${aCnt} Âyet Vurgulandı`,
        };
      }

      if (t >= windows.leftStart && leftProg.activeOcc) {
        const occ = leftProg.activeOcc;
        const soFar = leftOccs.slice(0, leftProg.ignitedCount);
        const sCnt = new Set(soFar.map((o) => o.surahId)).size;
        const aCnt = new Set(soFar.map((o) => o.mushafIndex)).size;
        return {
          tint: 'amber',
          mainLine: `${String(leftProg.ignitedCount).padStart(String(leftOccs.length).length, '0')} / ${leftOccs.length} · ${occ.surahName.toLocaleUpperCase('tr-TR')} ${occ.surahId}:${occ.ayahId}`,
          arabicWord: occ.arabicWord,
          badge: (occ.sameAyahTotal || 1) > 1 ? `AYNI ÂYETTE ×${occ.sameAyahTotal}` : undefined,
          subLine: `${activePair.left.meaning.toLocaleUpperCase('tr-TR')} · ${sCnt} Sûre · ${aCnt} Âyet Vurgulandı`,
        };
      }
    }

    // 3. Beat 6 Orbital (`Şehr = 12`) Sequential Live HUD before orbit lift-off
    if (isOrbitalActive && t >= tl.orbital.scanStartSec && t < tl.orbital.orbitLockSec - 0.15 && orbProg.activeOcc) {
      const occ = orbProg.activeOcc;
      const soFar = orbitalOccs.slice(0, orbProg.ignitedCount);
      const sCnt = new Set(soFar.map((o) => o.surahId)).size;
      const aCnt = new Set(soFar.map((o) => o.mushafIndex)).size;
      return {
        tint: 'amber',
        mainLine: `${String(orbProg.ignitedCount).padStart(2, '0')} / 12 · ${occ.surahName.toLocaleUpperCase('tr-TR')} ${occ.surahId}:${occ.ayahId}`,
        arabicWord: occ.arabicWord,
        badge: (occ.sameAyahTotal || 1) > 1 ? `AYNI ÂYETTE ×${occ.sameAyahTotal}` : undefined,
        subLine: `TEKİL "ŞEHR / AY" · ${sCnt} Sûre · ${aCnt} Âyet Vurgulandı`,
      };
    }

    return null;
  })();

  // ==========================================================================
  // PROCEDURAL 2D CANVAS RENDERER (SAF YÖN C + KUR'ÂN NOKTA PUSULASI + SURAH POLYGONS)
  // ==========================================================================
  useLayoutEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const W = width;
    const H = height;
    const cx = W * 0.5;

    ctx.save();
    ctx.clearRect(0, 0, W, H);

    // 1. Saf Yön C: Rehberim Kur'an Canlı Marka Evreni (Dairesiz, Saf Kobalt Safir -> Kehribar)
    const activeTheme: RehberimThemeId = props.themeId || DEFAULT_REHBERIM_THEME;
    drawRehberimBackdrop(ctx, W, H, t, activeTheme, { geometryOpacityScale: 1.0 });

    // Subtle atmospheric dust motes drifting glacially
    for (let i = 0; i < ambientDust.length; i++) {
      const d = ambientDust[i];
      const dx = (d.x + Math.sin(t * 0.18 + i) * 10 + W) % W;
      const dy = (d.y - t * 3.2 + H * 10) % H;
      const flicker = 0.65 + 0.35 * Math.sin(t * 1.4 + i * 1.7);
      ctx.fillStyle = `rgba(195, 224, 255, ${(d.a * flicker).toFixed(3)})`;
      ctx.fillRect(dx, dy, d.r, d.r);
    }

    // Matrix geometry transitions smoothly during climax (slides slightly lower for Nisâ 4:82)
    const climaxShift = smoothstep(tl.climax.startSec - 0.15, tl.climax.startSec + 0.9, t);
    const matrixSize = 692 - climaxShift * 142; // 692px -> 550px
    const matrixLeft = cx - matrixSize * 0.5;
    const matrixTop = 668 + climaxShift * 320; // 668px -> 988px
    const rows = Math.ceil(totalVerses / cols);
    const stepX = matrixSize / Math.max(1, cols - 1);
    const stepY = matrixSize / Math.max(1, rows - 1);

    const getDotPos = (dot: VerseDotMeta): [number, number] => [
      matrixLeft + dot.col * stepX,
      matrixTop + dot.row * stepY,
    ];

    // Matrix global opacity envelope (dims gently behind monumental Ayah proofs, vanishes on outro)
    let matrixAlpha = 1.0;
    if (activePair?.proofAyah?.revealSec !== undefined) {
      const dimIn = smoothstep(activePair.proofAyah.revealSec - 0.5, activePair.proofAyah.revealSec + 0.55, t);
      const dimOut = smoothstep(activePair.endSec - 0.5, activePair.endSec, t);
      matrixAlpha *= 1 - dimIn * 0.80 * (1 - dimOut * 0.5);
    }
    if (t >= tl.orbital.startSec && t < tl.orbital.endSec) {
      const orbDim = smoothstep(tl.orbital.orbitLockSec - 0.3, tl.orbital.proofRevealSec + 0.45, t);
      const orbBack = smoothstep(tl.orbital.endSec - 0.45, tl.orbital.endSec, t);
      matrixAlpha *= 1 - orbDim * 0.82 * (1 - orbBack * 0.7);
    }
    const dissolveP = smoothstep(tl.climax.dissolveStartSec, tl.outro.lockSec - 0.2, t);
    const outroP = smoothstep(tl.outro.startSec, tl.outro.lockSec, t);

    // Frosted Sapphire Sanctuary behind the 6,236-dot compass
    const matAppear = smoothstep(tl.coalesceStart + 0.55, tl.coalesceEnd, t);
    const sanctuaryOpacity = matAppear * (1 - dissolveP) * matrixAlpha;
    if (activeTheme === 'safir_kehribar' && sanctuaryOpacity > 0.04) {
      drawFrostedMatrixSanctuary(ctx, matrixLeft, matrixTop, matrixSize, matrixSize, sanctuaryOpacity);
    }

    // Calibration Macro-Zoom Camera Envelope (zooms 2.55× onto top-right Mushaf start during Fâtiha 1-7 & Bakara 8!)
    const isCalibrating = t >= tl.calibrationStart && t < tl.calibrationEnd;
    let zoomFactor = 1.0;
    if (enableCalibrationZoom && t >= tl.calibrationStart - 0.1 && t <= tl.calibrationEnd + 0.1) {
      const zoomIn = easeInOutCubic(
        clamp((t - tl.calibrationStart) / Math.max(0.25, calBeats.fatihaClickStartSec - tl.calibrationStart + 0.18), 0, 1),
      );
      const zoomOut = easeInOutCubic(
        clamp(
          (t - (calBeats.bakaraPolygonSec + 0.35)) /
            Math.max(0.35, calBeats.allSurahsSweepStartSec - (calBeats.bakaraPolygonSec + 0.25)),
          0,
          1,
        ),
      );
      zoomFactor = 1.0 + 1.55 * zoomIn * (1 - zoomOut); // 1.0× -> 2.55× -> 1.0×
    }
    const zoomActive = zoomFactor > 1.005;

    // Camera coordinate transform (EXACT shared transform for canvas & callout arrows!)
    // RTL Mushaf start focus: upper-right corner (Fâtiha 1..7 + Bakara 8..293)
    const focusWorldX = direction === 'rtl' ? matrixLeft + matrixSize - 88 : matrixLeft + 88;
    const focusWorldY = matrixTop + 46;
    const targetScreenX = direction === 'rtl' ? cx + 92 : cx - 92;
    const targetScreenY = matrixTop + 188;
    const zoomBlend = (zoomFactor - 1.0) / 1.55;
    const effTx = zoomActive
      ? (targetScreenX - focusWorldX * zoomFactor) * zoomBlend +
        focusWorldX * (1 - zoomFactor) * (1 - zoomBlend)
      : 0;
    const effTy = zoomActive
      ? (targetScreenY - focusWorldY * zoomFactor) * zoomBlend +
        focusWorldY * (1 - zoomFactor) * (1 - zoomBlend)
      : 0;

    const worldToScreen = (wx: number, wy: number): [number, number] => {
      if (!zoomActive) return [wx, wy];
      return [effTx + wx * zoomFactor, effTy + wy * zoomFactor];
    };

    const coalesceGlobal = clamp(
      (t - tl.coalesceStart) / Math.max(0.5, tl.coalesceEnd - tl.coalesceStart),
      0,
      1,
    );
    const isCoalescing = t < tl.coalesceEnd + 0.2;
    const isClimaxSweep = t >= tl.climax.startSec && t < tl.climax.dissolveStartSec + 1.6;
    const climaxScanNorm = clamp(
      (t - tl.climax.sweepStartSec) / Math.max(0.2, tl.climax.sweepEndSec - tl.climax.sweepStartSec),
      0,
      1,
    );

    // ========================================================================
    // 2. COMPASS WORLD LAYER (CLIPPED CLEANLY INSIDE FROSTED SANCTUARY WHEN ZOOMED!)
    // ========================================================================
    ctx.save();
    if (zoomActive) {
      clipRoundedRect(ctx, matrixLeft - 24, matrixTop - 24, matrixSize + 48, matrixSize + 48, 26);
      ctx.translate(effTx, effTy);
      ctx.scale(zoomFactor, zoomFactor);
    }

    // 2A. SURAH POLYGON HIGHLIGHTS (20% TRANSLUCENT AMBER / SAPPHIRE REAL BOUNDARIES!)
    if (t < tl.outro.startSec && matrixAlpha > 0.08) {
      // (i) Calibration Proofs: Fâtiha (1..7) Amber 20% + Bakara (8..293) Sapphire 20% + 114-Surah Wave
      if (isCalibrating) {
        const fatihaBoxA =
          smoothstep(calBeats.fatihaBoxLockSec - 0.06, calBeats.fatihaBoxLockSec + 0.22, t) *
          (1 - smoothstep(tl.calibrationEnd - 0.35, tl.calibrationEnd, t));
        if (fatihaBoxA > 0.01 && surahGeometries[0]) {
          drawSurahPolygonRegion(ctx, surahGeometries[0], matrixLeft, matrixTop, stepX, {
            fillStyle: `rgba(233, 185, 92, ${(0.22 * fatihaBoxA).toFixed(3)})`, // %20 şeffaf kehribar!
            strokeStyle: `rgba(255, 224, 138, ${(0.96 * fatihaBoxA).toFixed(3)})`,
            lineWidth: zoomActive ? 1.35 : 2.1,
            glowColor: 'rgba(242, 202, 114, 0.72)',
            glowBlur: 10,
            cornerRadius: 2.8,
          });
        }

        const bakaraPolyA =
          smoothstep(calBeats.bakaraPolygonSec - 0.08, calBeats.bakaraPolygonSec + 0.32, t) *
          (1 - smoothstep(tl.calibrationEnd - 0.35, tl.calibrationEnd, t));
        if (bakaraPolyA > 0.01 && surahGeometries[1]) {
          drawSurahPolygonRegion(ctx, surahGeometries[1], matrixLeft, matrixTop, stepX, {
            fillStyle: `rgba(122, 194, 255, ${(0.20 * bakaraPolyA).toFixed(3)})`, // %20 şeffaf safir!
            strokeStyle: `rgba(176, 222, 255, ${(0.90 * bakaraPolyA).toFixed(3)})`,
            lineWidth: zoomActive ? 1.15 : 1.9,
            glowColor: 'rgba(130, 198, 255, 0.58)',
            glowBlur: 8,
            cornerRadius: 3.0,
          });
        }

        // 114-Surah Domino Wave sweeping Fâtiha -> Nâs (proving all 114 surah zones!)
        if (t >= calBeats.allSurahsSweepStartSec) {
          const waveP = clamp(
            (t - calBeats.allSurahsSweepStartSec) / Math.max(0.25, tl.calibrationEnd - calBeats.allSurahsSweepStartSec - 0.08),
            0,
            1,
          );
          const headSurah = waveP * 114;
          for (let s = 2; s < surahGeometries.length; s++) {
            const dist = headSurah - s;
            if (dist < -0.5 || dist > 18) continue;
            const env = Math.exp(-Math.pow(dist * 0.22, 2)) * (1 - smoothstep(tl.calibrationEnd - 0.28, tl.calibrationEnd, t));
            if (env <= 0.03) continue;
            const isGoldBand = s % 2 === 0;
            drawSurahPolygonRegion(ctx, surahGeometries[s], matrixLeft, matrixTop, stepX, {
              fillStyle: isGoldBand
                ? `rgba(233, 185, 92, ${(0.20 * env).toFixed(3)})`
                : `rgba(138, 198, 255, ${(0.18 * env).toFixed(3)})`,
              strokeStyle: isGoldBand
                ? `rgba(255, 226, 154, ${(0.68 * env).toFixed(3)})`
                : `rgba(182, 224, 255, ${(0.62 * env).toFixed(3)})`,
              lineWidth: 1.2,
              cornerRadius: 2.2,
            });
          }
        }
      }

      // (ii) Active Symmetry Pair: Sequential Surah Polygon Illumination!
      if (activePairPack && activePair) {
        const { windows, leftOccs, rightOccs } = activePairPack;
        const inLeftScan = t >= windows.leftStart && t < windows.rightStart;
        const inRightScan = t >= windows.rightStart && t < activePair.impactSec;
        const afterImpact = t >= activePair.impactSec;

        // Left side visited Surahs (subtle amber memory) + active Surah (22% bright amber!)
        if (leftProg.ignitedCount > 0) {
          const visitedLeft = new Set<number>();
          for (let k = 0; k < leftProg.ignitedCount; k++) {
            visitedLeft.add(leftOccs[k].surahId);
          }
          const activeLeftSurah = inLeftScan && leftProg.activeOcc ? leftProg.activeOcc.surahId : -1;
          const memAlpha = (inLeftScan ? 1.0 : inRightScan ? 0.26 : afterImpact ? 0.48 : 0) * matrixAlpha;

          if (memAlpha > 0.02) {
            visitedLeft.forEach((sId) => {
              const geom = surahGeometries[sId - 1];
              if (!geom) return;
              const isCurr = sId === activeLeftSurah;
              drawSurahPolygonRegion(ctx, geom, matrixLeft, matrixTop, stepX, {
                fillStyle: isCurr
                  ? `rgba(233, 185, 92, ${(0.24 * matrixAlpha).toFixed(3)})`
                  : `rgba(233, 185, 92, ${(0.085 * memAlpha).toFixed(3)})`,
                strokeStyle: isCurr
                  ? `rgba(255, 228, 146, ${(0.95 * matrixAlpha).toFixed(3)})`
                  : `rgba(242, 202, 114, ${(0.34 * memAlpha).toFixed(3)})`,
                lineWidth: isCurr ? 2.1 : 1.0,
                glowColor: isCurr ? 'rgba(242, 202, 114, 0.72)' : undefined,
                glowBlur: isCurr ? 10 : 0,
                cornerRadius: 2.6,
              });
            });
          }
        }

        // Right side visited Surahs (subtle sapphire memory) + active Surah (22% bright sapphire!)
        if (rightProg.ignitedCount > 0) {
          const visitedRight = new Set<number>();
          for (let k = 0; k < rightProg.ignitedCount; k++) {
            visitedRight.add(rightOccs[k].surahId);
          }
          const activeRightSurah = inRightScan && rightProg.activeOcc ? rightProg.activeOcc.surahId : -1;
          const memAlpha = (inRightScan ? 1.0 : afterImpact ? 0.52 : 0) * matrixAlpha;

          if (memAlpha > 0.02) {
            visitedRight.forEach((sId) => {
              const geom = surahGeometries[sId - 1];
              if (!geom) return;
              const isCurr = sId === activeRightSurah;
              drawSurahPolygonRegion(ctx, geom, matrixLeft, matrixTop, stepX, {
                fillStyle: isCurr
                  ? `rgba(128, 198, 255, ${(0.24 * matrixAlpha).toFixed(3)})`
                  : `rgba(128, 198, 255, ${(0.085 * memAlpha).toFixed(3)})`,
                strokeStyle: isCurr
                  ? `rgba(196, 232, 255, ${(0.95 * matrixAlpha).toFixed(3)})`
                  : `rgba(149, 204, 255, ${(0.36 * memAlpha).toFixed(3)})`,
                lineWidth: isCurr ? 2.1 : 1.0,
                glowColor: isCurr ? 'rgba(149, 204, 255, 0.72)' : undefined,
                glowBlur: isCurr ? 10 : 0,
                cornerRadius: 2.6,
              });
            });
          }
        }
      }

      // (iii) Beat 6 Orbital (`Şehr = 12`): Highlight each of the 6 exact Surahs as each of the 12 dots ignites!
      if (isOrbitalActive && orbProg.ignitedCount > 0 && t < tl.orbital.orbitLockSec + 0.3) {
        const orbPolyFade = 1 - smoothstep(tl.orbital.scanEndSec + 0.15, tl.orbital.orbitLockSec + 0.1, t);
        if (orbPolyFade > 0.02) {
          const visitedOrb = new Set<number>();
          for (let k = 0; k < orbProg.ignitedCount; k++) visitedOrb.add(orbitalOccs[k].surahId);
          const activeOrbSurah = orbProg.activeOcc ? orbProg.activeOcc.surahId : -1;
          visitedOrb.forEach((sId) => {
            const geom = surahGeometries[sId - 1];
            if (!geom) return;
            const isCurr = sId === activeOrbSurah && t <= tl.orbital.scanEndSec + 0.12;
            drawSurahPolygonRegion(ctx, geom, matrixLeft, matrixTop, stepX, {
              fillStyle: isCurr
                ? `rgba(233, 185, 92, ${(0.25 * orbPolyFade).toFixed(3)})`
                : `rgba(233, 185, 92, ${(0.12 * orbPolyFade).toFixed(3)})`,
              strokeStyle: isCurr
                ? `rgba(255, 230, 150, ${(0.96 * orbPolyFade).toFixed(3)})`
                : `rgba(242, 202, 114, ${(0.52 * orbPolyFade).toFixed(3)})`,
              lineWidth: isCurr ? 2.2 : 1.3,
              glowColor: isCurr ? 'rgba(242, 202, 114, 0.75)' : undefined,
              glowBlur: isCurr ? 10 : 0,
              cornerRadius: 2.8,
            });
          });
        }
      }
    }

    // 2B. ALL 6,236 VERSE DOTS (Coalesce -> Calibrated Mushaf -> Sequential Illuminated Constellations -> Dissolve)
    const outroCx = cx;
    const outroCy = 800;

    // Pre-build O(1) active sets for current frame
    const litLeftSet = new Set<number>();
    const litRightSet = new Set<number>();
    if (activePairPack) {
      for (let k = 0; k < leftProg.ignitedCount; k++) {
        litLeftSet.add(activePairPack.leftOccs[k].mushafIndex);
      }
      for (let k = 0; k < rightProg.ignitedCount; k++) {
        litRightSet.add(activePairPack.rightOccs[k].mushafIndex);
      }
    }
    const pairImpactFlash = activePair
      ? Math.exp(-Math.max(0, t - activePair.impactSec) * 3.4) * (t >= activePair.impactSec ? 1 : 0)
      : 0;

    if (t < tl.outro.lockSec + 0.35) {
      const litGoldDots: Array<[number, number, number]> = [];
      const litBlueDots: Array<[number, number, number]> = [];

      // Fâtiha sequential click progress (dots 0..6 = verses 1..7)
      const fatihaDur = Math.max(0.28, calBeats.fatihaClickEndSec - calBeats.fatihaClickStartSec);
      const fatihaLitCount = isCalibrating
        ? t < calBeats.fatihaClickStartSec
          ? 0
          : Math.min(7, Math.floor(((t - calBeats.fatihaClickStartSec) / fatihaDur) * 7) + 1)
        : 0;
      const bakaraDot8Lit = isCalibrating && t >= calBeats.bakaraDot8Sec;
      const bakaraAllLit = isCalibrating && t >= calBeats.bakaraPolygonSec;

      for (let i = 0; i < dots.length; i++) {
        const dot = dots[i];
        const [gx, gy] = getDotPos(dot);
        let x = gx;
        let y = gy;
        let dotSize = zoomActive ? 2.65 : 2.4;
        let alpha = 0.28 * matrixAlpha;

        // Beat 1: Particle Coalescence
        if (isCoalescing) {
          const localP = easeOutCubic(clamp((coalesceGlobal - dot.scatterDelay * 0.55) / 0.55, 0, 1));
          const swirlAngle = (1 - localP) * 1.45;
          const ox = dot.scatterX - gx;
          const oy = dot.scatterY - gy;
          const rx = ox * Math.cos(swirlAngle) - oy * Math.sin(swirlAngle);
          const ry = ox * Math.sin(swirlAngle) + oy * Math.cos(swirlAngle);
          x = gx + rx * (1 - localP);
          y = gy + ry * (1 - localP);
          dotSize = 2.4 + (1 - localP) * 2.1;
          alpha = (0.16 + localP * 0.28) * clamp(t * 2.0, 0, 1);

          if (localP > 0.04 && localP < 0.94 && i % 4 === 0) {
            ctx.strokeStyle = `rgba(185, 220, 255, ${(0.22 * (1 - localP)).toFixed(3)})`;
            ctx.lineWidth = 1.25;
            ctx.beginPath();
            ctx.moveTo(x, y);
            ctx.lineTo(x + rx * 0.06, y + ry * 0.06);
            ctx.stroke();
          }
        }

        // Beat 7 Finale: Stardust dissolve into brand emblem
        if (dissolveP > 0.001) {
          const dp = easeInOutCubic(dissolveP);
          const spiral = dp * dot.dissolveSpin * 2.6;
          const midX = gx + Math.cos(dot.dissolveAngle + spiral) * dot.dissolveRadius * Math.sin(dp * Math.PI);
          const midY = gy + Math.sin(dot.dissolveAngle + spiral) * dot.dissolveRadius * Math.sin(dp * Math.PI);
          const pull = smoothstep(0.28, 1.0, dp);
          x = midX * (1 - pull) + outroCx * pull;
          y = midY * (1 - pull) + outroCy * pull;
          alpha = (1 - smoothstep(0.75, 1.0, dp)) * (0.45 + 0.35 * Math.sin(dp * Math.PI));
          dotSize = 2.6 + Math.sin(dp * Math.PI) * 1.6;
        }

        // Climax Full Illumination Wave (Nisâ 4:82)
        if (isClimaxSweep && dissolveP < 0.5) {
          const illuminated = smoothstep(dot.rowNorm - 0.06, dot.rowNorm + 0.02, climaxScanNorm);
          const waveBand = Math.exp(-Math.pow((dot.rowNorm - climaxScanNorm) * 14, 2));
          alpha = (0.22 + illuminated * 0.60 + waveBand * 0.45) * (1 - dissolveP);
          dotSize = 2.35 + illuminated * 0.95 + waveBand * 1.4;
          const rCol = Math.round(145 + illuminated * 95);
          const gCol = Math.round(182 + illuminated * 56);
          const bCol = Math.round(234 + illuminated * 16);
          ctx.fillStyle = `rgba(${rCol}, ${gCol}, ${bCol}, ${clamp(alpha, 0, 1).toFixed(3)})`;
          ctx.fillRect(x - dotSize * 0.5, y - dotSize * 0.5, dotSize, dotSize);
          continue;
        }

        // Beat 2: True Calibration Dots (Fâtiha 1..7 & Bakara dot 8..293!)
        if (isCalibrating) {
          if (i < 7 && i < fatihaLitCount) {
            litGoldDots.push([x, y, zoomActive ? 1.1 : 1.0]);
          } else if (i === 7 && bakaraDot8Lit) {
            litBlueDots.push([x, y, zoomActive ? 1.25 : 1.1]);
          } else if (i >= 8 && i <= 292 && bakaraAllLit) {
            const bakP = clamp((t - calBeats.bakaraPolygonSec) / 0.45, 0, 1);
            if ((i - 8) / 285 <= bakP) {
              ctx.fillStyle = `rgba(176, 224, 255, ${(0.88 * matrixAlpha).toFixed(3)})`;
              ctx.beginPath();
              ctx.arc(x, y, zoomActive ? 2.1 : 1.75, 0, Math.PI * 2);
              ctx.fill();
              continue;
            }
          }
        }

        // Beats 3–5: Sequential Pair Constellations
        if (activePair && t >= activePair.startSec) {
          const inLeft = litLeftSet.has(i);
          const inRight = litRightSet.has(i);
          if (inLeft) {
            const dimOther =
              activePairPack &&
              t >= activePairPack.windows.rightStart &&
              t < activePair.impactSec
                ? 0.58
                : 1.0;
            litGoldDots.push([x, y, (0.90 + pairImpactFlash * 0.45) * dimOther * matrixAlpha]);
          }
          if (inRight) {
            litBlueDots.push([x, y, (0.90 + pairImpactFlash * 0.45) * matrixAlpha]);
          }
        }

        // Base subtle sapphire-silver matrix dot
        if (alpha > 0.008) {
          ctx.fillStyle = `rgba(148, 192, 245, ${clamp(alpha, 0, 1).toFixed(3)})`;
          ctx.fillRect(x - dotSize * 0.5, y - dotSize * 0.5, dotSize, dotSize);
        }
      }

      // Draw luminous constellation stars in additive pass
      if (litGoldDots.length > 0 || litBlueDots.length > 0) {
        ctx.save();
        ctx.globalCompositeOperation = 'lighter';
        // Makro zoomda her nokta tek tek sayılabilir ayrı inci olarak parlasın (3.3 world px)
        const baseGlowR = zoomActive ? 3.3 : 8.8;
        for (let k = 0; k < litGoldDots.length; k++) {
          const [sx, sy, sAmp] = litGoldDots[k];
          const rGlow = baseGlowR * clamp(sAmp, 0.35, 1.25);
          const g = ctx.createRadialGradient(sx, sy, 0.3, sx, sy, rGlow);
          g.addColorStop(0, `rgba(255, 240, 178, ${clamp(sAmp, 0, 1).toFixed(3)})`);
          g.addColorStop(0.42, `rgba(255, 184, 48, ${(clamp(sAmp, 0, 1) * 0.78).toFixed(3)})`);
          g.addColorStop(1, 'rgba(255, 168, 32, 0)');
          ctx.fillStyle = g;
          ctx.beginPath();
          ctx.arc(sx, sy, rGlow, 0, Math.PI * 2);
          ctx.fill();

          // Crisp bright pearl core
          ctx.fillStyle = `rgba(255, 248, 214, ${clamp(sAmp, 0, 1).toFixed(3)})`;
          ctx.beginPath();
          ctx.arc(sx, sy, zoomActive ? 1.85 : 2.15, 0, Math.PI * 2);
          ctx.fill();
        }
        for (let k = 0; k < litBlueDots.length; k++) {
          const [sx, sy, sAmp] = litBlueDots[k];
          const rGlow = baseGlowR * clamp(sAmp, 0.35, 1.25);
          const g = ctx.createRadialGradient(sx, sy, 0.3, sx, sy, rGlow);
          g.addColorStop(0, `rgba(232, 248, 255, ${clamp(sAmp, 0, 1).toFixed(3)})`);
          g.addColorStop(0.42, `rgba(77, 184, 255, ${(clamp(sAmp, 0, 1) * 0.78).toFixed(3)})`);
          g.addColorStop(1, 'rgba(64, 168, 255, 0)');
          ctx.fillStyle = g;
          ctx.beginPath();
          ctx.arc(sx, sy, rGlow, 0, Math.PI * 2);
          ctx.fill();

          ctx.fillStyle = `rgba(236, 250, 255, ${clamp(sAmp, 0, 1).toFixed(3)})`;
          ctx.beginPath();
          ctx.arc(sx, sy, zoomActive ? 1.85 : 2.15, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
      }

      // 2C. CALIBRATION INDIVIDUAL CLICK RIPPLES ON DOTS 1..7 (FÂTİHA) AND DOT #8 (BAKARA 2:1)
      if (isCalibrating) {
        const fDur = Math.max(0.28, calBeats.fatihaClickEndSec - calBeats.fatihaClickStartSec);
        ctx.save();
        ctx.globalCompositeOperation = 'lighter';
        for (let idx = 0; idx < 7; idx++) {
          const clickT = calBeats.fatihaClickStartSec + (idx / 7) * fDur;
          const dt = t - clickT;
          if (dt < 0 || dt > 0.65) continue;
          const p = easeOutCubic(dt / 0.65);
          const [fx, fy] = getDotPos(dots[idx]);
          ctx.strokeStyle = `rgba(255, 232, 152, ${((1 - p) * 0.92).toFixed(3)})`;
          ctx.lineWidth = zoomActive ? 1.1 : 1.8;
          ctx.beginPath();
          ctx.arc(fx, fy, 2.5 + p * (zoomActive ? 11 : 18), 0, Math.PI * 2);
          ctx.stroke();
        }
        // Dot #8 (Bakara 2:1) crisp sapphire click ripple + pulsing ring!
        if (t >= calBeats.bakaraDot8Sec && dots[7]) {
          const dt8 = t - calBeats.bakaraDot8Sec;
          const [bx, by] = getDotPos(dots[7]);
          const p8 = easeOutCubic(clamp(dt8 / 0.85, 0, 1));
          if (p8 < 1) {
            ctx.strokeStyle = `rgba(176, 228, 255, ${((1 - p8) * 0.96).toFixed(3)})`;
            ctx.lineWidth = zoomActive ? 1.3 : 2.0;
            ctx.beginPath();
            ctx.arc(bx, by, 3 + p8 * (zoomActive ? 15 : 24), 0, Math.PI * 2);
            ctx.stroke();
          }
          const ringFade = 1 - smoothstep(calBeats.allSurahsSweepStartSec, calBeats.allSurahsSweepStartSec + 0.3, t);
          if (ringFade > 0.02) {
            ctx.strokeStyle = `rgba(168, 224, 255, ${(0.88 * ringFade).toFixed(3)})`;
            ctx.lineWidth = zoomActive ? 1.0 : 1.6;
            ctx.beginPath();
            ctx.arc(bx, by, (zoomActive ? 5.2 : 8.5) * (1 + 0.08 * Math.sin(t * 7)), 0, Math.PI * 2);
            ctx.stroke();
          }
        }
        ctx.restore();
      }

      // 2D. ACTIVE VERSE SPOTLIGHT RING (AND DOUBLE RING `×2` WHEN SAME VERSE REPEATS!)
      const drawActiveVerseSpotlight = (
        occ: QuranWordOccurrence | null,
        pulse: number,
        isGold: boolean,
      ) => {
        if (!occ || pulse <= 0.02 || matrixAlpha <= 0.1) return;
        const dot = dots[clamp(occ.mushafIndex, 0, totalVerses - 1)];
        if (!dot) return;
        const [vx, vy] = getDotPos(dot);
        const rgb = isGold ? '255, 228, 138' : '168, 222, 255';
        const isMulti = (occ.sameAyahTotal || 1) > 1;
        ctx.save();
        ctx.globalCompositeOperation = 'lighter';

        // Primary spotlight ring
        const r1 = 11 + (1 - pulse) * 18;
        ctx.strokeStyle = `rgba(${rgb}, ${(0.95 * pulse * matrixAlpha).toFixed(3)})`;
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.arc(vx, vy, r1, 0, Math.PI * 2);
        ctx.stroke();

        // Concentric secondary ring when same Ayah has 2+ occurrences!
        if (isMulti) {
          const r2 = r1 + 9;
          ctx.strokeStyle = `rgba(${rgb}, ${(0.68 * pulse * matrixAlpha).toFixed(3)})`;
          ctx.lineWidth = 1.6;
          ctx.beginPath();
          ctx.arc(vx, vy, r2, 0, Math.PI * 2);
          ctx.stroke();
        }

        // Crisp star cross-hair flash
        const arm = 10 * pulse;
        ctx.strokeStyle = `rgba(255, 255, 255, ${(0.85 * pulse * matrixAlpha).toFixed(3)})`;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(vx - arm, vy);
        ctx.lineTo(vx + arm, vy);
        ctx.moveTo(vx, vy - arm);
        ctx.lineTo(vx, vy + arm);
        ctx.stroke();
        ctx.restore();
      };

      if (activePairPack && activePair) {
        const { windows } = activePairPack;
        if (t >= windows.leftStart && t < windows.rightStart) {
          drawActiveVerseSpotlight(leftProg.activeOcc, Math.max(0.55, leftProg.activePulse), true);
        } else if (t >= windows.rightStart && t < activePair.impactSec) {
          drawActiveVerseSpotlight(rightProg.activeOcc, Math.max(0.55, rightProg.activePulse), false);
        }
      }
      if (isOrbitalActive && t >= tl.orbital.scanStartSec && t <= tl.orbital.scanEndSec + 0.25) {
        drawActiveVerseSpotlight(orbProg.activeOcc, Math.max(0.6, orbProg.activePulse), true);
      }
    }

    ctx.restore(); // End clipped / zoomed compass world layer!

    // ========================================================================
    // 3. CALIBRATION SCREEN-SPACE CALLOUT PILLS (PIXEL-LOCKED TO FÂTİHA 1-7 & DOT #8!)
    // ========================================================================
    if (isCalibrating && dots.length > 7) {
      // Fâtiha 1..7 center in world space -> mapped cleanly to screen space
      const [fStartX, fStartY] = getDotPos(dots[0]);
      const [fEndX] = getDotPos(dots[6]);
      const [fScreenMidX, fScreenMidY] = worldToScreen((fStartX + fEndX) * 0.5, fStartY);
      const fatihaPillA =
        smoothstep(calBeats.fatihaBoxLockSec - 0.05, calBeats.fatihaBoxLockSec + 0.25, t) *
        (1 - smoothstep(calBeats.allSurahsSweepStartSec - 0.1, calBeats.allSurahsSweepStartSec + 0.2, t));
      drawCanvasCalloutPill(
        ctx,
        'FÂTİHA · 1–7 (7 ÂYET)',
        fScreenMidX - 18,
        Math.max(matrixTop + 14, fScreenMidY - 58),
        fScreenMidX,
        fScreenMidY - (zoomActive ? 14 : 9),
        'amber',
        fatihaPillA,
      );

      // Bakara 8th dot pointer pill
      const [b8X, b8Y] = getDotPos(dots[7]);
      const [b8ScreenX, b8ScreenY] = worldToScreen(b8X, b8Y);
      const bakaraPillA =
        smoothstep(calBeats.bakaraDot8Sec - 0.05, calBeats.bakaraDot8Sec + 0.25, t) *
        (1 - smoothstep(calBeats.allSurahsSweepStartSec - 0.08, calBeats.allSurahsSweepStartSec + 0.22, t));
      drawCanvasCalloutPill(
        ctx,
        '8. NOKTA · BAKARA 2:1 (286 ÂYET)',
        Math.min(cx + 80, b8ScreenX - 65),
        b8ScreenY + (zoomActive ? 132 : 76),
        b8ScreenX,
        b8ScreenY + (zoomActive ? 15 : 10),
        'sapphire',
        bakaraPillA,
      );
    }

    // Helper: Draw Luminous Horizontal Laser Scanner Beam (Soft Elliptical Feather — Zero Side Corners)
    const drawLaserBeam = (scanNorm: number, beamAlpha: number, warmTint = false) => {
      if (beamAlpha <= 0.01 || scanNorm < -0.02 || scanNorm > 1.03) return;
      const beamY = matrixTop + clamp(scanNorm, 0, 1) * matrixSize;
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';

      const rgb = warmTint ? '242, 206, 132' : '156, 208, 255';
      ctx.save();
      ctx.translate(cx, beamY);
      ctx.scale(1, 0.14);
      const rad = matrixSize * 0.54;
      const ellGrad = ctx.createRadialGradient(0, 0, 10, 0, 0, rad);
      ellGrad.addColorStop(0, `rgba(${rgb}, ${(0.48 * beamAlpha).toFixed(3)})`);
      ellGrad.addColorStop(0.58, `rgba(${rgb}, ${(0.20 * beamAlpha).toFixed(3)})`);
      ellGrad.addColorStop(1, `rgba(${rgb}, 0)`);
      ctx.fillStyle = ellGrad;
      ctx.beginPath();
      ctx.arc(0, 0, rad, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      const lineGrad = ctx.createLinearGradient(matrixLeft - 24, 0, matrixLeft + matrixSize + 24, 0);
      lineGrad.addColorStop(0, 'rgba(255,255,255,0)');
      lineGrad.addColorStop(0.14, `rgba(255,255,255,${(0.84 * beamAlpha).toFixed(3)})`);
      lineGrad.addColorStop(0.5, `rgba(255,255,255,${(0.96 * beamAlpha).toFixed(3)})`);
      lineGrad.addColorStop(0.86, `rgba(255,255,255,${(0.84 * beamAlpha).toFixed(3)})`);
      lineGrad.addColorStop(1, 'rgba(255,255,255,0)');
      ctx.fillStyle = lineGrad;
      ctx.fillRect(matrixLeft - 24, beamY - 1.5, matrixSize + 48, 3.0);
      ctx.restore();
    };

    // Helper: Draw Expanding Concentric Shockwave Rings
    const drawShockwaveRings = (rx: number, ry: number, impactTime: number, tintGold = true) => {
      if (t < impactTime || t > impactTime + 2.4) return;
      const dt = t - impactTime;
      const p1 = easeOutExpo(dt / 1.9);
      const p2 = easeOutExpo(Math.max(0, dt - 0.14) / 2.1);
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';

      const rgb = tintGold ? '242, 208, 132' : '165, 206, 255';
      for (const [p, maxR, lw, baseA] of [
        [p1, 560, 2.2, 0.78],
        [p2, 430, 1.4, 0.55],
      ] as const) {
        if (p <= 0 || p >= 1) continue;
        const rad = 52 + p * maxR;
        const alpha = (1 - p) * (1 - p) * baseA;
        ctx.strokeStyle = `rgba(${rgb}, ${alpha.toFixed(3)})`;
        ctx.lineWidth = lw;
        ctx.beginPath();
        ctx.arc(rx, ry, rad, 0, Math.PI * 2);
        ctx.stroke();
      }

      const flashA = Math.exp(-dt * 4.2) * 0.72;
      if (flashA > 0.01) {
        const fg = ctx.createRadialGradient(rx, ry, 2, rx, ry, 165);
        fg.addColorStop(0, `rgba(255, 246, 215, ${flashA.toFixed(3)})`);
        fg.addColorStop(0.4, `rgba(${rgb}, ${(flashA * 0.45).toFixed(3)})`);
        fg.addColorStop(1, `rgba(${rgb}, 0)`);
        ctx.fillStyle = fg;
        ctx.beginPath();
        ctx.arc(rx, ry, 165, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    };

    // ========================================================================
    // 4. SEQUENTIAL PAIR COMET ARCS (LEFT FIRST -> RIGHT SECOND -> SHOCKWAVE!)
    // ========================================================================
    if (activePairPack && activePair) {
      const { windows, leftOccs, rightOccs } = activePairPack;
      const targetLeft: [number, number] = [300, 488];
      const targetRight: [number, number] = [780, 488];
      const flightDur = 0.36;

      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      const drawSequentialComets = (
        occs: QuranWordOccurrence[],
        scanStart: number,
        scanEnd: number,
        target: [number, number],
        isGold: boolean,
      ) => {
        const n = occs.length;
        if (n === 0 || t < scanStart || t > scanEnd + flightDur + 0.1) return;
        const dur = Math.max(0.25, scanEnd - scanStart);
        const stride = n > 160 ? 2 : 1;
        for (let k = 0; k < n; k += stride) {
          const hitSec = scanStart + (k / Math.max(1, n - 1)) * dur;
          const u = (t - hitSec) / flightDur;
          if (u <= 0 || u >= 1.05) continue;
          const dot = dots[clamp(occs[k].mushafIndex, 0, totalVerses - 1)];
          if (!dot) continue;
          const [sx, sy] = getDotPos(dot);
          const [tx, ty] = target;
          const bend = (isGold ? -1 : 1) * (105 + ((k * 37) % 115));
          const cpx = sx * 0.44 + tx * 0.56 + bend;
          const cpy = Math.min(sy, ty) - 85 + (sy - ty) * 0.14;

          const evalBez = (p: number): [number, number] => {
            const inv = 1 - p;
            return [
              inv * inv * sx + 2 * inv * p * cpx + p * p * tx,
              inv * inv * sy + 2 * inv * p * cpy + p * p * ty,
            ];
          };

          const headP = easeOutCubic(clamp(u, 0, 1));
          const tailP = Math.max(0, headP - 0.30);
          const [hx, hy] = evalBez(headP);
          const [lx, ly] = evalBez(tailP);

          const fadeEnd = 1 - smoothstep(0.84, 1.04, u);
          const grad = ctx.createLinearGradient(lx, ly, hx, hy);
          if (isGold) {
            grad.addColorStop(0, 'rgba(242, 202, 114, 0)');
            grad.addColorStop(0.65, `rgba(242, 202, 114, ${(0.62 * fadeEnd).toFixed(3)})`);
            grad.addColorStop(1, `rgba(255, 248, 224, ${(0.96 * fadeEnd).toFixed(3)})`);
          } else {
            grad.addColorStop(0, 'rgba(149, 204, 255, 0)');
            grad.addColorStop(0.65, `rgba(149, 204, 255, ${(0.62 * fadeEnd).toFixed(3)})`);
            grad.addColorStop(1, `rgba(238, 248, 255, ${(0.96 * fadeEnd).toFixed(3)})`);
          }

          ctx.strokeStyle = grad;
          ctx.lineWidth = 2.4;
          ctx.beginPath();
          for (let s = 0; s <= 8; s++) {
            const sp = tailP + ((headP - tailP) * s) / 8;
            const [px, py] = evalBez(sp);
            if (s === 0) ctx.moveTo(px, py);
            else ctx.lineTo(px, py);
          }
          ctx.stroke();

          ctx.fillStyle = isGold
            ? `rgba(255, 248, 220, ${(0.94 * fadeEnd).toFixed(3)})`
            : `rgba(236, 248, 255, ${(0.94 * fadeEnd).toFixed(3)})`;
          ctx.beginPath();
          ctx.arc(hx, hy, 3.1, 0, Math.PI * 2);
          ctx.fill();
        }
      };

      drawSequentialComets(leftOccs, windows.leftStart, windows.leftEnd, targetLeft, true);
      drawSequentialComets(rightOccs, windows.rightStart, windows.rightEnd, targetRight, false);
      ctx.restore();

      // Gentle tracking laser line following the active occurrence's exact row!
      if (t >= windows.leftStart && t <= windows.leftEnd + 0.12 && leftProg.activeOcc) {
        const dot = dots[clamp(leftProg.activeOcc.mushafIndex, 0, totalVerses - 1)];
        const bA =
          smoothstep(windows.leftStart, windows.leftStart + 0.14, t) *
          (1 - smoothstep(windows.leftEnd - 0.08, windows.leftEnd + 0.12, t));
        if (dot) drawLaserBeam(dot.rowNorm, bA * 0.72, true);
      } else if (t >= windows.rightStart && t <= windows.rightEnd + 0.12 && rightProg.activeOcc) {
        const dot = dots[clamp(rightProg.activeOcc.mushafIndex, 0, totalVerses - 1)];
        const bA =
          smoothstep(windows.rightStart, windows.rightStart + 0.14, t) *
          (1 - smoothstep(windows.rightEnd - 0.08, windows.rightEnd + 0.12, t));
        if (dot) drawLaserBeam(dot.rowNorm, bA * 0.72, false);
      }

      // Impact shockwave on central `=`
      drawShockwaveRings(cx, 488, activePair.impactSec, true);
    }

    // ========================================================================
    // 5. BEAT 6: 12-STAR ORBITAL CLOCK (`شَهْرٌ` = 12 SEQUENTIAL -> CLOCK -> TEVBE 9:36)
    // ========================================================================
    if (t >= tl.orbital.startSec && t < tl.orbital.endSec + 0.15) {
      const orb = tl.orbital;
      const oScanDur = Math.max(0.25, orb.scanEndSec - orb.scanStartSec);

      if (t >= orb.scanStartSec && t <= orb.scanEndSec + 0.14 && orbProg.activeOcc) {
        const dot = dots[clamp(orbProg.activeOcc.mushafIndex, 0, totalVerses - 1)];
        const oBeamA =
          smoothstep(orb.scanStartSec, orb.scanStartSec + 0.12, t) *
          (1 - smoothstep(orb.scanEndSec - 0.08, orb.scanEndSec + 0.14, t));
        if (dot) drawLaserBeam(dot.rowNorm, oBeamA * 0.75, true);
      }

      const clockCx = cx;
      const clockCy = 615;
      const clockR = 148;
      const fadeOutOrb = 1 - smoothstep(orb.endSec - 0.45, orb.endSec + 0.05, t);
      const ringReveal = smoothstep(orb.scanEndSec + 0.08, orb.orbitLockSec, t) * fadeOutOrb;

      if (ringReveal > 0.01) {
        ctx.save();
        ctx.globalCompositeOperation = 'lighter';
        ctx.strokeStyle = `rgba(242, 202, 114, ${(0.28 * ringReveal).toFixed(3)})`;
        ctx.lineWidth = 10;
        ctx.beginPath();
        ctx.arc(clockCx, clockCy, clockR, -Math.PI * 0.5, -Math.PI * 0.5 + Math.PI * 2 * ringReveal);
        ctx.stroke();

        ctx.strokeStyle = `rgba(255, 238, 180, ${(0.90 * ringReveal).toFixed(3)})`;
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.arc(clockCx, clockCy, clockR, -Math.PI * 0.5, -Math.PI * 0.5 + Math.PI * 2 * ringReveal);
        ctx.stroke();
        ctx.restore();
      }

      // Fly the 12 exact sequential Quranic verse stars from compass -> 12 clock hour nodes!
      const orbList = orbitalOccs.slice(0, 12);
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      for (let k = 0; k < orbList.length; k++) {
        const dot = dots[clamp(orbList[k].mushafIndex, 0, totalVerses - 1)];
        if (!dot) continue;
        const hitSec = orb.scanStartSec + (k / Math.max(1, orbList.length - 1)) * oScanDur;
        if (t < hitSec) continue;

        const [sx, sy] = getDotPos(dot);
        const angle = -Math.PI * 0.5 + (k / 12) * Math.PI * 2;
        const tx = clockCx + Math.cos(angle) * clockR;
        const ty = clockCy + Math.sin(angle) * clockR;

        const flyStart = Math.max(hitSec + 0.14, orb.scanEndSec - 0.1 + k * 0.045);
        const flyP = easeInOutCubic(clamp((t - flyStart) / 0.78, 0, 1));
        const cpx = (sx + tx) * 0.5 + Math.cos(angle) * 140;
        const cpy = (sy + ty) * 0.5 - 90;
        const inv = 1 - flyP;
        const px = inv * inv * sx + 2 * inv * flyP * cpx + flyP * flyP * tx;
        const py = inv * inv * sy + 2 * inv * flyP * cpy + flyP * flyP * ty;

        const twinkle = 0.84 + 0.16 * Math.sin(t * 4.5 + k * 0.9);
        const starR = (10 + (1 - flyP) * 4.5) * twinkle;
        const sg = ctx.createRadialGradient(px, py, 0.5, px, py, starR * 1.9);
        sg.addColorStop(0, `rgba(255, 250, 226, ${(0.98 * fadeOutOrb).toFixed(3)})`);
        sg.addColorStop(0.38, `rgba(242, 202, 114, ${(0.65 * fadeOutOrb).toFixed(3)})`);
        sg.addColorStop(1, 'rgba(242, 202, 114, 0)');
        ctx.fillStyle = sg;
        ctx.beginPath();
        ctx.arc(px, py, starR * 1.9, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = `rgba(255, 252, 238, ${fadeOutOrb.toFixed(3)})`;
        ctx.beginPath();
        ctx.arc(px, py, 3.6, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();

      drawShockwaveRings(clockCx, clockCy, orb.orbitLockSec, true);
    }

    // ========================================================================
    // 6. BEAT 7: CLIMAX FULL-MATRIX ILLUMINATION LASER SWEEP
    // ========================================================================
    if (t >= tl.climax.sweepStartSec - 0.2 && t <= tl.climax.sweepEndSec + 0.35) {
      const cBeamA =
        smoothstep(tl.climax.sweepStartSec - 0.15, tl.climax.sweepStartSec + 0.12, t) *
        (1 - smoothstep(tl.climax.sweepEndSec - 0.12, tl.climax.sweepEndSec + 0.25, t));
      drawLaserBeam(climaxScanNorm, cBeamA, true);
    }

    // ========================================================================
    // 7. BEAT 8: REHBERİM KUR'AN BRAND FINALE (CLEAN GOLDEN HALO ON SAF YÖN C)
    // ========================================================================
    if (outroP > 0.005) {
      const op = easeOutCubic(outroP);
      const lockDt = Math.max(0, t - tl.outro.lockSec);
      const breathe = 1 + 0.018 * Math.sin(lockDt * 2.2);
      const starScale = (0.72 + 0.28 * op) * breathe;
      const starRot = (1 - op) * 0.42;

      ctx.save();
      ctx.globalCompositeOperation = 'lighter';

      const ringA = smoothstep(0.15, 0.95, op) * 0.24;
      ctx.strokeStyle = `rgba(182, 212, 248, ${ringA.toFixed(3)})`;
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.arc(outroCx, outroCy, 250 * (0.88 + 0.12 * op), 0, Math.PI * 2);
      ctx.stroke();

      const hasBrandLogo = Boolean(tl.outro.brandLogo && tl.outro.brandLogo.trim());
      const haloR = (hasBrandLogo ? 280 : 220) * starScale;
      const halo = ctx.createRadialGradient(outroCx, outroCy, 16, outroCx, outroCy, haloR);
      halo.addColorStop(0, `rgba(255, 234, 174, ${(0.38 * op).toFixed(3)})`);
      halo.addColorStop(0.52, `rgba(222, 162, 92, ${(0.18 * op).toFixed(3)})`);
      halo.addColorStop(1, 'rgba(233, 201, 123, 0)');
      ctx.fillStyle = halo;
      ctx.beginPath();
      ctx.arc(outroCx, outroCy, haloR, 0, Math.PI * 2);
      ctx.fill();

      const drawRubSquare = (rot: number, side: number, strokeStyle: string, lw: number) => {
        ctx.save();
        ctx.translate(outroCx, outroCy);
        ctx.rotate(rot);
        ctx.strokeStyle = strokeStyle;
        ctx.lineWidth = lw;
        ctx.strokeRect(-side * 0.5, -side * 0.5, side, side);
        ctx.restore();
      };

      if (hasBrandLogo) {
        const frameSide = 308 * starScale;
        const slowRot = starRot + lockDt * 0.04;
        drawRubSquare(slowRot, frameSide, `rgba(233, 201, 123, ${(0.18 * op).toFixed(3)})`, 1.4);
        drawRubSquare(slowRot + Math.PI * 0.25, frameSide, `rgba(233, 201, 123, ${(0.18 * op).toFixed(3)})`, 1.4);
      } else {
        const sqOuter = 176 * starScale;
        drawRubSquare(starRot, sqOuter, `rgba(255, 238, 184, ${(0.95 * op).toFixed(3)})`, 3.6);
        drawRubSquare(starRot + Math.PI * 0.25, sqOuter, `rgba(255, 238, 184, ${(0.95 * op).toFixed(3)})`, 3.6);
      }

      ctx.restore();
      drawShockwaveRings(outroCx, outroCy, tl.outro.lockSec, true);
    }

    // Minimal framing vignette (0.06 for Saf Yön C so cobalt sapphire & sunset amber remain vibrant!)
    const vigAlpha = activeTheme === 'safir_kehribar' ? 0.06 : 0.58;
    const vig = ctx.createRadialGradient(cx, H * 0.48, W * 0.44, cx, H * 0.5, H * 0.74);
    vig.addColorStop(0, 'rgba(0,0,0,0)');
    vig.addColorStop(1, `rgba(2, 6, 16, ${vigAlpha})`);
    ctx.fillStyle = vig;
    ctx.fillRect(0, 0, W, H);

    ctx.restore();
  }, [
    frame,
    t,
    width,
    height,
    dots,
    surahGeometries,
    ambientDust,
    totalVerses,
    cols,
    direction,
    enableCalibrationZoom,
    tl,
    calBeats,
    activePair,
    activePairPack,
    leftProg,
    rightProg,
    isOrbitalActive,
    orbProg,
    orbitalOccs,
    props.themeId,
  ]);

  // ==========================================================================
  // TYPOGRAPHY LAYER VISIBILITY ENVELOPES
  // ==========================================================================
  const hookAlpha =
    smoothstep(tl.coalesceStart + 0.15, tl.coalesceStart + 0.85, t) *
    (1 - smoothstep(tl.coalesceEnd - 0.35, tl.coalesceEnd + 0.08, t));

  const calAlpha =
    smoothstep(tl.calibrationStart - 0.05, tl.calibrationStart + 0.45, t) *
    (1 - smoothstep(tl.calibrationEnd - 0.40, tl.calibrationEnd, t));

  const pairHeaderAlpha = activePair
    ? smoothstep(activePair.startSec, activePair.startSec + 0.38, t) *
      (1 - smoothstep(activePair.endSec - 0.40, activePair.endSec, t))
    : 0;

  const pairEqualAlpha = activePair
    ? smoothstep(activePair.impactSec - 0.06, activePair.impactSec + 0.22, t) *
      (1 - smoothstep(activePair.endSec - 0.40, activePair.endSec, t))
    : 0;

  const leftColFocus = activePairPack
    ? t < activePairPack.windows.rightStart
      ? 1.0
      : t < activePairPack.pair.impactSec
        ? 0.78
        : 1.0
    : 1.0;

  const rightColFocus = activePairPack
    ? t < activePairPack.windows.rightStart
      ? 0.46
      : 1.0
    : 1.0;

  const pairProof = activePair?.proofAyah;
  const pairProofAlpha =
    pairProof && pairProof.revealSec !== undefined
      ? smoothstep(pairProof.revealSec, pairProof.revealSec + 0.65, t) *
        (1 - smoothstep((activePair?.endSec || 0) - 0.42, activePair?.endSec || 0, t))
      : 0;
  const pairProofRevealP =
    pairProof && pairProof.revealSec !== undefined
      ? clamp((t - pairProof.revealSec) / 1.35, 0, 1)
      : 0;

  const orbHeaderAlpha =
    smoothstep(tl.orbital.startSec, tl.orbital.startSec + 0.40, t) *
    (1 - smoothstep(tl.orbital.orbitLockSec - 0.60, tl.orbital.orbitLockSec - 0.05, t));

  const orbTwelveAlpha =
    smoothstep(tl.orbital.orbitLockSec - 0.1, tl.orbital.orbitLockSec + 0.35, t) *
    (1 - smoothstep(tl.orbital.endSec - 0.42, tl.orbital.endSec, t));

  const orbProofAlpha =
    smoothstep(tl.orbital.proofRevealSec, tl.orbital.proofRevealSec + 0.65, t) *
    (1 - smoothstep(tl.orbital.endSec - 0.42, tl.orbital.endSec, t));
  const orbProofRevealP = clamp((t - tl.orbital.proofRevealSec) / 1.3, 0, 1);

  const climaxProofAlpha =
    smoothstep(tl.climax.proofRevealSec, tl.climax.proofRevealSec + 0.7, t) *
    (1 - smoothstep(tl.climax.dissolveStartSec + 0.3, tl.climax.endSec - 0.1, t));
  const climaxProofRevealP = clamp((t - tl.climax.proofRevealSec) / 1.9, 0, 1);

  const outroTextAlpha = smoothstep(tl.outro.lockSec - 0.15, tl.outro.lockSec + 0.65, t);
  const outroFadeEnd = 1 - smoothstep(tl.outro.endSec - 0.4, tl.outro.endSec, t);

  const audioSrc = resolveAudioSrc(props.audioFile);

  const renderCounterBlock = (tint: 'gold' | 'blue', count: number, scanStarted: boolean) => {
    const showDigits = scanStarted && count > 0;
    const color = tint === 'gold' ? GOLD_PRIMARY : BLUE_PRIMARY;
    const glow = tint === 'gold' ? GOLD_GLOW : BLUE_GLOW;
    if (showDigits) {
      return (
        <div
          style={{
            fontFamily: EDITORIAL_SERIF,
            fontSize: 108,
            fontWeight: 400,
            lineHeight: 1.0,
            color,
            textShadow: `0 0 34px ${glow}`,
            fontVariantNumeric: 'lining-nums tabular-nums',
            fontFeatureSettings: '"lnum" 1, "tnum" 1',
            letterSpacing: '0.02em',
          }}
        >
          {count}
        </div>
      );
    }
    return (
      <div style={{ display: 'flex', gap: 14, justifyContent: 'center', alignItems: 'center', height: 108 }}>
        {[0, 1, 2].map((ring) => (
          <span
            key={ring}
            style={{
              width: 32,
              height: 32,
              borderRadius: '50%',
              border: `2.5px solid ${tint === 'gold' ? 'rgba(242,202,114,0.52)' : 'rgba(149,204,255,0.52)'}`,
              boxShadow: `0 0 14px ${tint === 'gold' ? 'rgba(242,202,114,0.22)' : 'rgba(149,204,255,0.22)'}`,
            }}
          />
        ))}
      </div>
    );
  };

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#0F3A80',
        width,
        height,
        overflow: 'hidden',
        fontFamily: EDITORIAL_SERIF,
      }}
    >
      {audioSrc ? <Audio src={audioSrc} volume={1} /> : null}

      {/* LAYER 1: SAF YÖN C + 6.236-DOT KUR'ÂN NOKTA PUSULASI + SURAH POLYGONS */}
      <canvas
        ref={canvasRef}
        width={width}
        height={height}
        style={{ position: 'absolute', inset: 0, width, height }}
      />

      {/* LAYER 2: BEAT 1 — HOOK HEADLINE */}
      {hookAlpha > 0.01 ? (
        <div
          style={{
            position: 'absolute',
            top: 375,
            left: 80,
            right: 80,
            textAlign: 'center',
            opacity: hookAlpha,
            transform: `translateY(${(1 - hookAlpha) * 14}px)`,
          }}
        >
          {(props.hookLines || []).map((line, i) => (
            <div
              key={i}
              style={{
                fontFamily: EDITORIAL_SERIF,
                fontSize: 64,
                fontWeight: 400,
                lineHeight: 1.24,
                color: TEXT_WHITE,
                letterSpacing: '0.015em',
                textShadow: '0 6px 28px rgba(0,0,0,0.55)',
              }}
            >
              {line}
            </div>
          ))}
        </div>
      ) : null}

      {/* LAYER 3: BEAT 2 — CALIBRATION HEADLINE */}
      {calAlpha > 0.01 ? (
        <div
          style={{
            position: 'absolute',
            top: 365,
            left: 80,
            right: 80,
            textAlign: 'center',
            opacity: calAlpha,
            transform: `translateY(${(1 - calAlpha) * 10}px)`,
          }}
        >
          {(props.calibrationLines || []).map((line, i) => {
            const hl = props.calibrationHighlight || '6.236';
            const parts = line.includes(hl) ? line.split(hl) : [line];
            return (
              <div
                key={i}
                style={{
                  fontFamily: EDITORIAL_SERIF,
                  fontSize: 54,
                  fontWeight: 400,
                  lineHeight: 1.32,
                  color: TEXT_WHITE,
                  letterSpacing: '0.015em',
                  textShadow: '0 6px 24px rgba(0,0,0,0.5)',
                }}
              >
                {parts.length > 1 ? (
                  <>
                    {parts[0]}
                    <span
                      style={{
                        color: GOLD_PRIMARY,
                        fontWeight: 600,
                        fontVariantNumeric: 'lining-nums',
                        fontFeatureSettings: '"lnum" 1',
                        textShadow: `0 0 26px ${GOLD_GLOW}`,
                      }}
                    >
                      {hl}
                    </span>
                    {parts[1]}
                  </>
                ) : (
                  line
                )}
              </div>
            );
          })}
        </div>
      ) : null}

      {/* LAYER 4: BEATS 3–5 — SEQUENTIAL PAIR COUNTERS & EQUALITY SIGN */}
      {activePair && activePairPack && pairHeaderAlpha > 0.01 ? (
        <div
          style={{
            position: 'absolute',
            top: 242,
            left: 72,
            right: 72,
            opacity: pairHeaderAlpha,
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            {/* LEFT COLUMN (GOLD — FIRST SCANNED) */}
            <div style={{ width: 420, textAlign: 'center', opacity: leftColFocus }}>
              <div
                dir="rtl"
                style={{
                  fontFamily: ZAKIRUN_ARABIC_FONT,
                  fontSize: 66,
                  lineHeight: 1.25,
                  color: GOLD_PRIMARY,
                  textShadow: `0 0 28px ${GOLD_GLOW}`,
                }}
              >
                {activePair.left.arabic}
              </div>
              <div
                style={{
                  marginTop: 6,
                  fontSize: 20,
                  fontWeight: 600,
                  letterSpacing: '0.24em',
                  color: 'rgba(255, 224, 146, 0.90)',
                }}
              >
                {activePair.left.translit}
              </div>
              <div
                style={{
                  marginTop: 4,
                  fontSize: 30,
                  fontWeight: 400,
                  color: 'rgba(242, 247, 255, 0.94)',
                }}
              >
                {activePair.left.meaning}
              </div>
              <div style={{ marginTop: 12 }}>
                {renderCounterBlock('gold', leftProg.ignitedCount, t >= activePairPack.windows.leftStart)}
              </div>
            </div>

            {/* RIGHT COLUMN (SAPPHIRE ICE — SECOND SCANNED) */}
            <div style={{ width: 420, textAlign: 'center', opacity: rightColFocus }}>
              <div
                dir="rtl"
                style={{
                  fontFamily: ZAKIRUN_ARABIC_FONT,
                  fontSize: 66,
                  lineHeight: 1.25,
                  color: BLUE_PRIMARY,
                  textShadow: `0 0 28px ${BLUE_GLOW}`,
                }}
              >
                {activePair.right.arabic}
              </div>
              <div
                style={{
                  marginTop: 6,
                  fontSize: 20,
                  fontWeight: 600,
                  letterSpacing: '0.24em',
                  color: 'rgba(176, 220, 255, 0.90)',
                }}
              >
                {activePair.right.translit}
              </div>
              <div
                style={{
                  marginTop: 4,
                  fontSize: 30,
                  fontWeight: 400,
                  color: 'rgba(242, 247, 255, 0.94)',
                }}
              >
                {activePair.right.meaning}
              </div>
              <div style={{ marginTop: 12 }}>
                {renderCounterBlock('blue', rightProg.ignitedCount, t >= activePairPack.windows.rightStart)}
              </div>
            </div>
          </div>

          {/* CENTRAL EQUALITY SIGN (=) */}
          {pairEqualAlpha > 0.01 ? (
            <div
              style={{
                position: 'absolute',
                left: 0,
                right: 0,
                top: 172,
                textAlign: 'center',
                fontFamily: EDITORIAL_SERIF,
                fontSize: 78,
                fontWeight: 400,
                color: GOLD_BRIGHT,
                opacity: pairEqualAlpha,
                transform: `scale(${0.75 + 0.25 * pairEqualAlpha})`,
                textShadow: `0 0 32px ${GOLD_GLOW}`,
              }}
            >
              =
            </div>
          ) : null}
        </div>
      ) : null}

      {/* LIVE MUSHAF TELEMETRY HUD (BELOW COMPASS, REELS SAFE-ZONE BOTTOM >= 380px!) */}
      {liveHud ? (
        <div
          style={{
            position: 'absolute',
            top: 1412,
            left: 88,
            right: 88,
            display: 'flex',
            justifyContent: 'center',
          }}
        >
          <div
            style={{
              minWidth: 740,
              maxWidth: 904,
              padding: '16px 28px',
              borderRadius: 22,
              backgroundColor: 'rgba(6, 18, 42, 0.78)',
              border: `1.8px solid ${
                liveHud.tint === 'amber'
                  ? 'rgba(242, 202, 114, 0.72)'
                  : liveHud.tint === 'sapphire'
                    ? 'rgba(149, 204, 255, 0.76)'
                    : 'rgba(255, 228, 152, 0.86)'
              }`,
              boxShadow:
                liveHud.tint === 'sapphire'
                  ? '0 10px 30px rgba(0, 0, 0, 0.45), 0 0 24px rgba(132, 198, 255, 0.22)'
                  : '0 10px 30px rgba(0, 0, 0, 0.45), 0 0 24px rgba(242, 202, 114, 0.22)',
              textAlign: 'center',
            }}
          >
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: 18,
                flexWrap: 'wrap',
              }}
            >
              <span
                style={{
                  fontFamily: EDITORIAL_SERIF,
                  fontSize: 28,
                  fontWeight: 600,
                  letterSpacing: '0.09em',
                  fontVariantNumeric: 'lining-nums tabular-nums',
                  fontFeatureSettings: '"lnum" 1, "tnum" 1',
                  color: liveHud.tint === 'sapphire' ? BLUE_BRIGHT : GOLD_BRIGHT,
                }}
              >
                {liveHud.mainLine}
              </span>
              {liveHud.arabicWord ? (
                <span
                  dir="rtl"
                  style={{
                    fontFamily: ZAKIRUN_ARABIC_FONT,
                    fontSize: 34,
                    lineHeight: 1.15,
                    color: liveHud.tint === 'sapphire' ? BLUE_PRIMARY : GOLD_PRIMARY,
                  }}
                >
                  {liveHud.arabicWord}
                </span>
              ) : null}
              {liveHud.badge ? (
                <span
                  style={{
                    padding: '4px 12px',
                    borderRadius: 999,
                    fontSize: 18,
                    fontWeight: 600,
                    letterSpacing: '0.08em',
                    backgroundColor:
                      liveHud.tint === 'sapphire'
                        ? 'rgba(149, 204, 255, 0.22)'
                        : 'rgba(242, 202, 114, 0.22)',
                    border: `1px solid ${liveHud.tint === 'sapphire' ? BLUE_PRIMARY : GOLD_PRIMARY}`,
                    color: TEXT_WHITE,
                  }}
                >
                  {liveHud.badge}
                </span>
              ) : null}
            </div>
            <div
              style={{
                marginTop: 6,
                fontFamily: EDITORIAL_SERIF,
                fontSize: 22,
                fontWeight: 400,
                letterSpacing: '0.07em',
                fontVariantNumeric: 'lining-nums tabular-nums',
                fontFeatureSettings: '"lnum" 1, "tnum" 1',
                color: 'rgba(222, 235, 252, 0.90)',
              }}
            >
              {liveHud.subLine}
            </div>
          </div>
        </div>
      ) : null}

      {/* PAIR #3 MONUMENTAL PROOF AYAH (ÂL-İ İMRÂN 3:59) */}
      {pairProof && pairProofAlpha > 0.01 ? (
        <div
          style={{
            position: 'absolute',
            top: 760,
            left: 76,
            right: 76,
            textAlign: 'center',
            opacity: pairProofAlpha,
          }}
        >
          <div
            dir="rtl"
            style={{
              fontFamily: ZAKIRUN_ARABIC_FONT,
              fontSize: 64,
              lineHeight: 1.85,
              color: TEXT_WHITE,
              marginBottom: 24,
            }}
          >
            {renderHighlightedTokens(
              pairProof.arabicText,
              pairProof.arabicGoldWords,
              pairProof.arabicBlueWords,
              pairProofRevealP,
              true,
            )}
          </div>
          <div
            style={{
              fontFamily: EDITORIAL_SERIF,
              fontSize: 38,
              fontWeight: 400,
              lineHeight: 1.46,
              color: 'rgba(242, 247, 255, 0.96)',
              marginBottom: 22,
            }}
          >
            {renderHighlightedTokens(
              pairProof.turkishText,
              pairProof.turkishGoldWords,
              pairProof.turkishBlueWords,
              pairProofRevealP,
              false,
            )}
          </div>
          <div
            style={{
              fontSize: 22,
              fontWeight: 600,
              letterSpacing: '0.26em',
              fontVariantNumeric: 'lining-nums',
              fontFeatureSettings: '"lnum" 1',
              color: GOLD_BRIGHT,
            }}
          >
            {pairProof.refLabel}
          </div>
        </div>
      ) : null}

      {/* LAYER 5: BEAT 6 — SHAHR 12 HEADER + ORBITAL CLOCK NUMBER + TEVBE 9:36 PROOF */}
      {orbHeaderAlpha > 0.01 ? (
        <div
          style={{
            position: 'absolute',
            top: 326,
            left: 80,
            right: 80,
            textAlign: 'center',
            opacity: orbHeaderAlpha,
          }}
        >
          <div
            dir="rtl"
            style={{
              fontFamily: ZAKIRUN_ARABIC_FONT,
              fontSize: 72,
              lineHeight: 1.25,
              color: GOLD_PRIMARY,
              textShadow: `0 0 30px ${GOLD_GLOW}`,
            }}
          >
            {tl.orbital.arabic}
          </div>
          <div
            style={{
              marginTop: 8,
              fontSize: 21,
              fontWeight: 600,
              letterSpacing: '0.26em',
              color: 'rgba(255, 224, 146, 0.90)',
            }}
          >
            {tl.orbital.translit}
          </div>
          <div
            style={{
              marginTop: 6,
              fontSize: 32,
              fontWeight: 400,
              color: 'rgba(242, 247, 255, 0.94)',
            }}
          >
            {tl.orbital.meaning}
          </div>
        </div>
      ) : null}

      {orbTwelveAlpha > 0.01 ? (
        <div
          style={{
            position: 'absolute',
            top: 552,
            left: 0,
            right: 0,
            textAlign: 'center',
            opacity: orbTwelveAlpha,
            transform: `scale(${0.84 + 0.16 * orbTwelveAlpha})`,
            fontFamily: EDITORIAL_SERIF,
            fontSize: 112,
            fontWeight: 400,
            lineHeight: 1.1,
            fontVariantNumeric: 'lining-nums tabular-nums',
            fontFeatureSettings: '"lnum" 1, "tnum" 1',
            color: GOLD_PRIMARY,
            textShadow: `0 0 36px ${GOLD_GLOW}`,
          }}
        >
          {tl.orbital.count}
        </div>
      ) : null}

      {orbProofAlpha > 0.01 ? (
        <div
          style={{
            position: 'absolute',
            top: 848,
            left: 76,
            right: 76,
            textAlign: 'center',
            opacity: orbProofAlpha,
          }}
        >
          <div
            dir="rtl"
            style={{
              fontFamily: ZAKIRUN_ARABIC_FONT,
              fontSize: 60,
              lineHeight: 1.85,
              color: TEXT_WHITE,
              marginBottom: 24,
            }}
          >
            {renderHighlightedTokens(
              tl.orbital.proofAyah.arabicText,
              tl.orbital.proofAyah.arabicGoldWords,
              tl.orbital.proofAyah.arabicBlueWords,
              orbProofRevealP,
              true,
            )}
          </div>
          <div
            style={{
              fontFamily: EDITORIAL_SERIF,
              fontSize: 38,
              fontWeight: 400,
              lineHeight: 1.46,
              color: 'rgba(242, 247, 255, 0.96)',
              marginBottom: 22,
            }}
          >
            {renderHighlightedTokens(
              tl.orbital.proofAyah.turkishText,
              tl.orbital.proofAyah.turkishGoldWords,
              tl.orbital.proofAyah.turkishBlueWords,
              orbProofRevealP,
              false,
            )}
          </div>
          <div
            style={{
              fontSize: 22,
              fontWeight: 600,
              letterSpacing: '0.26em',
              fontVariantNumeric: 'lining-nums',
              fontFeatureSettings: '"lnum" 1',
              color: GOLD_BRIGHT,
            }}
          >
            {tl.orbital.proofAyah.refLabel}
          </div>
        </div>
      ) : null}

      {/* LAYER 6: BEAT 7 — CLIMAX AYAH (NİSÂ 4:82) WITH ZAKIRUN + AYET END ROSETTE */}
      {climaxProofAlpha > 0.01 ? (
        <div
          style={{
            position: 'absolute',
            top: 332,
            left: 72,
            right: 72,
            textAlign: 'center',
            opacity: climaxProofAlpha,
          }}
        >
          <div
            dir="rtl"
            style={{
              fontFamily: ZAKIRUN_ARABIC_FONT,
              fontSize: 54,
              lineHeight: 1.9,
              color: TEXT_WHITE,
              marginBottom: 22,
            }}
          >
            {renderHighlightedTokens(
              tl.climax.proofAyah.arabicText,
              tl.climax.proofAyah.arabicGoldWords,
              tl.climax.proofAyah.arabicBlueWords,
              climaxProofRevealP,
              true,
            )}
            <span
              style={{
                display: 'inline-flex',
                marginRight: 10,
                opacity: clamp((climaxProofRevealP - 0.72) / 0.28, 0, 1),
              }}
            >
              <AyetEndRosette
                ayahNo={tl.climax.proofAyah.ayahNo}
                size={52}
                color={GOLD_PRIMARY}
                numberColor={GOLD_BRIGHT}
                glowColor={GOLD_GLOW}
              />
            </span>
          </div>
          <div
            style={{
              fontFamily: EDITORIAL_SERIF,
              fontSize: 34,
              fontWeight: 400,
              lineHeight: 1.48,
              color: 'rgba(242, 247, 255, 0.96)',
              marginBottom: 22,
            }}
          >
            {renderHighlightedTokens(
              tl.climax.proofAyah.turkishText,
              tl.climax.proofAyah.turkishGoldWords,
              tl.climax.proofAyah.turkishBlueWords,
              climaxProofRevealP,
              false,
            )}
          </div>
          <div
            style={{
              fontSize: 22,
              fontWeight: 600,
              letterSpacing: '0.26em',
              fontVariantNumeric: 'lining-nums',
              fontFeatureSettings: '"lnum" 1',
              color: GOLD_BRIGHT,
              marginBottom: 14,
            }}
          >
            {tl.climax.proofAyah.refLabel}
          </div>
          {tl.climax.footnote ? (
            <div
              style={{
                fontFamily: EDITORIAL_SERIF,
                fontSize: 20,
                fontWeight: 400,
                fontVariantNumeric: 'lining-nums',
                fontFeatureSettings: '"lnum" 1',
                color: 'rgba(218, 232, 250, 0.80)',
                letterSpacing: '0.03em',
              }}
            >
              {tl.climax.footnote}
            </div>
          ) : null}
        </div>
      ) : null}

      {/* LAYER 7: BEAT 8 — OFFICIAL TRANSPARENT CHANNEL LOGO (`Rehberim Kur'an`) */}
      {outroTextAlpha > 0.01 ? (
        <>
          {tl.outro.brandLogo ? (
            <div
              style={{
                position: 'absolute',
                top: 590,
                left: 0,
                right: 0,
                display: 'flex',
                justifyContent: 'center',
                alignItems: 'center',
                opacity: outroTextAlpha * outroFadeEnd,
                transform: `scale(${(0.84 + 0.16 * easeOutCubic(outroTextAlpha)) * (1 + 0.012 * Math.sin(Math.max(0, t - tl.outro.lockSec) * 2.1))})`,
              }}
            >
              <Img
                src={resolveAudioSrc(tl.outro.brandLogo)}
                style={{
                  width: 420,
                  height: 420,
                  objectFit: 'contain',
                  filter:
                    'drop-shadow(0 0 34px rgba(242, 202, 114, 0.44)) drop-shadow(0 18px 42px rgba(0, 0, 0, 0.68))',
                }}
              />
            </div>
          ) : (
            <div
              dir="rtl"
              style={{
                position: 'absolute',
                top: 752,
                left: 0,
                right: 0,
                textAlign: 'center',
                fontFamily: ZAKIRUN_ARABIC_FONT,
                fontSize: 64,
                lineHeight: 1.35,
                color: GOLD_BRIGHT,
                opacity: outroTextAlpha * outroFadeEnd,
                textShadow: `0 0 28px ${GOLD_GLOW}`,
              }}
            >
              {tl.outro.arabicEmblem}
            </div>
          )}
          <div
            style={{
              position: 'absolute',
              top: tl.outro.brandLogo ? 1052 : 995,
              left: 60,
              right: 60,
              textAlign: 'center',
              opacity: outroTextAlpha * outroFadeEnd,
              transform: `translateY(${(1 - outroTextAlpha) * 14}px)`,
            }}
          >
            <div
              style={{
                fontFamily: EDITORIAL_SERIF,
                fontSize: tl.outro.brandLogo ? 42 : 46,
                fontWeight: 500,
                letterSpacing: tl.outro.brandLogo ? '0.24em' : '0.28em',
                color: TEXT_WHITE,
                textShadow: '0 4px 20px rgba(0,0,0,0.55)',
              }}
            >
              {tl.outro.brandTitle}
            </div>
            <div
              style={{
                marginTop: 14,
                fontFamily: EDITORIAL_SERIF,
                fontSize: 21,
                fontWeight: 400,
                letterSpacing: '0.34em',
                color: TEXT_MUTED,
              }}
            >
              {tl.outro.brandSubtitle}
            </div>
          </div>
        </>
      ) : null}
    </AbsoluteFill>
  );
};
