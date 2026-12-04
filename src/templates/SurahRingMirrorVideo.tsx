import React, { useLayoutEffect, useMemo, useRef } from 'react';
import { AbsoluteFill, Audio, Img, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { AyetEndRosette } from '../components/AyetEndRosette';
import { EDITORIAL_SERIF, ZAKIRUN_ARABIC_FONT } from '../fonts';
import { clamp, finiteOr } from './animations/mathUtils';
import {
  DEFAULT_REHBERIM_THEME,
  drawRehberimBackdrop,
  type RehberimThemeId,
} from './animations/rehberimThemes';

export const HANEFI_NON_FIGURATIVE_LOCK = true as const;

export interface RingSectionDef {
  code: string;
  pairKey: string;
  title: string;
  startAyah: number;
  endAyah: number;
  verseCount: number;
  indentLevel: number;
  color: string;
  glow: string;
}

export interface RingAyahSnippet {
  surahNo: number;
  ayahNo: number;
  arabicText: string;
  turkishText: string;
  refLabel?: string;
  highlightArabic?: string[];
  highlightTurkish?: string[];
}

export interface RingComparisonBeat {
  id: string;
  pairKey: string;
  topIdx: number;
  bottomIdx: number;
  color: string;
  startSec: number;
  bridgeSec: number;
  endSec: number;
  topLabel: string;
  bottomLabel: string;
  bridgeBadge: string;
  topAyah: RingAyahSnippet;
  bottomAyah: RingAyahSnippet;
}

export interface SurahRingMirrorProps {
  slug: string;
  title: string;
  totalVerses?: number;
  hookLines: string[];
  hookHighlight?: string;
  sectionsHeadline: string[];
  sectionsHighlight?: string;
  foldHeadline: string[];
  foldHighlight?: string;
  academicFootnote?: string;
  sections: RingSectionDef[];
  themeId?: RehberimThemeId;
  audioFile?: string;
  audioMode?: 'acoustic_pure' | 'narrated_hybrid';
  timeline: {
    fps?: number;
    totalDurationSec: number;
    hookStart: number;
    hookEnd: number;
    sectionsStart: number;
    sectionsEnd: number;
    foldStart: number;
    foldPeakStart: number;
    foldPeakEnd: number;
    foldEnd: number;
    comparisons: RingComparisonBeat[];
    centerAxis: {
      startSec: number;
      flareSec: number;
      proofRevealSec: number;
      endSec: number;
      headline: string[];
      headlineHighlight?: string;
      headlineHighlightWord?: string;
      verseNumber: number;
      ayah: RingAyahSnippet;
    };
    revelationSpan: {
      startSec: number;
      flareSec: number;
      endSec: number;
      headline: string[];
      highlightWords?: string[];
      verseLabel: string;
      targetRowIdx: number;
      targetDotOffset: number;
    };
    climax: {
      startSec: number;
      revealSec: number;
      endSec: number;
      ayah: RingAyahSnippet;
    };
    outro: {
      startSec: number;
      lockSec: number;
      endSec: number;
      brandLogo?: string;
      arabicEmblem: string;
      brandTitle: string;
      brandSubtitle: string;
    };
  };
}

// ============================================================================
// DETERMINISTIC MATH, COLORS & ASSET HELPERS
// ============================================================================
const smoothstep = (e0: number, e1: number, x: number): number => {
  if (e1 <= e0) return x >= e1 ? 1 : 0;
  const p = clamp((x - e0) / (e1 - e0), 0, 1);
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

const hexToRgb = (hex: string): [number, number, number] => {
  const clean = (hex || '#E9C97B').replace('#', '');
  const full = clean.length === 3 ? clean.split('').map((c) => c + c).join('') : clean;
  const num = parseInt(full, 16);
  if (!Number.isFinite(num)) return [233, 201, 123];
  return [(num >> 16) & 255, (num >> 8) & 255, num & 255];
};

const resolveAssetSrc = (raw?: string): string => {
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

const createPrng = (seed: number) => {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
};

export const computeSurahRingFrames = (props: Partial<SurahRingMirrorProps>, fps = 30): number => {
  const sec = finiteOr(props?.timeline?.totalDurationSec ?? 72.0, 72.0);
  return Math.max(90, Math.ceil(sec * fps));
};

const GOLD_PRIMARY = '#E9C97B';
const GOLD_BRIGHT = '#FFF0C2';
const GOLD_GLOW = 'rgba(233, 201, 123, 0.52)';
const TEXT_WHITE = '#F2F6FC';
const TEXT_MUTED = 'rgba(182, 201, 224, 0.76)';

const normToken = (tok: string): string =>
  tok
    .replace(/[.,;:!?«»"“”'’()ۖۗۘۙۚۛۜ]/g, '')
    .trim()
    .toLowerCase();

const renderHighlightedText = (
  text: string,
  highlights: string[] = [],
  accentHex = GOLD_PRIMARY,
  revealProgress = 1,
  isArabic = false,
) => {
  const tokens = (text || '').trim().split(/\s+/).filter(Boolean);
  const hiSet = new Set(highlights.map(normToken));
  const [r, g, b] = hexToRgb(accentHex);

  return tokens.map((tok, idx) => {
    const n = normToken(tok);
    const isHi = hiSet.has(n) || highlights.some((h) => h && tok.includes(h));
    const thr = tokens.length <= 1 ? 0 : idx / tokens.length;
    const alpha = clamp((revealProgress - thr * 0.7) / 0.3, 0, 1);

    return (
      <span
        key={`${idx}-${tok}`}
        style={{
          color: isHi ? accentHex : TEXT_WHITE,
          textShadow: isHi
            ? `0 0 24px rgba(${r},${g},${b},0.62), 0 2px 10px rgba(0,0,0,0.65)`
            : '0 4px 18px rgba(0,0,0,0.55)',
          opacity: alpha,
          display: 'inline-block',
          marginLeft: isArabic ? '0.26em' : undefined,
          marginRight: isArabic ? undefined : '0.24em',
          transform: `translateY(${(1 - alpha) * 7}px)`,
        }}
      >
        {tok}
      </span>
    );
  });
};

// ============================================================================
// DEFAULT STUDIO PREVIEW PROPS (BAKARA 286-VERSE RING MIRROR)
// ============================================================================
export const DEFAULT_SURAH_RING_PROPS: SurahRingMirrorProps = {
  slug: 'ref02-bakara-ayna-mimarisi',
  title: 'Bakara Sûresi: Ayna Gibi İnşa Edilen Sûre',
  totalVerses: 286,
  hookLines: ["Kur'ân'ın en uzun sûresi", 'bir ayna gibi inşa edildi.'],
  hookHighlight: 'ayna',
  sectionsHeadline: ['Bakara Sûresi: 286 âyet,', 'dokuz simetrik bölüm.'],
  sectionsHighlight: 'dokuz',
  foldHeadline: ['Tam ortadan katladığınızda,', 'her bölüm ikizinin üstüne iner.'],
  foldHighlight: 'ikizinin',
  academicFootnote: "HALKA MİMARİSİ: RAYMOND FARRİN, THE MUSLİM WORLD (2010) · DİYANET VAKFI MEÂLİ",
  sections: [
    { code: 'A', pairKey: 'A', title: 'İMAN', startAyah: 1, endAyah: 20, verseCount: 20, indentLevel: 0, color: '#E9C97B', glow: 'rgba(233,201,123,0.55)' },
    { code: 'B', pairKey: 'B', title: 'YARATILIŞ', startAyah: 21, endAyah: 39, verseCount: 19, indentLevel: 1, color: '#6EAFF8', glow: 'rgba(110,175,248,0.55)' },
    { code: 'C', pairKey: 'C', title: "İSRÂİLOĞULLARI'NA ŞERİAT", startAyah: 40, endAyah: 103, verseCount: 64, indentLevel: 2, color: '#72D6A7', glow: 'rgba(114,214,167,0.55)' },
    { code: 'D', pairKey: 'D', title: 'HZ. İBRÂHİM İMTİHAN EDİLDİ', startAyah: 104, endAyah: 141, verseCount: 38, indentLevel: 3, color: '#E39A9A', glow: 'rgba(227,154,154,0.55)' },
    { code: 'E', pairKey: 'E', title: 'KIBLE · TAM MERKEZ', startAyah: 142, endAyah: 152, verseCount: 11, indentLevel: 4, color: '#F5F9FF', glow: 'rgba(255,255,255,0.65)' },
    { code: "D'", pairKey: 'D', title: 'SİZ DE İMTİHAN EDİLECEKSİNİZ', startAyah: 153, endAyah: 177, verseCount: 25, indentLevel: 3, color: '#E39A9A', glow: 'rgba(227,154,154,0.55)' },
    { code: "C'", pairKey: 'C', title: 'MÜSLÜMANLARA ŞERİAT', startAyah: 178, endAyah: 253, verseCount: 76, indentLevel: 2, color: '#72D6A7', glow: 'rgba(114,214,167,0.55)' },
    { code: "B'", pairKey: 'B', title: 'YARATILIŞ VE DİRİLTME', startAyah: 254, endAyah: 284, verseCount: 31, indentLevel: 1, color: '#6EAFF8', glow: 'rgba(110,175,248,0.55)' },
    { code: "A'", pairKey: 'A', title: 'İMAN', startAyah: 285, endAyah: 286, verseCount: 2, indentLevel: 0, color: '#E9C97B', glow: 'rgba(233,201,123,0.55)' },
  ],
  themeId: DEFAULT_REHBERIM_THEME,
  audioFile: '',
  audioMode: 'acoustic_pure',
  timeline: {
    fps: 30,
    totalDurationSec: 72.0,
    hookStart: 0.0,
    hookEnd: 4.2,
    sectionsStart: 4.2,
    sectionsEnd: 10.5,
    foldStart: 10.5,
    foldPeakStart: 12.6,
    foldPeakEnd: 14.5,
    foldEnd: 16.5,
    comparisons: [
      {
        id: 'pair_A', pairKey: 'A', topIdx: 0, bottomIdx: 8, color: '#E9C97B',
        startSec: 16.5, bridgeSec: 18.8, endSec: 23.5,
        topLabel: 'A · BAKARA 2:4', bottomLabel: "A' · BAKARA 2:285",
        bridgeBadge: 'AYNI KELİMELER: İMAN ETMEK · İNDİRİLEN VAHİY',
        topAyah: { surahNo: 2, ayahNo: 4, arabicText: 'وَالَّذ۪ينَ يُؤْمِنُونَ بِمَٓا اُنْزِلَ اِلَيْكَ', turkishText: 'Onlar, sana indirilene iman ederler.', highlightArabic: ['يُؤْمِنُونَ', 'اُنْزِلَ'], highlightTurkish: ['indirilene', 'iman'] },
        bottomAyah: { surahNo: 2, ayahNo: 285, arabicText: 'اٰمَنَ الرَّسُولُ بِمَٓا اُنْزِلَ اِلَيْهِ', turkishText: 'Peygamber, kendisine indirilene iman etti.', highlightArabic: ['اٰمَنَ', 'اُنْزِلَ'], highlightTurkish: ['indirilene', 'iman'] },
      },
      {
        id: 'pair_B', pairKey: 'B', topIdx: 1, bottomIdx: 7, color: '#6EAFF8',
        startSec: 23.5, bridgeSec: 25.8, endSec: 30.8,
        topLabel: 'B · BAKARA 2:28', bottomLabel: "B' · BAKARA 2:258",
        bridgeBadge: 'AYNI KELİMELER: DİRİLTMEK · ÖLDÜRMEK',
        topAyah: { surahNo: 2, ayahNo: 28, arabicText: 'فَاَحْيَاكُمْۚ ثُمَّ يُم۪يتُكُمْ', turkishText: 'O sizi diriltti; sonra sizi öldürecektir.', highlightArabic: ['فَاَحْيَاكُمْۚ', 'يُم۪يتُكُمْ'], highlightTurkish: ['diriltti;', 'öldürecektir.'] },
        bottomAyah: { surahNo: 2, ayahNo: 258, arabicText: 'رَبِّيَ الَّذ۪ي يُحْـي۪ وَيُم۪يتُ', turkishText: 'Rabbim hayat veren ve öldürendir.', highlightArabic: ['يُحْـي۪', 'وَيُم۪يتُ'], highlightTurkish: ['hayat', 'veren', 'öldürendir.'] },
      },
      {
        id: 'pair_C', pairKey: 'C', topIdx: 2, bottomIdx: 6, color: '#72D6A7',
        startSec: 30.8, bridgeSec: 33.1, endSec: 38.5,
        topLabel: 'C · BAKARA 2:87', bottomLabel: "C' · BAKARA 2:183",
        bridgeBadge: 'AYNI ARAPÇA KÖK: K-T-B (ك ت ب · YAZMAK / FARZ KILMAK)',
        topAyah: { surahNo: 2, ayahNo: 87, arabicText: 'وَلَقَدْ اٰتَيْنَا مُوسَى الْكِتَابَ', turkishText: "Andolsun, biz Mûsâ'ya Kitâb'ı verdik.", highlightArabic: ['الْكِتَابَ'], highlightTurkish: ["Kitâb'ı"] },
        bottomAyah: { surahNo: 2, ayahNo: 183, arabicText: 'كُتِبَ عَلَيْكُمُ الصِّيَامُ كَمَا كُتِبَ عَلَى الَّذ۪ينَ مِنْ قَبْلِكُمْ', turkishText: 'Oruç, sizden öncekilere farz kılındığı gibi size de farz kılındı.', highlightArabic: ['كُتِبَ'], highlightTurkish: ['farz'] },
      },
      {
        id: 'pair_D', pairKey: 'D', topIdx: 3, bottomIdx: 5, color: '#E39A9A',
        startSec: 38.5, bridgeSec: 40.8, endSec: 46.2,
        topLabel: 'D · BAKARA 2:124', bottomLabel: "D' · BAKARA 2:155",
        bridgeBadge: 'AYNI ARAPÇA KÖK: B-L-V (ب ل و · İMTİHAN ETMEK)',
        topAyah: { surahNo: 2, ayahNo: 124, arabicText: 'وَاِذِ ابْتَلٰٓى اِبْرٰه۪يمَ رَبُّهُ', turkishText: "Bir zamanlar Rabbi İbrâhim'i imtihan etmişti.", highlightArabic: ['ابْتَلٰٓى'], highlightTurkish: ['imtihan'] },
        bottomAyah: { surahNo: 2, ayahNo: 155, arabicText: 'وَلَنَبْلُوَنَّكُمْ بِشَيْءٍ', turkishText: 'Andolsun ki sizi mutlaka imtihan ederiz.', highlightArabic: ['وَلَنَبْلُوَنَّكُمْ'], highlightTurkish: ['imtihan'] },
      },
    ],
    centerAxis: {
      startSec: 46.2, flareSec: 47.0, proofRevealSec: 48.2, endSec: 54.0,
      headline: ['Tam katlanma noktasında: 143. âyet.', 'İlk yarının bittiği yer. Kelimesi: “orta”.'],
      headlineHighlight: '143.',
      headlineHighlightWord: '“orta”',
      verseNumber: 143,
      ayah: { surahNo: 2, ayahNo: 143, refLabel: 'BAKARA 2:143', arabicText: 'وَكَذٰلِكَ جَعَلْنَاكُمْ اُمَّةً وَسَطاً', turkishText: 'İşte böylece sizi dengeli, orta bir ümmet kıldık.', highlightArabic: ['وَسَطاً'], highlightTurkish: ['dengeli,', 'orta'] },
    },
    revelationSpan: {
      startSec: 54.0, flareSec: 55.2, endSec: 60.5,
      headline: ["Medine'de ilk inen sûrelerden biri,", 'vahyin son âyetlerinden birini taşır.', 'Yıllar arayla inen âyetler, tek bir halka.'],
      highlightWords: ['ilk', 'son'],
      verseLabel: '2:281',
      targetRowIdx: 7,
      targetDotOffset: 27,
    },
    climax: {
      startSec: 60.5, revealSec: 61.0, endSec: 67.4,
      ayah: {
        surahNo: 2, ayahNo: 148, refLabel: 'BAKARA 2:148 · TAM MERKEZDE',
        arabicText: 'فَاسْتَبِقُوا الْخَيْرَاتِۜ اَيْنَ مَا تَكُونُوا يَأْتِ بِكُمُ اللّٰهُ جَم۪يعاً',
        turkishText: 'Siz hayır işlerinde yarışın. Nerede olursanız olun sonunda Allah hepinizi bir araya getirir.',
        highlightArabic: ['الْخَيْرَاتِۜ', 'جَم۪يعاً'],
        highlightTurkish: ['hayır', 'işlerinde', 'yarışın.', 'bir', 'araya', 'getirir.'],
      },
    },
    outro: {
      startSec: 67.0, lockSec: 68.15, endSec: 72.0,
      brandLogo: 'assets/branding/rehberim_kuran_logo.png',
      arabicEmblem: 'نُور',
      brandTitle: "REHBERİM KUR'AN",
      brandSubtitle: "KARE KARE KUR'ÂN-I KERÎM",
    },
  },
};

// ============================================================================
// MAIN REMOTION COMPOSITION — SURAH RING / MIRROR ARCHITECTURE ENGINE
// ============================================================================
export const SurahRingMirrorVideo: React.FC<Partial<SurahRingMirrorProps>> = (rawProps) => {
  const frame = Math.max(0, finiteOr(useCurrentFrame(), 0));
  const { fps, width, height } = useVideoConfig();
  const t = frame / Math.max(1, fps);

  const props: SurahRingMirrorProps = {
    ...DEFAULT_SURAH_RING_PROPS,
    ...rawProps,
    sections: Array.isArray(rawProps?.sections) && rawProps.sections.length === 9
      ? rawProps.sections
      : DEFAULT_SURAH_RING_PROPS.sections,
    timeline: {
      ...DEFAULT_SURAH_RING_PROPS.timeline,
      ...(rawProps?.timeline || {}),
    },
  };

  const tl = props.timeline;
  const sections = props.sections;

  const ambientDust = useMemo(() => {
    const rnd = createPrng(0x286b4a11);
    return Array.from({ length: 260 }, () => ({
      x: rnd() * 1080,
      y: rnd() * 1920,
      a: 0.03 + rnd() * 0.075,
      r: 0.8 + rnd() * 1.4,
    }));
  }, []);

  const dissolveVectors = useMemo(() => {
    const rnd = createPrng(0x143b2861);
    return Array.from({ length: 300 }, () => ({
      angle: rnd() * Math.PI * 2,
      rad: 90 + rnd() * 260,
      spin: (rnd() > 0.5 ? 1 : -1) * (1.2 + rnd() * 1.8),
    }));
  }, []);

  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const activeCompIdx = (tl.comparisons || []).findIndex((c) => t >= c.startSec && t < c.endSec);
  const activeComp = activeCompIdx >= 0 ? tl.comparisons[activeCompIdx] : null;

  // Compute Origami Fold factor (0 = flat 9 rows, 1 = folded onto upper twins!)
  const foldUp = smoothstep(tl.foldStart + 0.25, tl.foldPeakStart, t);
  const foldDown = smoothstep(tl.foldPeakEnd, tl.foldEnd - 0.15, t);
  const foldP = easeInOutCubic(clamp(foldUp * (1 - foldDown), 0, 1));

  // Compute Dock transition factor (0 = hero center stage, 1 = docked architectural lower stage)
  const firstCompStart = tl.comparisons?.[0]?.startSec ?? tl.foldEnd;
  const dockP = easeInOutCubic(smoothstep(firstCompStart - 0.55, firstCompStart + 0.45, t));

  const outroP = smoothstep(tl.outro.startSec, tl.outro.lockSec, t);
  const dissolveP = smoothstep(tl.climax.endSec - 0.65, tl.outro.lockSec - 0.1, t);

  // ==========================================================================
  // PROCEDURAL 2D CANVAS: 286 VERSE DOTS, ORIGAMI FOLD, NESTED BRACKETS, FLARES & LOGO HALO
  // ==========================================================================
  useLayoutEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const W = width;
    const H = height;
    const cx = W * 0.5;
    const outroCx = cx;
    const outroCy = 800;

    ctx.save();
    ctx.clearRect(0, 0, W, H);

    // 1. Rehberim Kur'an Özgün Kurumsal Arka Planı (Selçuklu Taçkapı · Karatay Safir & Kehribar)
    const activeTheme: RehberimThemeId = props.themeId || DEFAULT_REHBERIM_THEME;
    drawRehberimBackdrop(ctx, W, H, t, activeTheme, {
      geometryCenterYRatio: 0.49,
      geometryOpacityScale: 1.0,
    });

    // Subtle atmospheric stardust
    for (let i = 0; i < ambientDust.length; i++) {
      const d = ambientDust[i];
      const dx = (d.x + Math.sin(t * 0.16 + i) * 9 + W) % W;
      const dy = (d.y - t * 3.0 + H * 10) % H;
      const fl = 0.65 + 0.35 * Math.sin(t * 1.3 + i * 1.9);
      ctx.fillStyle = `rgba(180, 210, 245, ${(d.a * fl).toFixed(3)})`;
      ctx.fillRect(dx, dy, d.r, d.r);
    }

    // Ring diagram interpolated coordinates (Hero -> Docked Architectural Stage)
    const topY = 640 * (1 - dockP) + 982 * dockP;
    const rowGap = 76 * (1 - dockP) + 54 * dockP;
    const baseLeftX = 248 * (1 - dockP) + 308 * dockP;
    const indentStepX = 56 * (1 - dockP) + 42 * dockP;
    const dotStepX = 7.4 * (1 - dockP) + 6.4 * dockP;

    // Climax softly dims the ring into a translucent ghost
    const climaxDim = smoothstep(tl.climax.startSec - 0.25, tl.climax.startSec + 0.75, t);
    const ringBaseVisibility = (1 - climaxDim * 0.78) * (1 - dissolveP);

    // Helper: get row (xStart, y, color) including Origami Fold transformation!
    const getRowGeom = (rowIdx: number) => {
      const sec = sections[rowIdx];
      const normalY = topY + rowIdx * rowGap;
      const normalX = baseLeftX + sec.indentLevel * indentStepX;
      if (rowIdx > 4 && foldP > 0.001) {
        const twinIdx = 8 - rowIdx; // 5->3 (D'->D), 6->2 (C'->C), 7->1 (B'->B), 8->0 (A'->A)
        const twinY = topY + twinIdx * rowGap;
        const arcOffsetX = Math.sin(foldP * Math.PI) * (rowIdx - 4) * 26;
        return {
          x: normalX + arcOffsetX,
          y: normalY * (1 - foldP) + twinY * foldP,
          count: sec.verseCount,
        };
      }
      return { x: normalX, y: normalY, count: sec.verseCount };
    };

    // Helper: Shockwave Rings
    const drawShockwave = (rx: number, ry: number, impactTime: number, rgb = '236, 208, 138') => {
      if (t < impactTime || t > impactTime + 2.4) return;
      const dt = t - impactTime;
      const p1 = easeOutExpo(dt / 1.9);
      const p2 = easeOutExpo(Math.max(0, dt - 0.14) / 2.1);
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      for (const [p, maxR, lw, baseA] of [
        [p1, 520, 2.2, 0.72],
        [p2, 380, 1.4, 0.50],
      ] as const) {
        if (p <= 0 || p >= 1) continue;
        const rad = 42 + p * maxR;
        const alpha = (1 - p) * (1 - p) * baseA;
        ctx.strokeStyle = `rgba(${rgb}, ${alpha.toFixed(3)})`;
        ctx.lineWidth = lw;
        ctx.beginPath();
        ctx.arc(rx, ry, rad, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.restore();
    };

    // 2. DRAW ALL 9 SECTIONS (286 GLOWING VERSE DOTS)
    const foldFlash =
      t >= tl.foldPeakStart && t <= tl.foldPeakEnd + 0.6
        ? Math.exp(-Math.max(0, t - tl.foldPeakStart) * 2.2) * 0.85 + 0.25 * (1 - foldDown)
        : 0;

    if (t < tl.outro.lockSec + 0.2) {
      let globalDotIdx = 0;

      for (let r = 0; r < sections.length; r++) {
        const sec = sections[r];
        const geom = getRowGeom(r);
        const [cr, cg, cb] = hexToRgb(sec.color);

        // Staggered intro sweep (0.0 -> 2.4s)
        const rowIntro = smoothstep(0.08 + r * 0.14, 0.58 + r * 0.16, t);
        // Color-coding reveal in Beat 2
        const rowColorMix = smoothstep(
          tl.sectionsStart + r * 0.22,
          tl.sectionsStart + 0.65 + r * 0.22,
          t,
        );

        // Emphasis dimming during comparisons, center 143, and 2:281
        let rowEmphasis = 1.0;
        let rowGlowBoost = 0.0;
        if (activeComp) {
          const isTarget = r === activeComp.topIdx || r === activeComp.bottomIdx;
          rowEmphasis = isTarget ? 1.0 : 0.24;
          rowGlowBoost = isTarget ? 0.65 : 0.0;
        } else if (t >= tl.centerAxis.startSec && t < tl.centerAxis.endSec) {
          rowEmphasis = r === 4 ? 1.0 : 0.26;
          rowGlowBoost = r === 4 ? 0.85 : 0.0;
        } else if (t >= tl.revelationSpan.startSec && t < tl.revelationSpan.endSec) {
          rowEmphasis = r === tl.revelationSpan.targetRowIdx ? 1.0 : 0.26;
          rowGlowBoost = r === tl.revelationSpan.targetRowIdx ? 0.55 : 0.0;
        }

        // Fold merge glow on upper twins!
        if (r <= 4 && foldP > 0.72) {
          rowGlowBoost = Math.max(rowGlowBoost, (foldP - 0.72) * 2.6 + foldFlash * 0.55);
        }

        const effectiveAlpha = rowIntro * ringBaseVisibility * rowEmphasis;
        const barWidth = Math.max(12, (geom.count - 1) * dotStepX);

        // Soft elliptical feathered bar aura behind the dots (ZERO rectangular side edges!)
        if (effectiveAlpha > 0.04 && dissolveP < 0.2) {
          ctx.save();
          ctx.globalCompositeOperation = 'lighter';
          const mr = Math.round(168 * (1 - rowColorMix) + cr * rowColorMix);
          const mg = Math.round(202 * (1 - rowColorMix) + cg * rowColorMix);
          const mb = Math.round(238 * (1 - rowColorMix) + cb * rowColorMix);
          const auraH = 14 + rowGlowBoost * 18;
          const auraA = (0.16 + rowGlowBoost * 0.28) * effectiveAlpha;
          const ellRx = Math.max(24, barWidth * 0.5 + 22);
          const ellCx = geom.x + barWidth * 0.5;
          ctx.translate(ellCx, geom.y);
          ctx.scale(1, auraH / ellRx);
          const g = ctx.createRadialGradient(0, 0, 2, 0, 0, ellRx);
          g.addColorStop(0, `rgba(${mr},${mg},${mb},${clamp(auraA, 0, 0.85).toFixed(3)})`);
          g.addColorStop(0.68, `rgba(${mr},${mg},${mb},${clamp(auraA * 0.48, 0, 0.6).toFixed(3)})`);
          g.addColorStop(1, `rgba(${mr},${mg},${mb},0)`);
          ctx.fillStyle = g;
          ctx.beginPath();
          ctx.arc(0, 0, ellRx, 0, Math.PI * 2);
          ctx.fill();
          ctx.restore();
        }

        // Draw each individual verse dot in this section (286 real dots total!)
        const mr = Math.round(186 * (1 - rowColorMix) + cr * rowColorMix);
        const mg = Math.round(212 * (1 - rowColorMix) + cg * rowColorMix);
        const mb = Math.round(244 * (1 - rowColorMix) + cb * rowColorMix);

        for (let d = 0; d < geom.count; d++) {
          const dv = dissolveVectors[globalDotIdx % dissolveVectors.length];
          globalDotIdx++;

          const dotReveal = clamp((rowIntro * geom.count - d) / 3.0, 0, 1);
          if (dotReveal <= 0.01) continue;

          let dx = geom.x + d * dotStepX;
          let dy = geom.y;
          let dotAlpha = (0.85 * dotReveal) * effectiveAlpha;
          let dotR = 2.0 + rowGlowBoost * 0.65;

          // Stardust dissolve swirl into Rehberim Kur'an Logo Finale
          if (dissolveP > 0.001) {
            const dp = easeInOutCubic(dissolveP);
            const sp = dp * dv.spin * 2.2;
            const mx = dx + Math.cos(dv.angle + sp) * dv.rad * Math.sin(dp * Math.PI);
            const my = dy + Math.sin(dv.angle + sp) * dv.rad * Math.sin(dp * Math.PI);
            const pull = smoothstep(0.25, 1.0, dp);
            dx = mx * (1 - pull) + outroCx * pull;
            dy = my * (1 - pull) + outroCy * pull;
            dotAlpha = (1 - smoothstep(0.76, 1.0, dp)) * 0.72;
            dotR = 2.4 + Math.sin(dp * Math.PI) * 1.4;
          }

          if (dotAlpha > 0.01) {
            ctx.fillStyle = `rgba(${mr},${mg},${mb},${clamp(dotAlpha, 0, 1).toFixed(3)})`;
            ctx.beginPath();
            ctx.arc(dx, dy, dotR, 0, Math.PI * 2);
            ctx.fill();
          }
        }

        // Section letter badge (A..E..A') and theme title cleanly rendered on canvas for exact fold tracking!
        const labelFade =
          smoothstep(tl.sectionsStart + r * 0.2, tl.sectionsStart + 0.55 + r * 0.2, t) *
          (1 - climaxDim * 0.85) *
          (1 - dissolveP);
        if (labelFade > 0.01) {
          // Hide duplicate lower letter cleanly right at peak fold overlap
          const foldHide = r > 4 ? 1 - smoothstep(0.62, 0.92, foldP) : 1;
          const letterA = labelFade * foldHide * (activeComp ? (r === activeComp.topIdx || r === activeComp.bottomIdx ? 0.95 : 0.36) : 0.92);
          ctx.save();
          ctx.font = `500 ${Math.round(28 - dockP * 5)}px Georgia, serif`;
          ctx.textAlign = 'right';
          ctx.textBaseline = 'middle';
          ctx.fillStyle = `rgba(${mr},${mg},${mb},${clamp(letterA, 0, 1).toFixed(3)})`;
          ctx.fillText(sec.code, geom.x - 18, geom.y + 1);

          // Section theme title perched above bar during Beat 2 & Beat 3 (fades out cleanly once docked)
          const titleA = labelFade * (1 - dockP) * foldHide * 0.76;
          if (titleA > 0.02) {
            ctx.font = `500 16px Georgia, serif`;
            ctx.textAlign = 'left';
            ctx.fillStyle = `rgba(218, 232, 248, ${titleA.toFixed(3)})`;
            ctx.fillText(sec.title, geom.x, geom.y - 21);
          }
          ctx.restore();
        }
      }

      // Origami Fold Peak Shockwave right on axis E!
      if (t >= tl.foldPeakStart && t <= tl.foldEnd + 1.2) {
        const eGeom = getRowGeom(4);
        drawShockwave(eGeom.x + 35, eGeom.y, tl.foldPeakStart, '236, 208, 138');
      }

      // 3. ARCHITECTURAL NESTED BRACKET LINES (A↔A', B↔B', C↔C', D↔D') WITH TRAVELLING ENERGY PULSE!
      const comps = tl.comparisons || [];
      if (dockP > 0.15 && dissolveP < 0.5) {
        const bracketXCols = [118, 158, 198, 238];
        for (let ci = 0; ci < comps.length; ci++) {
          const c = comps[ci];
          if (t < c.startSec) continue;

          const drawP = easeOutCubic(clamp((t - c.startSec) / 0.85, 0, 1));
          const isCurrent = ci === activeCompIdx;
          const [br, bg, bb] = hexToRgb(c.color);

          const gTop = getRowGeom(c.topIdx);
          const gBot = getRowGeom(c.bottomIdx);
          const bx = bracketXCols[ci % bracketXCols.length];
          const topEndX = gTop.x - 56;
          const botEndX = gBot.x - 56;

          const lineA = (isCurrent ? 0.88 : 0.24) * (1 - climaxDim * 0.75) * (1 - dissolveP);

          // 3-segment polyline: (topEndX, gTop.y) -> (bx, gTop.y) -> (bx, gBot.y) -> (botEndX, gBot.y)
          const seg1 = Math.max(1, topEndX - bx);
          const seg2 = Math.max(1, gBot.y - gTop.y);
          const seg3 = Math.max(1, botEndX - bx);
          const totalLen = seg1 + seg2 + seg3;
          const drawnLen = totalLen * drawP;

          const pointAtLen = (len: number): [number, number] => {
            if (len <= seg1) return [topEndX - len, gTop.y];
            if (len <= seg1 + seg2) return [bx, gTop.y + (len - seg1)];
            return [bx + Math.min(seg3, len - seg1 - seg2), gBot.y];
          };

          ctx.save();
          ctx.strokeStyle = `rgba(${br},${bg},${bb},${lineA.toFixed(3)})`;
          ctx.lineWidth = isCurrent ? 2.2 : 1.3;
          ctx.beginPath();
          ctx.moveTo(topEndX, gTop.y);
          if (drawnLen <= seg1) {
            ctx.lineTo(topEndX - drawnLen, gTop.y);
          } else if (drawnLen <= seg1 + seg2) {
            ctx.lineTo(bx, gTop.y);
            ctx.lineTo(bx, gTop.y + (drawnLen - seg1));
          } else {
            ctx.lineTo(bx, gTop.y);
            ctx.lineTo(bx, gBot.y);
            ctx.lineTo(bx + (drawnLen - seg1 - seg2), gBot.y);
          }
          ctx.stroke();

          // Travelling bright energy orb racing along the active bracket!
          if (isCurrent && drawP > 0.05) {
            const pulseU = drawP < 1 ? drawP : ((t - c.startSec) * 0.48) % 1;
            const [px, py] = pointAtLen(pulseU * totalLen);
            ctx.globalCompositeOperation = 'lighter';
            const pg = ctx.createRadialGradient(px, py, 1, px, py, 24);
            pg.addColorStop(0, 'rgba(255, 252, 238, 0.95)');
            pg.addColorStop(0.4, `rgba(${br},${bg},${bb},0.55)`);
            pg.addColorStop(1, `rgba(${br},${bg},${bb},0)`);
            ctx.fillStyle = pg;
            ctx.beginPath();
            ctx.arc(px, py, 24, 0, Math.PI * 2);
            ctx.fill();
          }
          ctx.restore();
        }
      }

      // 4. BEAT 8: EXACT MIDPOINT 143 SUPERNOVA FLARE ON ROW E (`2:143`)
      if (t >= tl.centerAxis.flareSec - 0.15 && t <= tl.centerAxis.endSec + 0.1) {
        const gE = getRowGeom(4);
        const fx = gE.x + 1.5 * dotStepX; // Ayah 143 is the 2nd dot of E (142..152)
        const fy = gE.y;
        const flIn = smoothstep(tl.centerAxis.flareSec - 0.1, tl.centerAxis.flareSec + 0.45, t);
        const flOut = 1 - smoothstep(tl.centerAxis.endSec - 0.45, tl.centerAxis.endSec, t);
        const flA = flIn * flOut;
        const pulse = 1 + 0.12 * Math.sin(t * 5.2);

        ctx.save();
        ctx.globalCompositeOperation = 'lighter';
        const fg = ctx.createRadialGradient(fx, fy, 1, fx, fy, 64 * pulse);
        fg.addColorStop(0, `rgba(255, 255, 255, ${(1.0 * flA).toFixed(3)})`);
        fg.addColorStop(0.28, `rgba(233, 201, 123, ${(0.72 * flA).toFixed(3)})`);
        fg.addColorStop(1, 'rgba(233, 201, 123, 0)');
        ctx.fillStyle = fg;
        ctx.beginPath();
        ctx.arc(fx, fy, 64 * pulse, 0, Math.PI * 2);
        ctx.fill();

        // Crisp `143` label directly above the supernova dot!
        ctx.font = '600 24px Georgia, serif';
        ctx.textAlign = 'center';
        ctx.fillStyle = `rgba(255, 244, 210, ${flA.toFixed(3)})`;
        ctx.fillText(String(tl.centerAxis.verseNumber || 143), fx, fy - 24);
        ctx.restore();

        drawShockwave(fx, fy, tl.centerAxis.flareSec, '255, 242, 200');
      }

      // 5. BEAT 9: REVELATION SPAN FLARE (`2:281` ON ROW B')
      if (t >= tl.revelationSpan.flareSec - 0.15 && t <= tl.revelationSpan.endSec + 0.1) {
        const rowIdx = clamp(tl.revelationSpan.targetRowIdx, 0, 8);
        const gRow = getRowGeom(rowIdx);
        const dotOff = clamp(tl.revelationSpan.targetDotOffset, 0, gRow.count - 1);
        const fx = gRow.x + dotOff * dotStepX;
        const fy = gRow.y;
        const flIn = smoothstep(tl.revelationSpan.flareSec - 0.1, tl.revelationSpan.flareSec + 0.45, t);
        const flOut = 1 - smoothstep(tl.revelationSpan.endSec - 0.45, tl.revelationSpan.endSec, t);
        const flA = flIn * flOut;
        const pulse = 1 + 0.12 * Math.sin(t * 4.8);

        ctx.save();
        ctx.globalCompositeOperation = 'lighter';
        const fg = ctx.createRadialGradient(fx, fy, 1, fx, fy, 56 * pulse);
        fg.addColorStop(0, `rgba(255, 255, 255, ${(1.0 * flA).toFixed(3)})`);
        fg.addColorStop(0.32, `rgba(110, 175, 248, ${(0.72 * flA).toFixed(3)})`);
        fg.addColorStop(1, 'rgba(110, 175, 248, 0)');
        ctx.fillStyle = fg;
        ctx.beginPath();
        ctx.arc(fx, fy, 56 * pulse, 0, Math.PI * 2);
        ctx.fill();

        ctx.font = '600 22px Georgia, serif';
        ctx.textAlign = 'center';
        ctx.fillStyle = `rgba(220, 238, 255, ${flA.toFixed(3)})`;
        ctx.fillText(tl.revelationSpan.verseLabel || '2:281', fx, fy - 24);
        ctx.restore();

        drawShockwave(fx, fy, tl.revelationSpan.flareSec, '149, 196, 247');
      }
    }

    // 6. BEAT 11: PERMANENT OFFICIAL REHBERİM KUR'AN LOGO HALO & CELESTIAL RINGS
    if (outroP > 0.005) {
      const op = easeOutCubic(outroP);
      const lockDt = Math.max(0, t - tl.outro.lockSec);
      const breathe = 1 + 0.016 * Math.sin(lockDt * 2.2);
      const scale = (0.74 + 0.26 * op) * breathe;
      const rot = (1 - op) * 0.42 + lockDt * 0.04;

      ctx.save();
      ctx.globalCompositeOperation = 'lighter';

      const ringA = smoothstep(0.15, 0.95, op) * 0.24;
      ctx.strokeStyle = `rgba(182, 212, 248, ${ringA.toFixed(3)})`;
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.arc(outroCx, outroCy, 250 * (0.88 + 0.12 * op), 0, Math.PI * 2);
      ctx.stroke();
      ctx.strokeStyle = `rgba(182, 212, 248, ${(ringA * 0.65).toFixed(3)})`;
      ctx.beginPath();
      ctx.arc(outroCx, outroCy, 430 * (0.85 + 0.15 * op), 0, Math.PI * 2);
      ctx.stroke();

      const halo = ctx.createRadialGradient(outroCx, outroCy, 16, outroCx, outroCy, 280 * scale);
      halo.addColorStop(0, `rgba(255, 234, 174, ${(0.38 * op).toFixed(3)})`);
      halo.addColorStop(0.52, `rgba(222, 162, 92, ${(0.18 * op).toFixed(3)})`);
      halo.addColorStop(1, 'rgba(233, 201, 123, 0)');
      ctx.fillStyle = halo;
      ctx.beginPath();
      ctx.arc(outroCx, outroCy, 280 * scale, 0, Math.PI * 2);
      ctx.fill();

      // Whisper-fine rotating 8-pointed Rub el Hizb celestial frame behind logo
      const drawFrameSquare = (ang: number, side: number) => {
        ctx.save();
        ctx.translate(outroCx, outroCy);
        ctx.rotate(ang);
        ctx.strokeStyle = `rgba(233, 201, 123, ${(0.18 * op).toFixed(3)})`;
        ctx.lineWidth = 1.4;
        ctx.strokeRect(-side * 0.5, -side * 0.5, side, side);
        ctx.restore();
      };
      drawFrameSquare(rot, 310 * scale);
      drawFrameSquare(rot + Math.PI * 0.25, 310 * scale);
      ctx.restore();

      drawShockwave(outroCx, outroCy, tl.outro.lockSec, '236, 208, 138');
    }

    // Gentle framing vignette (minimal 0.06 for Yön C vivid sapphire-amber!)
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
    sections,
    ambientDust,
    dissolveVectors,
    tl,
    activeComp,
    activeCompIdx,
    foldP,
    foldDown,
    dockP,
    outroP,
    dissolveP,
    props.themeId,
  ]);

  // ==========================================================================
  // TYPOGRAPHY ENVELOPES
  // ==========================================================================
  const hookAlpha =
    smoothstep(tl.hookStart + 0.15, tl.hookStart + 0.8, t) *
    (1 - smoothstep(tl.hookEnd - 0.35, tl.hookEnd + 0.05, t));

  const sectionsAlpha =
    smoothstep(tl.sectionsStart - 0.05, tl.sectionsStart + 0.55, t) *
    (1 - smoothstep(tl.sectionsEnd - 0.35, tl.sectionsEnd + 0.05, t));

  const foldTitleAlpha =
    smoothstep(tl.foldStart - 0.05, tl.foldStart + 0.5, t) *
    (1 - smoothstep(tl.foldEnd - 0.35, tl.foldEnd + 0.05, t));

  const footnoteAlpha =
    smoothstep(tl.sectionsStart + 0.6, tl.sectionsStart + 1.4, t) *
    (1 - smoothstep(tl.foldEnd - 0.4, tl.foldEnd + 0.1, t));

  const compAlpha = activeComp
    ? smoothstep(activeComp.startSec, activeComp.startSec + 0.5, t) *
      (1 - smoothstep(activeComp.endSec - 0.4, activeComp.endSec, t))
    : 0;
  const compTopReveal = activeComp ? clamp((t - activeComp.startSec) / 1.15, 0, 1) : 0;
  const compBridgeAlpha = activeComp
    ? smoothstep(activeComp.bridgeSec - 0.15, activeComp.bridgeSec + 0.45, t) *
      (1 - smoothstep(activeComp.endSec - 0.4, activeComp.endSec, t))
    : 0;
  const compBottomReveal = activeComp ? clamp((t - (activeComp.bridgeSec - 0.2)) / 1.2, 0, 1) : 0;

  const centerAlpha =
    smoothstep(tl.centerAxis.startSec, tl.centerAxis.startSec + 0.55, t) *
    (1 - smoothstep(tl.centerAxis.endSec - 0.4, tl.centerAxis.endSec, t));
  const centerProofAlpha =
    smoothstep(tl.centerAxis.proofRevealSec, tl.centerAxis.proofRevealSec + 0.6, t) *
    (1 - smoothstep(tl.centerAxis.endSec - 0.4, tl.centerAxis.endSec, t));
  const centerProofP = clamp((t - tl.centerAxis.proofRevealSec) / 1.35, 0, 1);

  const revAlpha =
    smoothstep(tl.revelationSpan.startSec, tl.revelationSpan.startSec + 0.6, t) *
    (1 - smoothstep(tl.revelationSpan.endSec - 0.4, tl.revelationSpan.endSec, t));

  const climaxAlpha =
    smoothstep(tl.climax.revealSec, tl.climax.revealSec + 0.7, t) *
    (1 - smoothstep(tl.climax.endSec - 0.45, tl.climax.endSec + 0.1, t));
  const climaxRevealP = clamp((t - tl.climax.revealSec) / 2.2, 0, 1);

  const outroTextAlpha = smoothstep(tl.outro.lockSec - 0.15, tl.outro.lockSec + 0.65, t);
  const outroFadeEnd = 1 - smoothstep(tl.outro.endSec - 0.4, tl.outro.endSec, t);

  const audioSrc = resolveAssetSrc(props.audioFile);

  const renderHeroHeadline = (lines: string[], highlight?: string, alpha = 1) => {
    if (alpha <= 0.01) return null;
    return (
      <div
        style={{
          position: 'absolute',
          top: 360,
          left: 76,
          right: 76,
          textAlign: 'center',
          opacity: alpha,
          transform: `translateY(${(1 - alpha) * 12}px)`,
        }}
      >
        {lines.map((line, i) => {
          const hl = highlight || '';
          const parts = hl && line.includes(hl) ? line.split(hl) : [line];
          return (
            <div
              key={i}
              style={{
                fontFamily: EDITORIAL_SERIF,
                fontSize: 58,
                fontWeight: 300,
                lineHeight: 1.28,
                fontVariantNumeric: 'lining-nums',
                fontFeatureSettings: '"lnum" 1',
                color: TEXT_WHITE,
                textShadow: '0 6px 26px rgba(0,0,0,0.55)',
              }}
            >
              {parts.length > 1 ? (
                <>
                  {parts[0]}
                  <span style={{ color: GOLD_PRIMARY, fontWeight: 500, textShadow: `0 0 26px ${GOLD_GLOW}` }}>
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
    );
  };

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#050C18',
        width,
        height,
        overflow: 'hidden',
        fontFamily: EDITORIAL_SERIF,
      }}
    >
      {audioSrc ? <Audio src={audioSrc} volume={1} /> : null}

      {/* LAYER 1: 286-DOT RING DIAGRAM, ORIGAMI FOLD, NESTED BRACKETS & FLARES */}
      <canvas
        ref={canvasRef}
        width={width}
        height={height}
        style={{ position: 'absolute', inset: 0, width, height }}
      />

      {/* LAYER 2: BEATS 1–3 EDITORIAL HEADLINES + ACADEMIC FOOTNOTE */}
      {renderHeroHeadline(props.hookLines, props.hookHighlight, hookAlpha)}
      {renderHeroHeadline(props.sectionsHeadline, props.sectionsHighlight, sectionsAlpha)}
      {renderHeroHeadline(props.foldHeadline, props.foldHighlight, foldTitleAlpha)}

      {footnoteAlpha > 0.01 && props.academicFootnote ? (
        <div
          style={{
            position: 'absolute',
            top: 1320,
            left: 72,
            right: 72,
            textAlign: 'center',
            opacity: footnoteAlpha * 0.65,
            fontSize: 17,
            fontWeight: 500,
            letterSpacing: '0.18em',
            fontVariantNumeric: 'lining-nums',
            fontFeatureSettings: '"lnum" 1',
            color: TEXT_MUTED,
          }}
        >
          {props.academicFootnote}
        </div>
      ) : null}

      {/* LAYER 3: BEATS 4–7 STACKED TWIN AYAH COMPARISONS (A↔A', B↔B', C↔C', D↔D') */}
      {activeComp && compAlpha > 0.01 ? (
        <div
          style={{
            position: 'absolute',
            top: 238,
            left: 68,
            right: 68,
            textAlign: 'center',
            opacity: compAlpha,
          }}
        >
          {/* TOP TWIN AYAH */}
          <div
            style={{
              fontSize: 19,
              fontWeight: 500,
              letterSpacing: '0.26em',
              fontVariantNumeric: 'lining-nums',
              fontFeatureSettings: '"lnum" 1',
              color: activeComp.color,
              marginBottom: 14,
            }}
          >
            {activeComp.topLabel}
          </div>
          <div
            dir="rtl"
            style={{
              fontFamily: ZAKIRUN_ARABIC_FONT,
              fontSize: 54,
              lineHeight: 1.72,
              color: TEXT_WHITE,
              marginBottom: 12,
            }}
          >
            {renderHighlightedText(
              activeComp.topAyah.arabicText,
              activeComp.topAyah.highlightArabic,
              activeComp.color,
              compTopReveal,
              true,
            )}
          </div>
          <div
            style={{
              fontSize: 33,
              fontWeight: 400,
              lineHeight: 1.4,
              color: 'rgba(236, 242, 252, 0.92)',
              marginBottom: 26,
            }}
          >
            {renderHighlightedText(
              activeComp.topAyah.turkishText,
              activeComp.topAyah.highlightTurkish,
              activeComp.color,
              compTopReveal,
              false,
            )}
          </div>

          {/* SHARED WORD / ARABIC ROOT BRIDGE BADGE */}
          <div
            style={{
              opacity: compBridgeAlpha,
              transform: `scale(${0.92 + 0.08 * compBridgeAlpha})`,
              margin: '6px auto 26px',
              padding: '8px 22px',
              display: 'inline-block',
              borderTop: `1px solid ${activeComp.color}66`,
              borderBottom: `1px solid ${activeComp.color}66`,
              fontSize: 18,
              fontWeight: 600,
              letterSpacing: '0.22em',
              color: activeComp.color,
              textShadow: `0 0 18px ${activeComp.color}55`,
            }}
          >
            {activeComp.bridgeBadge}
          </div>

          {/* BOTTOM TWIN AYAH */}
          <div style={{ opacity: compBridgeAlpha }}>
            <div
              style={{
                fontSize: 19,
                fontWeight: 500,
                letterSpacing: '0.26em',
                fontVariantNumeric: 'lining-nums',
                fontFeatureSettings: '"lnum" 1',
                color: activeComp.color,
                marginBottom: 14,
              }}
            >
              {activeComp.bottomLabel}
            </div>
            <div
              dir="rtl"
              style={{
                fontFamily: ZAKIRUN_ARABIC_FONT,
                fontSize: 50,
                lineHeight: 1.72,
                color: TEXT_WHITE,
                marginBottom: 12,
              }}
            >
              {renderHighlightedText(
                activeComp.bottomAyah.arabicText,
                activeComp.bottomAyah.highlightArabic,
                activeComp.color,
                compBottomReveal,
                true,
              )}
            </div>
            <div
              style={{
                fontSize: 33,
                fontWeight: 400,
                lineHeight: 1.4,
                color: 'rgba(236, 242, 252, 0.92)',
              }}
            >
              {renderHighlightedText(
                activeComp.bottomAyah.turkishText,
                activeComp.bottomAyah.highlightTurkish,
                activeComp.color,
                compBottomReveal,
                false,
              )}
            </div>
          </div>
        </div>
      ) : null}

      {/* LAYER 4: BEAT 8 — EXACT CENTERPIECE (BAKARA 2:143 · وَسَطاً) */}
      {centerAlpha > 0.01 ? (
        <div
          style={{
            position: 'absolute',
            top: 280,
            left: 72,
            right: 72,
            textAlign: 'center',
            opacity: centerAlpha,
          }}
        >
          {tl.centerAxis.headline.map((line, i) => (
            <div
              key={i}
              style={{
                fontFamily: EDITORIAL_SERIF,
                fontSize: 44,
                fontWeight: 300,
                lineHeight: 1.35,
                fontVariantNumeric: 'lining-nums',
                fontFeatureSettings: '"lnum" 1',
                color: TEXT_WHITE,
              }}
            >
              {renderHighlightedText(
                line,
                [tl.centerAxis.headlineHighlight || '143.', tl.centerAxis.headlineHighlightWord || '“orta”'],
                GOLD_PRIMARY,
                1,
                false,
              )}
            </div>
          ))}

          {centerProofAlpha > 0.01 ? (
            <div style={{ marginTop: 48, opacity: centerProofAlpha }}>
              <div
                dir="rtl"
                style={{
                  fontFamily: ZAKIRUN_ARABIC_FONT,
                  fontSize: 64,
                  lineHeight: 1.8,
                  color: TEXT_WHITE,
                  marginBottom: 18,
                }}
              >
                {renderHighlightedText(
                  tl.centerAxis.ayah.arabicText,
                  tl.centerAxis.ayah.highlightArabic,
                  GOLD_PRIMARY,
                  centerProofP,
                  true,
                )}
              </div>
              <div
                style={{
                  fontSize: 38,
                  fontWeight: 400,
                  lineHeight: 1.45,
                  color: 'rgba(236, 242, 252, 0.94)',
                  marginBottom: 18,
                }}
              >
                {renderHighlightedText(
                  tl.centerAxis.ayah.turkishText,
                  tl.centerAxis.ayah.highlightTurkish,
                  GOLD_PRIMARY,
                  centerProofP,
                  false,
                )}
              </div>
              <div
                style={{
                  fontSize: 20,
                  fontWeight: 500,
                  letterSpacing: '0.28em',
                  fontVariantNumeric: 'lining-nums',
                  fontFeatureSettings: '"lnum" 1',
                  color: TEXT_MUTED,
                }}
              >
                {tl.centerAxis.ayah.refLabel || 'BAKARA 2:143'}
              </div>
            </div>
          ) : null}
        </div>
      ) : null}

      {/* LAYER 5: BEAT 9 — REVELATION TIMESPAN REFLECTION (2:281) */}
      {revAlpha > 0.01 ? (
        <div
          style={{
            position: 'absolute',
            top: 390,
            left: 74,
            right: 74,
            textAlign: 'center',
            opacity: revAlpha,
          }}
        >
          {tl.revelationSpan.headline.map((line, i) => (
            <div
              key={i}
              style={{
                fontFamily: EDITORIAL_SERIF,
                fontSize: 48,
                fontWeight: 300,
                lineHeight: 1.38,
                color: TEXT_WHITE,
                textShadow: '0 6px 24px rgba(0,0,0,0.55)',
              }}
            >
              {renderHighlightedText(line, tl.revelationSpan.highlightWords || ['ilk', 'son'], '#6EAFF8', 1, false)}
            </div>
          ))}
        </div>
      ) : null}

      {/* LAYER 6: BEAT 10 — CENTERPIECE CLIMAX (BAKARA 2:148 + AYET END ROSETTE) */}
      {climaxAlpha > 0.01 ? (
        <div
          style={{
            position: 'absolute',
            top: 430,
            left: 72,
            right: 72,
            textAlign: 'center',
            opacity: climaxAlpha,
          }}
        >
          <div
            dir="rtl"
            style={{
              fontFamily: ZAKIRUN_ARABIC_FONT,
              fontSize: 58,
              lineHeight: 1.88,
              color: TEXT_WHITE,
              marginBottom: 24,
            }}
          >
            {renderHighlightedText(
              tl.climax.ayah.arabicText,
              tl.climax.ayah.highlightArabic,
              GOLD_PRIMARY,
              climaxRevealP,
              true,
            )}
            <span
              style={{
                display: 'inline-flex',
                marginRight: 10,
                opacity: clamp((climaxRevealP - 0.72) / 0.28, 0, 1),
              }}
            >
              <AyetEndRosette
                ayahNo={tl.climax.ayah.ayahNo}
                size={52}
                color={GOLD_PRIMARY}
                numberColor={GOLD_BRIGHT}
                glowColor={GOLD_GLOW}
              />
            </span>
          </div>
          <div
            style={{
              fontSize: 37,
              fontWeight: 400,
              lineHeight: 1.48,
              color: 'rgba(236, 242, 252, 0.94)',
              marginBottom: 24,
            }}
          >
            {renderHighlightedText(
              tl.climax.ayah.turkishText,
              tl.climax.ayah.highlightTurkish,
              GOLD_PRIMARY,
              climaxRevealP,
              false,
            )}
          </div>
          <div
            style={{
              fontSize: 20,
              fontWeight: 500,
              letterSpacing: '0.28em',
              fontVariantNumeric: 'lining-nums',
              fontFeatureSettings: '"lnum" 1',
              color: TEXT_MUTED,
            }}
          >
            {tl.climax.ayah.refLabel || 'BAKARA 2:148 · TAM MERKEZDE'}
          </div>
        </div>
      ) : null}

      {/* LAYER 7: BEAT 11 — PERMANENT OFFICIAL REHBERİM KUR'AN LOGO FINALE */}
      {outroTextAlpha > 0.01 ? (
        <>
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
              src={resolveAssetSrc(tl.outro.brandLogo || 'assets/branding/rehberim_kuran_logo.png')}
              style={{
                width: 420,
                height: 420,
                objectFit: 'contain',
                filter:
                  'drop-shadow(0 0 34px rgba(233, 201, 123, 0.42)) drop-shadow(0 18px 42px rgba(0, 0, 0, 0.68))',
              }}
            />
          </div>
          <div
            style={{
              position: 'absolute',
              top: 1052,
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
                fontSize: 42,
                fontWeight: 400,
                letterSpacing: '0.24em',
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
