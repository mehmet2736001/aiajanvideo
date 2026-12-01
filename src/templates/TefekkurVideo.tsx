import React, { useMemo, useRef, useEffect } from "react";
import {
  AbsoluteFill,
  Audio,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CanvasSceneContext } from "./animations/mathUtils";
import {
  computeThreeLayerParallaxCamera,
  computeSceneTransition,
} from "./animations/cameraAndTransitions";
import { renderParticleAtmosphere } from "./animations/particleEngines";
import { renderExtraBackground } from "./animations/backgroundEngines";
import { drawCinemaContinuityOverlay, renderModularCinemaWorld } from "./animations/cinema";
import { renderExtraVisualAnimation } from "./animations/visualMotionEngines";
import {
  formatSacredQuoteHeaders,
  renderExtraTextEngine,
} from "./animations/textMotionEngines";
import { ZAKIRUN_ARABIC_FONT } from "../fonts";
import { AyetEndRosette } from "../components/AyetEndRosette";

export interface WordTiming {
  w: string;
  s: number;
  e: number;
  c?: number;
}

export interface SceneSpec {
  sceneIndex: number;
  startSec?: number;
  endSec?: number;
  env: string;
  backgroundId?: string;
  backgroundName?: string;
  backgroundCategory?: string;
  backgroundParams?: Record<string, unknown>;
  animationId?: string;
  animationName?: string;
  animationCategory?: string;
  animationParams?: Record<string, unknown>;
  textSkillId?: string;
  textEngine?: string;
  textSkillName?: string;
  textCategory?: string;
  textZone?: string;
  textParams?: Record<string, unknown>;
  subtitleBar?: boolean;
  transition?: string;
  skyMode?: string;
  worldMode?: string;
  illustrationMode?: string;
  skillId?: string;
  skillCategory?: string;
  skillName?: string;
  layoutMode?: string;
  windowVariant?: string;
  typewriterVariant?: string;
  capcutVariant?: string;
  infographicVariant?: string;
  visualProp?: string;
  fxMode?: string;
  powerWords?: string[];
  palette: [string, string, string, string, string];
  seed: number;
  symmetry?: number;
  ringCount?: number;
  particleMode?: string;
  cameraMode?: string;
  sceneCaption?: string;
  sfxFile?: string;
  arabicText?: string;
  arabicWords?: {
    arapca: string;
    turkce: string;
    okunus?: string;
    kok?: string;
    kokKelime?: string;
    tur?: string;
    tajweed?: string;
  }[];
  surahName?: string;
  surahTitle?: string;
  ayahNo?: number;
  surahNo?: number;
  ayetId?: string;
  mushafPage?: number;
  juzNo?: number;
  verseSourceEngine?: string;
  mealler?: Record<string, string>;
  primaryMealKey?: string;
  primaryMealSource?: string;
  primaryMeal?: string;
  tursoMealDiyanet?: string;
  tursoMealElmalili?: string;
  tefsirSummary?: string;
  tefsirSource?: string;
  suggestedBg?: string;
  quranPlaces?: Array<{ id?: number; name?: string }>;
  isQuote: boolean;
  quoteType: "verse" | "hadith" | "hikmet" | null;
  quoteSource: string;
  quoteBadge: string;
  wordCount?: number;
  wordStartIdx?: number;
  wordEndIdx?: number;
  narrationStyleId?: string;
  narrationStyleName?: string;
  editorRole?: string;
  editorDecision?: string;
  actId?: string;
  actLabel?: string;
  shotScale?: string;
  shotScaleLabel?: string;
  colorTempTarget?: number;
  dramaticPauseBefore?: boolean;
  pauseDurationSec?: number;
  disableFloatingAnim?: boolean;
  viralHook?: { enabled?: boolean; windowSec?: number[]; hookType?: string } | null;
  rhythmEpoch?: number;
  visualRhythmChange?: boolean;
  reelsSafeZone?: { topPx: number; bottomPx: number; leftPx: number; rightPx: number };
  katalogSfxLayers?: Record<string, unknown>;
  katalogMatchInfo?: Record<string, unknown>;
  storyboard?: {
    sceneIndex?: number;
    actId: string;
    actLabel: string;
    shotScale: string;
    shotScaleLabel?: string;
    cameraDirective: {
      zoomStart: number;
      zoomEnd: number;
      panBiasX: number;
      panBiasY: number;
      parallaxScale?: number;
      depthParallax?: number;
      motionEnergy: number;
    };
    colorTempTarget: number;
    dramaticPauseBefore: boolean;
    pauseDurationSec?: number;
    continuityNote: string;
  };
}

export const REELS_SAFE_ZONE = {
  topPx: 180,
  bottomPx: 300,
  leftPx: 68,
  rightPx: 116,
} as const;

const resolveAyahNumber = (ayahNo?: number, quoteSource?: string): number => {
  if (typeof ayahNo === "number" && Number.isFinite(ayahNo) && ayahNo > 0) {
    return Math.floor(ayahNo);
  }
  const src = quoteSource || "";
  const raw = src.match(/:\s*(\d+)/)?.[1] ?? src.match(/(\d+)(?!.*\d)/)?.[1];
  const parsed = raw ? Number(raw) : 1;
  return Number.isFinite(parsed) && parsed > 0 ? Math.floor(parsed) : 1;
};

export interface TefekkurProps {
  slug: string;
  title: string;
  words: WordTiming[];
  audioDurationSec: number;
  audioFile?: string;
  enableSfx?: boolean;
  ambientMusicFile?: string;
  cinemaSfxBedFile?: string;
  audioMix?: {
    voiceGain?: number;
    ambientGain?: number;
    sfxGain?: number;
  };
  animationStyle?: string;
  narrationStyle?: string;
  narrationStyleName?: string;
  preferredMeal?: string;
  voiceName?: string;
  voiceId?: string;
  voiceTitle?: string;
  /** @deprecated Hanefî Fıkhı kalıcı kilidi: bu şablon figür katmanı içermez ve her zaman yok sayılır. */
  useCharacter?: boolean;
  /** @deprecated Hanefî Fıkhı kalıcı kilidi: bu şablon görsel portre yüklemez. */
  characterImageUrl?: string | null;
  katalogSummary?: {
    engine?: string;
    totalScenes?: number;
    katalogMatchedScenes?: number;
    uniqueRendererFamilies?: string[];
    suppressedFloatingAnimScenes?: number;
    resolvedSfxCount?: number;
    uniqueSfxIdsCount?: number;
    nonMelodicLocked?: boolean;
    hanefiCompliant?: boolean;
    complianceViolations?: string[];
    voiceLock?: string;
    rulesApplied?: string[];
  };
  masterSfxMeta?: {
    mode?: string;
    nonMelodicVerified?: boolean;
    maxSimultaneousLayers?: number;
    measuredSpeechDuckingDb?: number | null;
    peakDbfs?: number;
    ceilingDbfs?: number;
    silenceWindowsCount?: number;
    bedSegmentsCount?: number;
    gecisCuesPlaced?: number;
    vurguCuesPlaced?: number;
    narratorUntouched?: boolean;
    voiceLock?: string;
  };
  sceneSpecs?: SceneSpec[];
}

interface SceneChunk {
  index: number;
  words: WordTiming[];
  text: string;
  startSec: number;
  endSec: number;
  startFrame: number;
  durationFrames: number;
}

function prng(seed: number): () => number {
  let s = (seed >>> 0) || 123456789;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

const DEFAULT_PALETTE_5: readonly [string, string, string, string, string] = [
  "#070b19",
  "#111c38",
  "#1e293b",
  "#f59e0b",
  "#38bdf8",
];

function clampFinite(value: unknown, fallback: number, min: number, max: number): number {
  const n = typeof value === "number" ? value : Number(value);
  if (!Number.isFinite(n)) return fallback;
  return Math.max(min, Math.min(max, n));
}

function resolveScenePalette(
  palette?: readonly string[]
): readonly [string, string, string, string, string] {
  if (!Array.isArray(palette) || palette.length < 5) {
    return DEFAULT_PALETTE_5;
  }
  return [
    palette[0] || DEFAULT_PALETTE_5[0],
    palette[1] || DEFAULT_PALETTE_5[1],
    palette[2] || DEFAULT_PALETTE_5[2],
    palette[3] || DEFAULT_PALETTE_5[3],
    palette[4] || DEFAULT_PALETTE_5[4],
  ];
}

export const HANEFI_NON_FIGURATIVE_LOCK = true as const;

export function sanitizeWordTimings(rawWords: unknown): WordTiming[] {
  if (!Array.isArray(rawWords)) return [];
  const out: WordTiming[] = [];
  for (const item of rawWords) {
    if (!item || typeof item !== "object") continue;
    const rec = item as Partial<WordTiming>;
    const rawS = Number(rec.s);
    const rawE = Number(rec.e);
    if (!Number.isFinite(rawS) || !Number.isFinite(rawE)) continue;
    const safeS = Math.max(0, rawS);
    const safeE = Math.max(safeS, rawE);
    const entry: WordTiming = {
      w: typeof rec.w === "string" ? rec.w : String(rec.w ?? ""),
      s: safeS,
      e: safeE,
    };
    if (typeof rec.c === "number" && Number.isFinite(rec.c)) {
      entry.c = rec.c;
    }
    out.push(entry);
  }
  return out;
}

export function resolveSafeStaticAudioPath(rawPath: unknown): string | null {
  if (typeof rawPath !== "string") return null;
  const trimmed = rawPath.trim();
  if (!trimmed) return null;
  if (/^(null|undefined|none)$/i.test(trimmed)) return null;
  if (trimmed.includes("..") || trimmed.includes("\\")) return null;
  if (/^[a-zA-Z]+:/.test(trimmed)) return null;
  const normalized = trimmed.replace(/^\/+/, "").replace(/^public\//i, "");
  return normalized.length > 0 ? normalized : null;
}

export function computeDurationFrames(props: TefekkurProps, fps = 30): number {
  const safeFps = clampFinite(fps, 30, 1, 120);
  const words = sanitizeWordTimings(props?.words);
  const rawLastEnd =
    words.length > 0 ? Number(words[words.length - 1]?.e) : 0;
  const lastWordEnd = Number.isFinite(rawLastEnd) && rawLastEnd > 0 ? rawLastEnd : 0;
  const baseDur = clampFinite(props?.audioDurationSec, 10, 0.5, 3600);
  const sec = Math.max(baseDur, lastWordEnd + 0.8);
  return Math.max(90, Math.ceil(sec * safeFps));
}

export function buildScenes(
  words: WordTiming[],
  fps: number,
  totalSec: number,
  sceneSpecs: SceneSpec[] = []
): SceneChunk[] {
  const safeFps = clampFinite(fps, 30, 1, 120);
  const safeTotalSec = clampFinite(totalSec, 10, 0.5, 3600);
  const totalFrames = Math.max(60, Math.ceil(safeTotalSec * safeFps));
  const safeWords = sanitizeWordTimings(words);
  const safeSpecs = Array.isArray(sceneSpecs)
    ? sceneSpecs.filter((x): x is SceneSpec => Boolean(x && typeof x === "object"))
    : [];

  if (
    safeSpecs.length > 0 &&
    typeof safeSpecs[0]?.startSec === "number" &&
    Number.isFinite(safeSpecs[0].startSec) &&
    typeof safeSpecs[0]?.endSec === "number" &&
    Number.isFinite(safeSpecs[0].endSec)
  ) {
    const minFrames = Math.max(1, Math.min(15, Math.floor(totalFrames / Math.max(1, safeSpecs.length))));
    let cursor = 0;
    return safeSpecs.map((sp, i) => {
      const sSec = clampFinite(sp.startSec, i * 4, 0, safeTotalSec);
      const eSec = clampFinite(sp.endSec, Math.max(sSec + 0.05, (i + 1) * 4), sSec, safeTotalSec * 2);
      const isLast = i === safeSpecs.length - 1;
      const curStart = i === 0 ? -Infinity : sSec;
      const nextStart = isLast ? Infinity : clampFinite(safeSpecs[i + 1]?.startSec, eSec, sSec, safeTotalSec * 2);
      const ws = safeWords.filter((w) => {
        const mid = (w.s + w.e) * 0.5;
        return mid >= curStart && mid < nextStart;
      });
      const maxEndForRemaining = Math.max(cursor + minFrames, totalFrames - (safeSpecs.length - 1 - i) * minFrames);
      const endFrame = isLast
        ? Math.max(cursor + 1, totalFrames)
        : Math.min(
            maxEndForRemaining,
            Math.max(cursor + minFrames, Math.round(eSec * safeFps))
          );
      const chunk: SceneChunk = {
        index: i,
        words: ws,
        text: ws.map((x) => x.w).join(" "),
        startSec: sSec,
        endSec: eSec,
        startFrame: cursor,
        durationFrames: Math.max(1, endFrame - cursor),
      };
      cursor = endFrame;
      return chunk;
    });
  }

  if (safeWords.length === 0) {
    return [
      {
        index: 0,
        words: [],
        text: "",
        startSec: 0,
        endSec: safeTotalSec,
        startFrame: 0,
        durationFrames: totalFrames,
      },
    ];
  }

  const groups = new Map<number, WordTiming[]>();
  safeWords.forEach((w, idx) => {
    const g = typeof w.c === "number" && Number.isFinite(w.c) ? w.c : Math.floor(idx / 8);
    if (!groups.has(g)) groups.set(g, []);
    groups.get(g)!.push(w);
  });

  const keys = Array.from(groups.keys()).sort((a, b) => a - b);
  const rawScenes: SceneChunk[] = keys.map((k, i) => {
    const ws = groups.get(k)!;
    const startSec = i === 0 ? 0 : ws[0].s;
    const nextGroup = i < keys.length - 1 ? groups.get(keys[i + 1])! : null;
    const endSec = nextGroup
      ? Math.max(ws[ws.length - 1].e, nextGroup[0].s)
      : Math.max(safeTotalSec, ws[ws.length - 1].e + 0.5);
    return {
      index: i,
      words: ws,
      text: ws.map((x) => x.w).join(" "),
      startSec,
      endSec,
      startFrame: 0,
      durationFrames: 30,
    };
  });

  const minRawFrames = Math.max(1, Math.min(15, Math.floor(totalFrames / Math.max(1, rawScenes.length))));
  let cursor = 0;
  for (let i = 0; i < rawScenes.length; i++) {
    const isLast = i === rawScenes.length - 1;
    const maxEnd = Math.max(cursor + minRawFrames, totalFrames - (rawScenes.length - 1 - i) * minRawFrames);
    const endFrame = isLast
      ? Math.max(cursor + 1, totalFrames)
      : Math.min(
          maxEnd,
          Math.max(cursor + minRawFrames, Math.round(rawScenes[i].endSec * safeFps))
        );
    rawScenes[i].startFrame = cursor;
    rawScenes[i].durationFrames = Math.max(1, endFrame - cursor);
    cursor = endFrame;
  }

  return rawScenes;
}

// ============================================================================
// 1. GÖRSEL SKILLS KATMANI: 30 ARKAPLAN MOTORU + 30 GÖRSEL ANİMASYON MOTORU
// ============================================================================
const SceneVisualCanvas2D: React.FC<{
  spec: SceneSpec;
  sceneProgress: number;
  globalSec: number;
  isSpeaking: boolean;
  prevPalette?: readonly string[];
  nextPalette?: readonly string[];
}> = ({ spec, sceneProgress, globalSec, isSpeaking, prevPalette, nextPalette }) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [cTop, cMid, cBot, cAccent, cGlow] = resolveScenePalette(spec.palette);
  const bgId = spec.backgroundId || "bg_mosque_skyline";
  const animId = spec.animationId || spec.visualProp || "anim_lantern_swing";
  const textZone = spec.textZone || "lower";

  const particles = useMemo(() => {
    const rand = prng(spec.seed + 509);
    return Array.from({ length: 74 }, () => ({
      x: rand(),
      y: rand(),
      r: 1.3 + rand() * 3.5,
      speed: 0.015 + rand() * 0.048,
      phase: rand() * Math.PI * 2,
      drift: (rand() - 0.5) * 0.032,
      alpha: 0.22 + rand() * 0.65,
    }));
  }, [spec.seed]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const W = 1080;
    const H = 1920;
    const t = globalSec;
    const p = sceneProgress;

    ctx.clearRect(0, 0, W, H);

    // Faz 3 · Görev #22: Gerçek 3-Katmanlı 2.5D Derinlik Paralaksı (far 0.52x · mid 1.0x · near 1.48x+)
    const camRig = computeThreeLayerParallaxCamera(
      spec.cameraMode,
      p,
      t,
      spec.seed,
      spec.storyboard?.cameraDirective,
      Boolean(spec.isQuote),
      spec.actId
    );
    const cam = camRig.mid;

    // ------------------------------------------------------------------------
    // KATMAN A0 (FAR DEPTH = 0.52x): Uzak Gökyüzü Gradyanı & Atmosfer Işığı
    // ------------------------------------------------------------------------
    ctx.save();
    ctx.translate(W / 2 + camRig.far.panX, H / 2 + camRig.far.panY);
    ctx.scale(camRig.far.zoom, camRig.far.zoom);
    if (camRig.far.rotDeg !== 0) {
      ctx.rotate((camRig.far.rotDeg * Math.PI) / 180);
    }
    ctx.translate(-W / 2, -H / 2);
    const bgGrad = ctx.createLinearGradient(0, 0, 0, H);
    bgGrad.addColorStop(0, cTop);
    bgGrad.addColorStop(0.55, cMid);
    bgGrad.addColorStop(1, cBot);
    ctx.fillStyle = bgGrad;
    ctx.fillRect(-120, -120, W + 240, H + 240);

    const skyGlow = ctx.createRadialGradient(W * 0.5, H * 0.34, 20, W * 0.5, H * 0.34, 740);
    skyGlow.addColorStop(0, `${cAccent}38`);
    skyGlow.addColorStop(0.55, `${cGlow}18`);
    skyGlow.addColorStop(1, "transparent");
    ctx.fillStyle = skyGlow;
    ctx.fillRect(0, 0, W, H);
    ctx.restore();

    // ------------------------------------------------------------------------
    // KATMAN A (MID DEPTH = 1.0x): Sinema Dünyaları & Mimari Kamera Koreografisi
    // ------------------------------------------------------------------------
    ctx.save();
    ctx.translate(W / 2 + cam.panX, H / 2 + cam.panY);
    ctx.scale(cam.zoom, cam.zoom);
    if (cam.rotDeg !== 0) {
      ctx.rotate((cam.rotDeg * Math.PI) / 180);
    }
    ctx.translate(-W / 2, -H / 2);

    const horizonY = 1480;
    const sc: CanvasSceneContext = {
      ctx,
      W,
      H,
      p,
      t,
      seed: spec.seed,
      palette: spec.palette,
      cTop,
      cMid,
      cBot,
      cAccent,
      cGlow,
      horizonY,
      speakBoost: isSpeaking ? 1.0 : 0.25,
      symmetry: spec.symmetry || 8,
      ringCount: spec.ringCount || 5,
    };

    if (bgId === "bg_aurora") {
      // Yükseltme #129: Additive Kuzey/Şafak Işık Perdesi & Titreyen Semâ Yıldızları
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let b = 0; b < 4; b++) {
        ctx.beginPath();
        const baseY = 250 + b * 115;
        ctx.moveTo(0, baseY);
        for (let x = 0; x <= W; x += 36) {
          ctx.lineTo(x, baseY + Math.sin(x * 0.005 + t * 0.9 + b) * 58);
        }
        ctx.lineTo(W, 0);
        ctx.lineTo(0, 0);
        ctx.closePath();
        const ag = ctx.createLinearGradient(0, 0, 0, baseY + 120);
        ag.addColorStop(0, "transparent");
        ag.addColorStop(0.7, b % 2 === 0 ? `${cAccent}32` : `${cGlow}24`);
        ag.addColorStop(1, "transparent");
        ctx.fillStyle = ag;
        ctx.fill();
      }
      ctx.restore();
    } else if (bgId === "bg_milkyway" || bgId === "bg_nebula") {
      // Yükseltme #129: Additive Galaksi Kuşağı & Samanyolu Yıldız Kümesi
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.translate(W * 0.5, H * 0.38);
      ctx.rotate(-0.42);
      const mw = ctx.createRadialGradient(0, 0, 30, 0, 0, 620);
      mw.addColorStop(0, `${cAccent}42`);
      mw.addColorStop(0.5, `${cGlow}22`);
      mw.addColorStop(1, "transparent");
      ctx.fillStyle = mw;
      ctx.fillRect(-650, -240, 1300, 480);
      for (let st = 0; st < 42; st++) {
        const sx = ((st * 193 + spec.seed) % 1100) - 550;
        const sy = Math.sin(st * 1.7 + t * 0.6) * 145;
        const sr = 1.2 + (st % 3) * 0.8;
        ctx.fillStyle = st % 3 === 0 ? "#ffffffaa" : `${cGlow}99`;
        ctx.beginPath();
        ctx.arc(sx, sy, sr, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    } else if (
      bgId === "bg_sunrise_valley" ||
      bgId === "bg_stained_glass_sanctuary" ||
      bgId === "bg_cave_light" ||
      bgId === "bg_cloud_sea"
    ) {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let r = 0; r < 5; r++) {
        const topX = W * (0.26 + r * 0.12) + Math.sin(t * 0.45 + r) * 20;
        const botX = topX + (r - 2) * 145;
        const rg = ctx.createLinearGradient(topX, 0, botX, H * 0.85);
        rg.addColorStop(0, `${cAccent}28`);
        rg.addColorStop(0.55, `${cGlow}12`);
        rg.addColorStop(1, "transparent");
        ctx.fillStyle = rg;
        ctx.beginPath();
        ctx.moveTo(topX - 36, 0);
        ctx.lineTo(topX + 36, 0);
        ctx.lineTo(botX + 135, H * 0.85);
        ctx.lineTo(botX - 135, H * 0.85);
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();
    } else if (bgId === "bg_storm" || bgId === "bg_rain_city") {
      // Yükseltme #128: Fırtına bulutları, yumuşak şimşek ufku, ıslak zemin parıltısı ve derinlikli sağanak katmanı
      const flashGate = ((spec.seed + Math.floor(t * 2.2)) % 9 === 0) ? 0.24 : 0.06;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const stG = ctx.createRadialGradient(W * 0.5, H * 0.28, 20, W * 0.5, H * 0.28, 460);
      stG.addColorStop(0, `rgba(224, 242, 254, ${flashGate.toFixed(2)})`);
      stG.addColorStop(0.45, `${cAccent}22`);
      stG.addColorStop(1, "transparent");
      ctx.fillStyle = stG;
      ctx.fillRect(0, 0, W, H * 0.72);
      ctx.restore();
      ctx.fillStyle = "rgba(8, 12, 22, 0.72)";
      for (let cl = 0; cl < 4; cl++) {
        const clX = ((cl * 310 + t * (14 + cl * 4)) % (W + 300)) - 150;
        const clY = 180 + cl * 56;
        ctx.beginPath();
        ctx.ellipse(clX, clY, 220, 64, 0, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.strokeStyle = `${cAccent}4a`;
      ctx.lineWidth = 2;
      for (let r = 0; r < 54; r++) {
        const depth = r % 3 === 0 ? 1.2 : 0.75;
        const rx = ((r * 73 + t * 90 * depth) % W);
        const ry = ((r * 131 + t * 650 * depth) % H);
        ctx.beginPath();
        ctx.moveTo(rx, ry);
        ctx.lineTo(rx - 14 * depth, ry + 52 * depth);
        ctx.stroke();
      }
    } else if (bgId === "bg_library") {
      // Yükseltme #100: Kadim İslâm Kütüphanesi (sıcak altın okuma kandilleri + ahşap raflar + kemerli pencere huzmesi)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const libBeam = ctx.createRadialGradient(W * 0.5, 360, 20, W * 0.5, 540, 520);
      libBeam.addColorStop(0, `${cGlow}38`);
      libBeam.addColorStop(0.55, `${cAccent}18`);
      libBeam.addColorStop(1, "transparent");
      ctx.fillStyle = libBeam;
      ctx.fillRect(0, 0, W, H);
      ctx.restore();
      for (let row = 0; row < 6; row++) {
        const sy = 240 + row * 190;
        ctx.fillStyle = "rgba(18, 12, 8, 0.72)";
        ctx.fillRect(54, sy, W - 108, 14);
        ctx.strokeStyle = `${cAccent}44`;
        ctx.lineWidth = 2;
        ctx.strokeRect(54, sy, W - 108, 14);
        for (let b = 0; b < 18; b++) {
          const bx = 76 + b * 51;
          const bh = 94 + ((b * 17 + row * 7) % 48);
          ctx.fillStyle = b % 3 === 0 ? "rgba(38, 22, 14, 0.78)" : "rgba(16, 24, 42, 0.72)";
          ctx.fillRect(bx, sy - bh, 40, bh);
          ctx.strokeStyle = `${cAccent}35`;
          ctx.lineWidth = 1.4;
          ctx.strokeRect(bx, sy - bh, 40, bh);
        }
      }
    }

    // Ufuk & Mekan Çizimi (bgId bazlı — Faz 2 Modüler El Emeği Sinema Dünyaları öncelikli!)
    ctx.save();
    if (renderModularCinemaWorld(bgId, sc)) {
      // Faz 2 el emeği modüler sinema dünyası (siyerMekke / kozmos / dogaSu) doğrudan işlendi
    } else if (bgId === "bg_mosque_skyline" || bgId === "bg_minaret_closeup") {
      // 1. Uzak kubbe-ufuk parıltısı (additive)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const mGlow = ctx.createRadialGradient(W * 0.5, horizonY - 120, 20, W * 0.5, horizonY - 120, 440);
      mGlow.addColorStop(0, `${cGlow}55`);
      mGlow.addColorStop(0.45, `${cAccent}28`);
      mGlow.addColorStop(1, "transparent");
      ctx.fillStyle = mGlow;
      ctx.fillRect(0, horizonY - 560, W, 620);
      ctx.restore();

      // 2. Uzak paralel cami silueti (derinlik katmanı)
      ctx.fillStyle = "rgba(8, 14, 28, 0.72)";
      ctx.beginPath();
      ctx.arc(W * 0.22, horizonY, 92, Math.PI, 0);
      ctx.arc(W * 0.78, horizonY, 92, Math.PI, 0);
      ctx.fill();

      // 3. Ana Selâtin Camii kubbe kütlesi + altın kenar ışıltısı
      const domeG = ctx.createLinearGradient(0, horizonY - 220, 0, horizonY);
      domeG.addColorStop(0, "#0f1930");
      domeG.addColorStop(1, "#040710");
      ctx.fillStyle = domeG;
      ctx.beginPath();
      ctx.arc(W * 0.5, horizonY, 205, Math.PI, 0);
      ctx.arc(W * 0.3, horizonY, 114, Math.PI, 0);
      ctx.arc(W * 0.7, horizonY, 114, Math.PI, 0);
      ctx.fill();
      ctx.strokeStyle = `${cAccent}77`;
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.arc(W * 0.5, horizonY, 205, Math.PI, 0);
      ctx.stroke();

      // Kubbe pencerelerinde yanan sıcak kandil ışıkları
      for (let w = -3; w <= 3; w++) {
        const wx = W * 0.5 + w * 46;
        const wy = horizonY - 28;
        ctx.fillStyle = `${cGlow}bb`;
        ctx.beginPath();
        ctx.arc(wx, wy, 5.5, Math.PI, 0);
        ctx.fillRect(wx - 5.5, wy, 11, 14);
        ctx.fill();
      }

      // Ana Selâtin kubbesi altın alem & hilâl tacı (Yükseltme #128)
      ctx.strokeStyle = "#fef08a";
      ctx.lineWidth = 2.8;
      ctx.beginPath();
      ctx.moveTo(W * 0.5, horizonY - 205);
      ctx.lineTo(W * 0.5, horizonY - 246);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(W * 0.5, horizonY - 255, 11, 0.35, Math.PI * 1.85);
      ctx.stroke();

      // 4. Çift şerefeli zarif Osmanlı minareleri & yanan şerefe kandilleri
      [W * 0.14, W * 0.86].forEach((mx) => {
        ctx.fillStyle = "#060a14";
        ctx.fillRect(mx - 15, horizonY - 390, 30, 390);
        ctx.beginPath();
        ctx.moveTo(mx - 16, horizonY - 390);
        ctx.lineTo(mx, horizonY - 465);
        ctx.lineTo(mx + 16, horizonY - 390);
        ctx.fill();
        ctx.strokeStyle = "#fef08a";
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.moveTo(mx, horizonY - 465);
        ctx.lineTo(mx, horizonY - 492);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(mx, horizonY - 498, 7, 0.35, Math.PI * 1.85);
        ctx.stroke();
        [horizonY - 275, horizonY - 160].forEach((sy) => {
          ctx.fillStyle = "#0c1324";
          ctx.fillRect(mx - 24, sy, 48, 11);
          const sg = ctx.createRadialGradient(mx, sy, 2, mx, sy, 42);
          sg.addColorStop(0, "#ffffff");
          sg.addColorStop(0.35, `${cAccent}88`);
          sg.addColorStop(1, "transparent");
          ctx.fillStyle = sg;
          ctx.beginPath();
          ctx.arc(mx, sy, 42, 0, Math.PI * 2);
          ctx.fill();
        });
      });

      // 5. Ön plan avlu / Haliç su yansıması
      const flG = ctx.createLinearGradient(0, horizonY, 0, H);
      flG.addColorStop(0, "#081022");
      flG.addColorStop(1, "#02040a");
      ctx.fillStyle = flG;
      ctx.fillRect(0, horizonY, W, H - horizonY + 80);
      const refl = ctx.createRadialGradient(W * 0.5, horizonY + 40, 10, W * 0.5, horizonY + 120, 320);
      refl.addColorStop(0, `${cAccent}44`);
      refl.addColorStop(1, "transparent");
      ctx.fillStyle = refl;
      ctx.fillRect(0, horizonY, W, H - horizonY);
    } else if (
      bgId === "bg_ocean_moon" ||
      bgId === "bg_lake_reeds" ||
      bgId === "bg_rain_lake" ||
      bgId === "bg_coastal_lighthouse" ||
      bgId === "bg_underwater"
    ) {
      // Yükseltme #127: Deniz/göl ufku için yıldızlı gece hâlesi, fener ışığı süpürmesi ve çok katmanlı dalga kostikleri
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const seaGlow = ctx.createRadialGradient(W * 0.5, horizonY - 40, 12, W * 0.5, horizonY - 40, 420);
      seaGlow.addColorStop(0, `${cGlow}52`);
      seaGlow.addColorStop(0.45, `${cAccent}24`);
      seaGlow.addColorStop(1, "transparent");
      ctx.fillStyle = seaGlow;
      ctx.fillRect(0, horizonY - 460, W, 520);
      if (bgId === "bg_coastal_lighthouse") {
        const sweepX = W * 0.5 + Math.sin(t * 0.85) * 320;
        const beamG = ctx.createLinearGradient(W * 0.5, horizonY - 120, sweepX, 120);
        beamG.addColorStop(0, `${cGlow}44`);
        beamG.addColorStop(1, "transparent");
        ctx.fillStyle = beamG;
        ctx.beginPath();
        ctx.moveTo(W * 0.5 - 12, horizonY - 120);
        ctx.lineTo(sweepX - 110, 90);
        ctx.lineTo(sweepX + 110, 90);
        ctx.lineTo(W * 0.5 + 12, horizonY - 120);
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();
      for (let layer = 0; layer < 4; layer++) {
        const wy = horizonY - 45 + layer * 48;
        ctx.beginPath();
        ctx.moveTo(0, H);
        for (let x = 0; x <= W; x += 24) {
          const wave = Math.sin(x * 0.012 + t * (1.4 + layer * 0.3) + layer) * (12 + layer * 4);
          ctx.lineTo(x, wy + wave);
        }
        ctx.lineTo(W, H);
        ctx.closePath();
        ctx.fillStyle = layer === 3 ? "#04070f" : `${cTop}cc`;
        ctx.fill();
      }
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.strokeStyle = `${cAccent}66`;
      ctx.lineWidth = 3;
      for (let s = 0; s < 13; s++) {
        const sy = horizonY + 18 + s * 22;
        const sw = (13 - s) * 14 + Math.sin(t * 3 + s) * 16;
        const sx = W * 0.5 + Math.sin(t * 1.6 + s * 0.8) * 18;
        ctx.beginPath();
        ctx.moveTo(sx - sw, sy);
        ctx.lineTo(sx + sw, sy);
        ctx.stroke();
      }
      ctx.restore();
    } else if (
      bgId === "bg_arch_colonnade" ||
      bgId === "bg_courtyard_fountain" ||
      bgId === "bg_medina_alley" ||
      bgId === "bg_candle_room"
    ) {
      // Yükseltme #98: Derinlikli Medine Revak & Asılı Kandil Avlusu (6 katmanlı mimari sinema)
      const shiftX = (p - 0.5) * 34;
      const archCount = 5;
      const archW = W / archCount;
      // 1. Arka sıcak avlu ışığı
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const courtGlow = ctx.createRadialGradient(W * 0.5, horizonY - 130, 14, W * 0.5, horizonY - 130, 420);
      courtGlow.addColorStop(0, `${cGlow}48`);
      courtGlow.addColorStop(0.5, `${cAccent}22`);
      courtGlow.addColorStop(1, "transparent");
      ctx.fillStyle = courtGlow;
      ctx.fillRect(0, horizonY - 460, W, 520);
      ctx.restore();
      // 2. Dolgulu sivri İslâm kemerleri & asılı kandiller
      for (let a = 0; a < archCount; a++) {
        const x0 = a * archW - shiftX * 0.4;
        const ax = x0 + archW * 0.5;
        ctx.fillStyle = "rgba(8, 13, 24, 0.78)";
        ctx.beginPath();
        ctx.moveTo(x0 + 12, horizonY + 30);
        ctx.lineTo(x0 + 12, horizonY - 195);
        ctx.quadraticCurveTo(ax, horizonY - 315, x0 + archW - 12, horizonY - 195);
        ctx.lineTo(x0 + archW - 12, horizonY + 30);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = `${cAccent}77`;
        ctx.lineWidth = 3;
        ctx.stroke();
        // Her kemer ortasında asılı titreyen kandil
        const sway = Math.sin(t * 1.1 + a) * 5;
        const lx = ax + sway;
        const ly = horizonY - 145;
        ctx.strokeStyle = `${cAccent}66`;
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(ax, horizonY - 245);
        ctx.lineTo(lx, ly);
        ctx.stroke();
        const lg = ctx.createRadialGradient(lx, ly, 2, lx, ly, 46);
        lg.addColorStop(0, "#ffffff");
        lg.addColorStop(0.35, `${cAccent}99`);
        lg.addColorStop(1, "transparent");
        ctx.fillStyle = lg;
        ctx.beginPath();
        ctx.arc(lx, ly, 46, 0, Math.PI * 2);
        ctx.fill();
      }
      // 3. Cilalı mermer zemin & yansıma
      const mf = ctx.createLinearGradient(0, horizonY + 24, 0, H);
      mf.addColorStop(0, "#091020");
      mf.addColorStop(1, "#02050c");
      ctx.fillStyle = mf;
      ctx.fillRect(0, horizonY + 24, W, H - horizonY);
    } else if (bgId === "bg_bridge_river") {
      // Yükseltme #100: Osmanlı Taş Kemer Köprü & Ayışıklı Nehir Yansıması (6 katmanlı mimari sinema)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const brGlow = ctx.createRadialGradient(W * 0.5, horizonY - 120, 14, W * 0.5, horizonY - 120, 420);
      brGlow.addColorStop(0, `${cGlow}48`);
      brGlow.addColorStop(0.55, `${cAccent}22`);
      brGlow.addColorStop(1, "transparent");
      ctx.fillStyle = brGlow;
      ctx.fillRect(0, horizonY - 460, W, 520);
      ctx.restore();
      // Taş köprü gövdesi & 3 zarif sivri kemer gözü + köprü fenerleri
      ctx.fillStyle = "#080d1a";
      ctx.fillRect(0, horizonY - 72, W, 118);
      ctx.strokeStyle = `${cAccent}66`;
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      ctx.moveTo(0, horizonY - 72);
      ctx.lineTo(W, horizonY - 72);
      ctx.stroke();
      for (let k = 0; k < 3; k++) {
        const kx = W * (0.22 + k * 0.28);
        ctx.fillStyle = cMid;
        ctx.beginPath();
        ctx.arc(kx, horizonY + 46, 118, Math.PI, 0);
        ctx.fill();
        ctx.strokeStyle = `${cAccent}88`;
        ctx.lineWidth = 2.5;
        ctx.stroke();
        // Köprü feneri
        const lg = ctx.createRadialGradient(kx, horizonY - 94, 2, kx, horizonY - 94, 40);
        lg.addColorStop(0, "#ffffff");
        lg.addColorStop(0.38, `${cAccent}88`);
        lg.addColorStop(1, "transparent");
        ctx.fillStyle = lg;
        ctx.beginPath();
        ctx.arc(kx, horizonY - 94, 40, 0, Math.PI * 2);
        ctx.fill();
      }
      // Nehir yüzeyi & köprü ışığı yansıması
      const rivG = ctx.createLinearGradient(0, horizonY + 42, 0, H);
      rivG.addColorStop(0, "#0a162c");
      rivG.addColorStop(1, "#02050c");
      ctx.fillStyle = rivG;
      ctx.fillRect(0, horizonY + 42, W, H - horizonY);
      for (let w = 0; w < 8; w++) {
        const wy = horizonY + 62 + w * 42;
        ctx.strokeStyle = `${cGlow}${w % 2 === 0 ? "44" : "22"}`;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(W * 0.2 + Math.sin(t * 1.4 + w) * 18, wy);
        ctx.lineTo(W * 0.8 + Math.sin(t * 1.4 + w) * 18, wy);
        ctx.stroke();
      }
    } else if (bgId === "bg_forest_cypress" || bgId === "bg_wheat_field") {
      // Yükseltme #100: Ayışıklı Selvi Korusu & Altın Bereket Tarlası (sis katmanları + ışıklı kenarlı serviler)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const mistG = ctx.createRadialGradient(W * 0.5, horizonY - 120, 14, W * 0.5, horizonY - 120, 440);
      mistG.addColorStop(0, `${cGlow}42`);
      mistG.addColorStop(0.6, `${cAccent}1c`);
      mistG.addColorStop(1, "transparent");
      ctx.fillStyle = mistG;
      ctx.fillRect(0, horizonY - 460, W, 520);
      ctx.restore();
      const grG = ctx.createLinearGradient(0, horizonY, 0, H);
      grG.addColorStop(0, "#07121a");
      grG.addColorStop(1, "#020508");
      ctx.fillStyle = grG;
      ctx.fillRect(0, horizonY, W, H - horizonY + 80);
      for (let tr = 0; tr < 13; tr++) {
        const tx = 44 + tr * 82;
        const th = 165 + (tr % 3) * 65;
        const sway = Math.sin(t * 1.2 + tr * 0.7) * 9;
        ctx.fillStyle = tr % 2 === 0 ? "#060e16" : "#0b1926";
        ctx.beginPath();
        ctx.moveTo(tx - 28, horizonY + 12);
        ctx.quadraticCurveTo(tx + sway, horizonY - th, tx + 28, horizonY + 12);
        ctx.fill();
        ctx.strokeStyle = `${cAccent}35`;
        ctx.lineWidth = 1.4;
        ctx.stroke();
      }
    } else if (bgId === "bg_canyon_stars" || bgId === "bg_waterfall" || bgId === "bg_cave_light") {
      // Yükseltme #100: Yıldızlı Kanyon & Nur Mağarası (çift katlı bazalt yarlar + merkezden inen nur sütunu)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const cleftG = ctx.createLinearGradient(W * 0.5, 0, W * 0.5, H);
      cleftG.addColorStop(0, `${cGlow}48`);
      cleftG.addColorStop(0.55, `${cAccent}24`);
      cleftG.addColorStop(1, "transparent");
      ctx.fillStyle = cleftG;
      ctx.beginPath();
      ctx.moveTo(W * 0.38, 0);
      ctx.lineTo(W * 0.62, 0);
      ctx.lineTo(W * 0.74, H);
      ctx.lineTo(W * 0.26, H);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
      for (const side of [-1, 1]) {
        const edgeX = side === -1 ? 0 : W;
        ctx.fillStyle = "#060914";
        ctx.beginPath();
        ctx.moveTo(edgeX, 260);
        ctx.lineTo(edgeX - side * 265, 760);
        ctx.lineTo(edgeX - side * 205, horizonY + 90);
        ctx.lineTo(edgeX, H);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = `${cAccent}55`;
        ctx.lineWidth = 2.2;
        ctx.stroke();
      }
    } else if (bgId === "bg_desert_camp") {
      // Yükseltme #100: Yıldızlı Hicaz Çölü & Sıcak Kervan Ocağı (kumullar, iki otağ silueti, titreyen ocak ışığı)
      const cxD = W * 0.5;
      const fireG = ctx.createRadialGradient(cxD, horizonY - 14, 6, cxD, horizonY - 14, 240);
      fireG.addColorStop(0, "#ffffff");
      fireG.addColorStop(0.22, "rgba(251, 146, 60, 0.78)");
      fireG.addColorStop(0.55, `${cAccent}33`);
      fireG.addColorStop(1, "transparent");
      ctx.fillStyle = fireG;
      ctx.fillRect(cxD - 260, horizonY - 260, 520, 340);
      const duneG = ctx.createLinearGradient(0, horizonY, 0, H);
      duneG.addColorStop(0, "#101422");
      duneG.addColorStop(1, "#03050b");
      ctx.fillStyle = duneG;
      ctx.fillRect(0, horizonY, W, H - horizonY + 80);
      ctx.fillStyle = "#060912";
      ctx.beginPath();
      ctx.moveTo(150, horizonY);
      ctx.lineTo(295, horizonY - 148);
      ctx.lineTo(445, horizonY);
      ctx.moveTo(645, horizonY);
      ctx.lineTo(785, horizonY - 128);
      ctx.lineTo(930, horizonY);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = `${cAccent}55`;
      ctx.lineWidth = 2;
      ctx.stroke();
    } else if (bgId === "bg_kaaba_courtyard") {
      // Yükseltme #98: Kâbe-i Muazzama & Mescid-i Harâm 6 Katmanlı Sinema (Mekke dağları, revaklar, 3B kisve + altın hizam, Mataf mermer halkaları)
      const cxK = W * 0.5;
      // 1. Semâdan Kâbe'ye inen hacimsel nur sütunu (additive)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const kBeam = ctx.createRadialGradient(cxK, horizonY - 135, 16, cxK, horizonY - 135, 420);
      kBeam.addColorStop(0, "rgba(255,255,255,0.85)");
      kBeam.addColorStop(0.28, `${cAccent}66`);
      kBeam.addColorStop(0.65, `${cGlow}22`);
      kBeam.addColorStop(1, "transparent");
      ctx.fillStyle = kBeam;
      ctx.fillRect(0, 0, W, horizonY + 120);
      ctx.restore();

      // 2. Mekke dağları silueti
      ctx.fillStyle = "rgba(10, 14, 28, 0.88)";
      ctx.beginPath();
      ctx.moveTo(0, horizonY);
      for (let i = 0; i <= 12; i++) {
        const dip = Math.abs(i - 6) < 2 ? 0.35 : 1;
        ctx.lineTo((i / 12) * W, horizonY - (34 + Math.abs(Math.sin(i * 0.9 + 0.3)) * 105) * dip);
      }
      ctx.lineTo(W, horizonY);
      ctx.closePath();
      ctx.fill();

      // 3. Harem-i Şerîf revak kemerleri
      for (let a = -4; a <= 4; a++) {
        if (a === 0) continue;
        const ax = cxK + a * 120;
        ctx.strokeStyle = `${cAccent}55`;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(ax - 44, horizonY);
        ctx.lineTo(ax - 44, horizonY - 115);
        ctx.quadraticCurveTo(ax, horizonY - 165, ax + 44, horizonY - 115);
        ctx.lineTo(ax + 44, horizonY);
        ctx.stroke();
      }

      // 4. 3B Perspektifli Kâbe-i Muazzama, Altın Hizam Kuşağı & Altın Kapı
      const kw = 220;
      const kh = 235;
      const ky = horizonY - kh;
      ctx.fillStyle = "#070910";
      ctx.fillRect(cxK - kw * 0.5, ky, kw, kh);
      ctx.fillStyle = "#121626";
      ctx.beginPath();
      ctx.moveTo(cxK + kw * 0.5, ky);
      ctx.lineTo(cxK + kw * 0.65, ky + 18);
      ctx.lineTo(cxK + kw * 0.65, horizonY);
      ctx.lineTo(cxK + kw * 0.5, horizonY);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = cAccent;
      ctx.lineWidth = 2.6;
      ctx.strokeRect(cxK - kw * 0.5, ky, kw, kh);
      ctx.fillStyle = cAccent;
      ctx.fillRect(cxK - kw * 0.5, ky + 56, kw, 20);
      ctx.fillStyle = `${cAccent}99`;
      ctx.beginPath();
      ctx.moveTo(cxK + kw * 0.5, ky + 56);
      ctx.lineTo(cxK + kw * 0.65, ky + 66);
      ctx.lineTo(cxK + kw * 0.65, ky + 86);
      ctx.lineTo(cxK + kw * 0.5, ky + 76);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = "#fef08a";
      ctx.lineWidth = 2.4;
      ctx.strokeRect(cxK + 28, ky + 104, 42, 84);

      // 5. Cilalı Mermer Mataf Avlusu & Dairesel Tavaf Halkaları
      const mfG = ctx.createLinearGradient(0, horizonY, 0, H);
      mfG.addColorStop(0, "#0b1224");
      mfG.addColorStop(1, "#02040b");
      ctx.fillStyle = mfG;
      ctx.fillRect(0, horizonY, W, H - horizonY + 80);
      for (let ring = 1; ring <= 4; ring++) {
        ctx.strokeStyle = `${cAccent}${ring === 1 ? "66" : "33"}`;
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.ellipse(cxK, horizonY + 26, 155 + ring * 96, (155 + ring * 96) * 0.28, 0, 0, Math.PI);
        ctx.stroke();
      }
    } else if (bgId === "bg_prophets_green_dome") {
      // Yükseltme #98: Mescid-i Nebevî & Kubbe-i Hadrâ (Yeşil Kubbe) 6 Katmanlı Sinema
      const cxM = W * 0.5;
      // 1. Yeşil Kubbe ardında yükselen Zümrüt-Altın Rahmet Hâlesi (additive)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const medGlow = ctx.createRadialGradient(cxM, horizonY - 140, 14, cxM, horizonY - 140, 440);
      medGlow.addColorStop(0, "rgba(255,255,255,0.72)");
      medGlow.addColorStop(0.28, "rgba(16, 185, 129, 0.45)");
      medGlow.addColorStop(0.65, `${cAccent}24`);
      medGlow.addColorStop(1, "transparent");
      ctx.fillStyle = medGlow;
      ctx.fillRect(0, 0, W, horizonY + 120);
      ctx.restore();

      // 2. İki yanda Mescid-i Nebevî zarif Medine minareleri
      [W * 0.16, W * 0.84].forEach((mx) => {
        ctx.fillStyle = "#071412";
        ctx.fillRect(mx - 14, horizonY - 360, 28, 360);
        ctx.strokeStyle = `${cAccent}66`;
        ctx.lineWidth = 1.6;
        ctx.strokeRect(mx - 14, horizonY - 360, 28, 360);
        ctx.beginPath();
        ctx.moveTo(mx - 16, horizonY - 360);
        ctx.lineTo(mx, horizonY - 425);
        ctx.lineTo(mx + 16, horizonY - 360);
        ctx.fill();
        const topG = ctx.createRadialGradient(mx, horizonY - 260, 2, mx, horizonY - 260, 38);
        topG.addColorStop(0, "#ffffff");
        topG.addColorStop(0.4, `${cAccent}88`);
        topG.addColorStop(1, "transparent");
        ctx.fillStyle = topG;
        ctx.beginPath();
        ctx.arc(mx, horizonY - 260, 38, 0, Math.PI * 2);
        ctx.fill();
      });

      // 3. Harem-i Nebevî kemerli yan duvarları
      for (let a = -3; a <= 3; a++) {
        if (Math.abs(a) <= 1) continue;
        const ax = cxM + a * 126;
        ctx.strokeStyle = "rgba(52, 211, 153, 0.42)";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(ax - 44, horizonY);
        ctx.lineTo(ax - 44, horizonY - 110);
        ctx.quadraticCurveTo(ax, horizonY - 155, ax + 44, horizonY - 110);
        ctx.lineTo(ax + 44, horizonY);
        ctx.stroke();
      }

      // 4. 3B Gölgeli Kubbe-i Hadrâ (Yeşil Kubbe) + Altın Alem & Hilâl
      const domeG = ctx.createRadialGradient(cxM - 54, horizonY - 120, 12, cxM, horizonY - 40, 220);
      domeG.addColorStop(0, "#34d399");
      domeG.addColorStop(0.42, "#059669");
      domeG.addColorStop(0.78, "#064e3b");
      domeG.addColorStop(1, "#022c22");
      ctx.fillStyle = domeG;
      ctx.beginPath();
      ctx.arc(cxM, horizonY - 24, 182, Math.PI, 0);
      ctx.lineTo(cxM + 182, horizonY);
      ctx.lineTo(cxM - 182, horizonY);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = cAccent;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(cxM, horizonY - 24, 182, Math.PI, 0);
      ctx.stroke();
      // Kubbe-i Hadrâ altın alemi & hilâli
      ctx.strokeStyle = "#fef08a";
      ctx.lineWidth = 3.2;
      ctx.beginPath();
      ctx.moveTo(cxM, horizonY - 206);
      ctx.lineTo(cxM, horizonY - 256);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(cxM, horizonY - 266, 12, 0.3, Math.PI * 1.85);
      ctx.stroke();

      // 5. Ravza-i Mutahhara Mermer Avlusu & Zümrüt Yansıma
      const rvG = ctx.createLinearGradient(0, horizonY, 0, H);
      rvG.addColorStop(0, "#061a14");
      rvG.addColorStop(1, "#020806");
      ctx.fillStyle = rvG;
      ctx.fillRect(0, horizonY, W, H - horizonY + 80);
      const rvRefl = ctx.createRadialGradient(cxM, horizonY + 60, 10, cxM, horizonY + 115, 310);
      rvRefl.addColorStop(0, "rgba(52, 211, 153, 0.34)");
      rvRefl.addColorStop(1, "transparent");
      ctx.fillStyle = rvRefl;
      ctx.fillRect(0, horizonY, W, H - horizonY);
    } else if (bgId === "bg_olive_terrace_moon" || bgId === "bg_autumn_forest_path") {
      // Yükseltme #99: Ay Işıklı Zeytin Terası & Hazan Yolu (6 katmanlı derinlikli gece patikası)
      const cxP = W * 0.5;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const moonG = ctx.createRadialGradient(cxP, horizonY - 260, 12, cxP, horizonY - 260, 340);
      moonG.addColorStop(0, "rgba(255,255,255,0.88)");
      moonG.addColorStop(0.32, `${cGlow}55`);
      moonG.addColorStop(1, "transparent");
      ctx.fillStyle = moonG;
      ctx.fillRect(0, horizonY - 620, W, 620);
      ctx.restore();
      // Teras tepeleri & zarif zeytin/servi siluetleri
      ctx.fillStyle = "rgba(8, 16, 22, 0.88)";
      ctx.beginPath();
      ctx.moveTo(0, horizonY);
      for (let i = 0; i <= 10; i++) {
        ctx.lineTo((i / 10) * W, horizonY - 18 - Math.abs(Math.sin(i * 0.9 + 0.4)) * 78);
      }
      ctx.lineTo(W, horizonY);
      ctx.closePath();
      ctx.fill();
      // Zemin & ışıklı perspektif patika
      const grG = ctx.createLinearGradient(0, horizonY, 0, H);
      grG.addColorStop(0, "#08121e");
      grG.addColorStop(1, "#02050a");
      ctx.fillStyle = grG;
      ctx.fillRect(0, horizonY, W, H - horizonY + 80);
      const pathG = ctx.createLinearGradient(cxP, horizonY, cxP, H);
      pathG.addColorStop(0, `${cAccent}66`);
      pathG.addColorStop(0.6, `${cGlow}22`);
      pathG.addColorStop(1, "transparent");
      ctx.fillStyle = pathG;
      ctx.beginPath();
      ctx.moveTo(W * 0.45, horizonY);
      ctx.lineTo(W * 0.55, horizonY);
      ctx.lineTo(W * 0.8, H);
      ctx.lineTo(W * 0.2, H);
      ctx.closePath();
      ctx.fill();
      for (let s = 1; s <= 5; s++) {
        const f = s / 6;
        const sy = horizonY + f * f * (H - horizonY);
        const sw = 48 + f * f * 240;
        ctx.strokeStyle = `${cAccent}44`;
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(cxP - sw, sy);
        ctx.lineTo(cxP + sw, sy);
        ctx.stroke();
      }
    } else if (
      bgId === "bg_caravanserai_arch" ||
      bgId === "bg_ottoman_calligraphy_hall" ||
      bgId === "bg_starry_observatory"
    ) {
      // Yükseltme #99: Kervansaray, Hat Salonu & Rasathane Kubbesi (iç içe 3 kemer + gök usturlabı + mermer avlu)
      const cxA = W * 0.5;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const oculusG = ctx.createRadialGradient(cxA, 420, 14, cxA, 420, 390);
      oculusG.addColorStop(0, `${cGlow}48`);
      oculusG.addColorStop(0.5, `${cAccent}20`);
      oculusG.addColorStop(1, "transparent");
      ctx.fillStyle = oculusG;
      ctx.fillRect(0, 0, W, horizonY);
      ctx.restore();
      for (let r = 0; r < 3; r++) {
        ctx.strokeStyle = `${cAccent}${r === 0 ? "88" : r === 1 ? "55" : "33"}`;
        ctx.lineWidth = 3.5 - r * 0.7;
        ctx.beginPath();
        ctx.arc(cxA, 440, 420 - r * 72, Math.PI, 0);
        ctx.stroke();
      }
      // Yükseltme #127: Kubbe okülüsünde ağır dönen gök usturlabı halkası
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.translate(cxA, 420);
      ctx.rotate(t * 0.14);
      ctx.strokeStyle = `${cGlow}66`;
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.ellipse(0, 0, 145, 78, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.ellipse(0, 0, 78, 145, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
      // Yan sütunlar
      for (const side of [-1, 1]) {
        const px = cxA + side * 420;
        ctx.fillStyle = "rgba(8, 12, 24, 0.85)";
        ctx.fillRect(px - 22, 440, 44, horizonY - 440);
        ctx.strokeStyle = `${cAccent}55`;
        ctx.lineWidth = 2;
        ctx.strokeRect(px - 22, 440, 44, horizonY - 440);
      }
      const flG = ctx.createLinearGradient(0, horizonY, 0, H);
      flG.addColorStop(0, "#0a1224");
      flG.addColorStop(1, "#02050b");
      ctx.fillStyle = flG;
      ctx.fillRect(0, horizonY, W, H - horizonY + 80);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let m = 0; m < 8; m++) {
        const my = horizonY + 24 + m * 38;
        const mw = 190 - m * 14;
        const mg = ctx.createLinearGradient(cxA - mw, my, cxA + mw, my);
        mg.addColorStop(0, "transparent");
        mg.addColorStop(0.5, `${cGlow}2a`);
        mg.addColorStop(1, "transparent");
        ctx.fillStyle = mg;
        ctx.fillRect(cxA - mw, my, mw * 2, 2.5);
      }
      ctx.restore();
    } else if (bgId === "bg_bamboo_zen_stream") {
      // Yükseltme #99: Sisli Zümrüt Bambu Korusu & Sükûnet Deresi (katmanlı bambu boğumları + ayışığı yansıması)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const mistG = ctx.createRadialGradient(W * 0.5, horizonY - 180, 16, W * 0.5, horizonY - 180, 420);
      mistG.addColorStop(0, "rgba(52, 211, 153, 0.34)");
      mistG.addColorStop(1, "transparent");
      ctx.fillStyle = mistG;
      ctx.fillRect(0, 0, W, horizonY + 80);
      ctx.restore();
      for (let b = 0; b < 10; b++) {
        const bx = b < 5 ? 54 + b * 54 : W - 54 - (b - 5) * 54;
        const sway = Math.sin(t * 0.9 + b * 0.8) * 12;
        ctx.strokeStyle = b % 2 === 0 ? "rgba(16, 185, 129, 0.52)" : `${cAccent}44`;
        ctx.lineWidth = 8 - (b % 3) * 1.6;
        ctx.beginPath();
        ctx.moveTo(bx, horizonY + 80);
        ctx.quadraticCurveTo(bx + sway * 0.5, horizonY * 0.5, bx + sway, 120);
        ctx.stroke();
      }
      const streamG = ctx.createLinearGradient(0, horizonY, 0, H);
      streamG.addColorStop(0, "rgba(6, 36, 38, 0.92)");
      streamG.addColorStop(1, "#02070c");
      ctx.fillStyle = streamG;
      ctx.fillRect(0, horizonY, W, H - horizonY + 80);
      for (let w = 0; w < 7; w++) {
        const wy = horizonY + 26 + w * 46;
        ctx.strokeStyle = `${cGlow}38`;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(W * 0.25 + Math.sin(t + w) * 20, wy);
        ctx.lineTo(W * 0.75 + Math.sin(t + w) * 20, wy);
        ctx.stroke();
      }
    } else if (bgId === "bg_frozen_fiord_aurora" || bgId === "bg_horizon_infinity_mirror") {
      // Yükseltme #99: Sonsuzluk Aynası & Fiyort Şafağı (ikiz dağ silueti + simetrik kristal su aynası + ufuk parıltısı)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const horG = ctx.createRadialGradient(W * 0.5, horizonY - 40, 12, W * 0.5, horizonY - 40, 440);
      horG.addColorStop(0, "rgba(255,255,255,0.75)");
      horG.addColorStop(0.35, `${cAccent}48`);
      horG.addColorStop(1, "transparent");
      ctx.fillStyle = horG;
      ctx.fillRect(0, horizonY - 440, W, 560);
      ctx.restore();
      // Üst fiyort zirveleri
      ctx.fillStyle = "rgba(8, 16, 32, 0.88)";
      ctx.beginPath();
      ctx.moveTo(0, horizonY - 40);
      ctx.lineTo(W * 0.24, horizonY - 210);
      ctx.lineTo(W * 0.42, horizonY - 75);
      ctx.lineTo(W * 0.62, horizonY - 190);
      ctx.lineTo(W * 0.84, horizonY - 240);
      ctx.lineTo(W, horizonY - 40);
      ctx.closePath();
      ctx.fill();
      const reflGrad = ctx.createLinearGradient(0, horizonY - 40, 0, H);
      reflGrad.addColorStop(0, `${cAccent}44`);
      reflGrad.addColorStop(0.32, `${cMid}cc`);
      reflGrad.addColorStop(1, "#02050c");
      ctx.fillStyle = reflGrad;
      ctx.fillRect(0, horizonY - 40, W, H - horizonY + 80);
      ctx.strokeStyle = "#ffffffaa";
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      ctx.moveTo(0, horizonY - 40);
      ctx.lineTo(W, horizonY - 40);
      ctx.stroke();
    } else if (bgId === "bg_ebru_marbling") {
      // Şablon 7: Canlı Osmanlı Ebru Teknesi Zemini (dalgalı mavi-zümrüt-bordo-altın damarlar)
      const ebruBg = ctx.createLinearGradient(0, 0, W, H);
      ebruBg.addColorStop(0, "#070c18");
      ebruBg.addColorStop(0.5, "#0d1b2a");
      ebruBg.addColorStop(1, "#090f1d");
      ctx.fillStyle = ebruBg;
      ctx.fillRect(0, 0, W, H);
      const veins = [
        { col: "rgba(18, 95, 110, 0.34)", lw: 95, amp: 85, freq: 0.0045, y0: H * 0.2 },
        { col: "rgba(110, 32, 48, 0.28)", lw: 72, amp: 70, freq: 0.0055, y0: H * 0.42 },
        { col: "rgba(180, 128, 36, 0.22)", lw: 42, amp: 95, freq: 0.0038, y0: H * 0.62 },
        { col: "rgba(16, 185, 129, 0.20)", lw: 56, amp: 64, freq: 0.0048, y0: H * 0.8 },
      ];
      veins.forEach((v, vi) => {
        ctx.strokeStyle = v.col;
        ctx.lineWidth = v.lw;
        ctx.lineCap = "round";
        ctx.beginPath();
        for (let x = -40; x <= W + 40; x += 36) {
          const wy =
            v.y0 +
            Math.sin(x * v.freq + t * 0.55 + vi * 1.4) * v.amp +
            Math.cos(x * v.freq * 1.8 - t * 0.35 + vi) * (v.amp * 0.45);
          if (x === -40) ctx.moveTo(x, wy);
          else ctx.lineTo(x, wy);
        }
        ctx.stroke();
      });
    } else if (bgId === "bg_mushaf_parchment") {
      // Şablon 3 & 6: Maun Rahle Çerçevesinde Aharlı Mushaf Kâğıdı
      const mah = ctx.createRadialGradient(W * 0.5, H * 0.5, 220, W * 0.5, H * 0.5, 1150);
      mah.addColorStop(0, "#3b2313");
      mah.addColorStop(1, "#0d0704");
      ctx.fillStyle = mah;
      ctx.fillRect(0, 0, W, H);
      const paper = ctx.createLinearGradient(70, 160, W - 70, H - 160);
      paper.addColorStop(0, "#1c1710");
      paper.addColorStop(0.5, "#261e13");
      paper.addColorStop(1, "#16110b");
      ctx.fillStyle = paper;
      ctx.fillRect(46, 150, W - 92, H - 300);
      ctx.strokeStyle = "rgba(212, 175, 55, 0.38)";
      ctx.lineWidth = 3;
      ctx.strokeRect(58, 162, W - 116, H - 324);
      ctx.strokeStyle = "rgba(212, 175, 55, 0.2)";
      ctx.lineWidth = 1.5;
      ctx.strokeRect(72, 176, W - 144, H - 352);
    } else if (!renderExtraBackground(ctx, bgId, sc)) {
      // Yükseltme #125: Genel doğa manzaralarına (kumul/dağ/kar) derin yıldızlı ufuk hâlesi ve hacimsel sis katmanları
      const isSnowNight = bgId === "bg_snow_night";
      const isDesert = bgId === "bg_desert_dunes";
      const isMist = bgId === "bg_mountain_mist";
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const hGlow = ctx.createRadialGradient(W * 0.5, horizonY - 40, 20, W * 0.5, horizonY - 40, W * 0.72);
      hGlow.addColorStop(0, `${cGlow}2a`);
      hGlow.addColorStop(0.5, `${cAccent}14`);
      hGlow.addColorStop(1, "transparent");
      ctx.fillStyle = hGlow;
      ctx.fillRect(0, horizonY - 420, W, 640);
      for (let st = 0; st < 38; st++) {
        const sx = ((st * 239 + spec.seed) % 1000) / 1000 * W;
        const sy = ((st * 149 + 31) % 1000) / 1000 * (horizonY * 0.85);
        const tw = 0.25 + 0.75 * (0.5 + 0.5 * Math.sin(t * 1.9 + st));
        ctx.fillStyle = `rgba(248, 250, 252, ${(tw * 0.55).toFixed(2)})`;
        ctx.beginPath();
        ctx.arc(sx, sy, 1.1 + (st % 3) * 0.5, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
      for (let d = 0; d < 4; d++) {
        const baseH = horizonY - (3 - d) * 62;
        ctx.beginPath();
        ctx.moveTo(0, H);
        for (let x = 0; x <= W; x += 26) {
          const amp = isDesert ? 42 : isMist ? 66 : 52;
          const dy = baseH + Math.sin(x * (0.0036 + d * 0.0005) + spec.seed + d * 1.7 + (isMist ? t * 0.16 : 0)) * amp;
          ctx.lineTo(x, dy);
        }
        ctx.lineTo(W, H);
        ctx.closePath();
        ctx.fillStyle = d === 3 ? "#04060d" : isSnowNight ? `${cGlow}${d === 0 ? "18" : "24"}` : isDesert ? `${cAccent}${d === 0 ? "1a" : "2a"}` : `${cMid}cc`;
        ctx.fill();
      }
      if (isSnowNight) {
        for (let s = 0; s < 36; s++) {
          const sx = ((s * 97 + t * 22 + Math.sin(t + s) * 18) % W + W) % W;
          const sy = ((s * 149 + t * 68) % H);
          ctx.fillStyle = `rgba(255,255,255,${(0.28 + (s % 3) * 0.16).toFixed(2)})`;
          ctx.beginPath();
          ctx.arc(sx, sy, 1.6 + (s % 3) * 0.7, 0, Math.PI * 2);
          ctx.fill();
        }
      }
    }
    ctx.restore();

    // ------------------------------------------------------------------------
    // KATMAN B: SİNEMATİK ODAK MOTİFİ (Sinema Görevi #2) — Havada asılı slayt anim_* ikonları tam-sahne sinema dünyalarında
    // ve merkez (âyet/alıntı) kartlarında kapatılır; yalnızca saf atmosferik efektler (hilâl/huzme/sis/toz)
    // düşük filmik opaklıkla kaynaştırılır. Minimalist soyut arka planlarda odak motifi korunur.
    // ------------------------------------------------------------------------
    const MINIMAL_ICON_BACKGROUNDS = new Set([
      "bg_dark_void",
      "bg_night_stars",
      "bg_cosmic_stars",
      "bg_dawn_horizon",
      "bg_desert_dunes",
      "bg_mountain_mist",
      "bg_snow_night",
      "bg_storm_clouds",
    ]);
    const AMBIENT_LAYER_B_ANIMS = new Set([
      "anim_crescent_moon",
      "anim_sun_rays",
      "anim_bioluminescent_spores",
      "anim_sand_wind_dissipation",
      "anim_smoke_dissolve",
    ]);
    const isCinemaWorld = !MINIMAL_ICON_BACKGROUNDS.has(bgId);
    const shouldRenderLayerB =
      textZone !== "center" && (!isCinemaWorld || AMBIENT_LAYER_B_ANIMS.has(animId));
    const animCenterY = textZone === "center" ? 265 : isCinemaWorld ? 350 : 540;
    const animScale = textZone === "center" ? 0.56 : isCinemaWorld ? 0.64 : 0.96;

    // Yükseltme #145 + Sinema Görevi #2: Atmosferik Ufuk Sisi & Orta-Plan Işık Köprüsü ("screen" harmanlama ile neon patlama önlenir)
    ctx.save();
    const safeHazeMid = /^#[0-9a-f]{6}$/i.test(cMid) ? cMid : "#0b192c";
    const safeHazeBot = /^#[0-9a-f]{6}$/i.test(cBot) ? cBot : "#030712";
    const safeHazeGlow = /^#[0-9a-f]{6}$/i.test(cGlow) ? cGlow : "#fde68a";
    const safeHazeAccent = /^#[0-9a-f]{6}$/i.test(cAccent) ? cAccent : "#f59e0b";
    const hazeTopY = H * 0.48;
    const hazeGrad = ctx.createLinearGradient(0, hazeTopY, 0, H * 0.88);
    hazeGrad.addColorStop(0, "transparent");
    hazeGrad.addColorStop(0.45, `${safeHazeMid}${isCinemaWorld ? "38" : "28"}`);
    hazeGrad.addColorStop(0.82, `${safeHazeBot}${isCinemaWorld ? "56" : "3d"}`);
    hazeGrad.addColorStop(1, "transparent");
    ctx.fillStyle = hazeGrad;
    ctx.fillRect(0, hazeTopY, W, H * 0.4);
    if (textZone !== "center") {
      ctx.globalCompositeOperation = "screen";
      const bridgeX = W * 0.5 + cam.panX * 0.14;
      const bridgeG = ctx.createRadialGradient(bridgeX, animCenterY, 24, bridgeX, animCenterY, W * 0.42);
      bridgeG.addColorStop(0, `${safeHazeGlow}${isCinemaWorld ? "12" : "1c"}`);
      bridgeG.addColorStop(0.55, `${safeHazeAccent}${isCinemaWorld ? "08" : "0e"}`);
      bridgeG.addColorStop(1, "transparent");
      ctx.fillStyle = bridgeG;
      ctx.beginPath();
      ctx.arc(bridgeX, animCenterY, W * 0.42, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();

    // Yükseltme #113 (Multiplane 2D Kamera Düzeneği) + Yükseltme #149 + Sinema Görevi #2
    const voiceFocalBreath = 1 + (isSpeaking ? 0.022 * Math.sin(t * 2.8) + 0.012 : 0.008 * Math.sin(t * 1.3));
    if (shouldRenderLayerB) {
      ctx.save();
      ctx.translate(W * 0.5 + cam.panX * 0.22, animCenterY + cam.panY * 0.22);
      ctx.scale(animScale * voiceFocalBreath, animScale * voiceFocalBreath);
      if (isCinemaWorld) {
        ctx.globalAlpha = 0.28 + 0.1 * Math.sin(p * Math.PI);
      }

    if (animId === "anim_hourglass" || animId === "hourglass_flow") {
      // Yükseltme #103: Hacimsel Altın Kum Saati & Parlayan Zaman Zerreleri (additive aura + cam yansıması)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const hgAura = ctx.createRadialGradient(0, 0, 12, 0, 0, 225);
      hgAura.addColorStop(0, `${cGlow}40`);
      hgAura.addColorStop(0.55, `${cAccent}18`);
      hgAura.addColorStop(1, "transparent");
      ctx.fillStyle = hgAura;
      ctx.beginPath();
      ctx.arc(0, 0, 225, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      const capGrad = ctx.createLinearGradient(-136, 0, 136, 0);
      capGrad.addColorStop(0, `${cAccent}88`);
      capGrad.addColorStop(0.5, "#fef3c7");
      capGrad.addColorStop(1, `${cAccent}88`);
      ctx.fillStyle = capGrad;
      ctx.beginPath();
      ctx.roundRect(-136, -214, 272, 18, 6);
      ctx.roundRect(-136, 196, 272, 18, 6);
      ctx.fill();
      // İnce sütun direkleri
      ctx.strokeStyle = `${cAccent}cc`;
      ctx.lineWidth = 4;
      [-112, 112].forEach((px) => {
        ctx.beginPath();
        ctx.moveTo(px, -196);
        ctx.lineTo(px, 196);
        ctx.stroke();
      });
      // Kristal cam hazne
      ctx.fillStyle = "rgba(255, 255, 255, 0.06)";
      ctx.strokeStyle = "#fef3c7cc";
      ctx.lineWidth = 4.5;
      ctx.beginPath();
      ctx.moveTo(-96, -196);
      ctx.bezierCurveTo(-96, -40, -14, -18, -7, 0);
      ctx.bezierCurveTo(-14, 18, -96, 40, -96, 196);
      ctx.lineTo(96, 196);
      ctx.bezierCurveTo(96, 40, 14, 18, 7, 0);
      ctx.bezierCurveTo(14, -18, 96, -40, 96, -196);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      // Üst altın kum haznesi
      const sandTopH = Math.max(18, (1 - p * 0.78) * 124);
      const sandGrad = ctx.createLinearGradient(0, -150, 0, 196);
      sandGrad.addColorStop(0, "#fef3c7");
      sandGrad.addColorStop(0.5, cAccent);
      sandGrad.addColorStop(1, "#b45309");
      ctx.fillStyle = sandGrad;
      ctx.beginPath();
      ctx.moveTo(-74 * (sandTopH / 124), -16 - sandTopH);
      ctx.lineTo(74 * (sandTopH / 124), -16 - sandTopH);
      ctx.lineTo(0, -5);
      ctx.closePath();
      ctx.fill();
      // Parlayan akan zaman ipliği ve zerrecikler
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.strokeStyle = "#fef08a";
      ctx.lineWidth = 3.5;
      ctx.setLineDash([7, 5]);
      ctx.lineDashOffset = -t * 95;
      ctx.beginPath();
      ctx.moveTo(0, -4);
      ctx.lineTo(0, 192);
      ctx.stroke();
      ctx.setLineDash([]);
      for (let d = 0; d < 7; d++) {
        const dy = ((t * 145 + d * 28) % 186);
        ctx.fillStyle = d % 2 === 0 ? "#ffffff" : cGlow;
        ctx.beginPath();
        ctx.arc(Math.sin(t * 9 + d) * 3.5, dy, 2.3, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
      // Alt kum tepeciği
      const sandBotH = 26 + p * 114;
      ctx.fillStyle = sandGrad;
      ctx.beginPath();
      ctx.moveTo(-88, 195);
      ctx.quadraticCurveTo(0, 195 - sandBotH * 1.42, 88, 195);
      ctx.closePath();
      ctx.fill();
    } else if (animId === "anim_clock_hands" || animId === "anim_sundial_shadow") {
      // Yükseltme #101: Sinematik Altın Kadran & Hacimsel Zaman Hâlesi
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const cg = ctx.createRadialGradient(0, 0, 12, 0, 0, 210);
      cg.addColorStop(0, `${cGlow}44`);
      cg.addColorStop(0.55, `${cAccent}1c`);
      cg.addColorStop(1, "transparent");
      ctx.fillStyle = cg;
      ctx.beginPath();
      ctx.arc(0, 0, 210, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = cAccent;
      ctx.lineWidth = 4.5;
      ctx.beginPath();
      ctx.arc(0, 0, 178, 0, Math.PI * 2);
      ctx.stroke();
      ctx.strokeStyle = `${cGlow}55`;
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.arc(0, 0, 152, 0, Math.PI * 2);
      ctx.stroke();
      for (let h = 0; h < 12; h++) {
        const a = (h * Math.PI) / 6;
        ctx.strokeStyle = h % 3 === 0 ? "#ffffff" : cGlow;
        ctx.lineWidth = h % 3 === 0 ? 4 : 2;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * 144, Math.sin(a) * 144);
        ctx.lineTo(Math.cos(a) * 172, Math.sin(a) * 172);
        ctx.stroke();
      }
      const minAngle = t * 1.8 - Math.PI / 2;
      const hourAngle = t * 0.35 - Math.PI / 2;
      ctx.lineCap = "round";
      ctx.strokeStyle = cAccent;
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(Math.cos(hourAngle) * 98, Math.sin(hourAngle) * 98);
      ctx.stroke();
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(Math.cos(minAngle) * 142, Math.sin(minAngle) * 142);
      ctx.stroke();
      ctx.restore();
    } else if (animId === "anim_falling_leaves") {
      // Yükseltme #101: Sinematik Süzülen Hazan Yaprakları (derinlik + altın damar + yumuşak parıltı)
      for (let lf = 0; lf < 22; lf++) {
        const depth = 0.55 + (lf % 3) * 0.28;
        const lx = ((lf * 97) % 680) - 340 + Math.sin(t * (1.4 + depth * 0.5) + lf) * 52;
        const ly = ((lf * 73 + t * (72 + depth * 35)) % 490) - 245;
        ctx.save();
        ctx.translate(lx, ly);
        ctx.rotate(t * 1.1 + lf);
        ctx.scale(depth, depth);
        ctx.fillStyle = lf % 3 === 0 ? "#fb923c" : lf % 2 === 0 ? cAccent : "#fde047";
        ctx.globalAlpha = 0.45 + depth * 0.4;
        ctx.beginPath();
        ctx.moveTo(0, -20);
        ctx.quadraticCurveTo(17, 0, 0, 20);
        ctx.quadraticCurveTo(-17, 0, 0, -20);
        ctx.fill();
        ctx.strokeStyle = "#ffffff88";
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(0, -16);
        ctx.lineTo(0, 16);
        ctx.stroke();
        ctx.restore();
      }
    } else if (animId === "anim_sand_wind_dissipation") {
      // Yükseltme #157: 6-Katmanlı Rüzgârda Dağılan Çöl Kum Dalgaları (hacimsel ufuk halesi + 10 tül kum şeridi + 38 altın toz izi)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const dustAura = ctx.createRadialGradient(0, 12, 18, 0, 12, 320);
      dustAura.addColorStop(0, `${cAccent}38`);
      dustAura.addColorStop(0.55, `${cGlow}1a`);
      dustAura.addColorStop(1, "transparent");
      ctx.fillStyle = dustAura;
      ctx.beginPath();
      ctx.ellipse(0, 12, 340, 185, 0, 0, Math.PI * 2);
      ctx.fill();
      for (let w = 0; w < 10; w++) {
        const wy = -155 + w * 34;
        const depth = 0.45 + (w % 3) * 0.25;
        const wg = ctx.createLinearGradient(-350, wy, 350, wy);
        wg.addColorStop(0, "transparent");
        wg.addColorStop(0.32, `${w % 2 === 0 ? cAccent : cGlow}44`);
        wg.addColorStop(0.55, w % 3 === 0 ? "#fef3c7cc" : cAccent);
        wg.addColorStop(0.8, `${cGlow}33`);
        wg.addColorStop(1, "transparent");
        ctx.strokeStyle = wg;
        ctx.lineWidth = 1.6 + depth * 2.2;
        ctx.beginPath();
        for (let x = -350; x <= 350; x += 16) {
          const y = wy + Math.sin(x * 0.014 - t * (2.4 + depth) + w * 0.9) * (20 + depth * 14);
          if (x === -350) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
      for (let g = 0; g < 38; g++) {
        const depth = 0.4 + (g % 3) * 0.3;
        const gx = ((((g * 79 + t * (190 + depth * 110)) % 720) + 720) % 720) - 360;
        const gy = -165 + ((g * 47) % 330) + Math.sin(t * 2.2 + g) * 16;
        const streakLen = 14 + depth * 24;
        const sg = ctx.createLinearGradient(gx - streakLen, gy, gx, gy);
        sg.addColorStop(0, "transparent");
        sg.addColorStop(1, g % 4 === 0 ? "#ffffffcc" : cGlow);
        ctx.strokeStyle = sg;
        ctx.lineWidth = 1.1 + depth * 0.9;
        ctx.beginPath();
        ctx.moveTo(gx - streakLen, gy + 2);
        ctx.lineTo(gx, gy);
        ctx.stroke();
      }
      ctx.restore();
    } else if (animId === "anim_lantern_swing" || animId === "swaying_kandil") {
      // Yükseltme #103: Osmanlı Camii Kandili & Hacimsel Çift Katmanlı Nur Hâlesi
      const sway = Math.sin(t * 1.35) * 0.085;
      ctx.rotate(sway);
      // Zincir baklaları
      ctx.strokeStyle = `${cAccent}cc`;
      ctx.lineWidth = 3.5;
      for (let lk = -350; lk < -92; lk += 18) {
        ctx.beginPath();
        ctx.ellipse(0, lk + 9, 4.5, 9, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      // Geniş hacimsel dış aura
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const outerHalo = ctx.createRadialGradient(0, 12, 12, 0, 12, 230);
      outerHalo.addColorStop(0, "#ffffff99");
      outerHalo.addColorStop(0.28, `${cAccent}66`);
      outerHalo.addColorStop(0.65, `${cGlow}24`);
      outerHalo.addColorStop(1, "transparent");
      ctx.fillStyle = outerHalo;
      ctx.beginPath();
      ctx.arc(0, 12, 230, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      // Yükseltme #154: Yuvarlatılmış Osmanlı kandil tacı & parıltılı siperlik
      ctx.fillStyle = cAccent;
      ctx.beginPath();
      ctx.arc(0, -72, 46, Math.PI, 0);
      ctx.fill();
      ctx.beginPath();
      ctx.roundRect(-54, -75, 108, 9, 4.5);
      ctx.fill();
      ctx.beginPath();
      ctx.moveTo(-24, 102);
      ctx.lineTo(24, 102);
      ctx.lineTo(0, 142);
      ctx.closePath();
      ctx.fill();
      // Cam fanus & kafes çizgileri
      const glassGrad = ctx.createRadialGradient(0, 10, 6, 0, 12, 92);
      glassGrad.addColorStop(0, "#ffffff");
      glassGrad.addColorStop(0.38, cAccent);
      glassGrad.addColorStop(0.8, `${cGlow}55`);
      glassGrad.addColorStop(1, "rgba(15,23,42,0.35)");
      ctx.fillStyle = glassGrad;
      ctx.beginPath();
      ctx.ellipse(0, 14, 70, 90, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#fef3c7cc";
      ctx.lineWidth = 2.6;
      ctx.stroke();
      [-28, 28].forEach((ribX) => {
        ctx.beginPath();
        ctx.moveTo(0, -72);
        ctx.quadraticCurveTo(ribX * 2.1, 14, 0, 104);
        ctx.stroke();
      });
      // Canlı iç alev
      const flameH = 44 + Math.sin(t * 14) * 6 + (isSpeaking ? 10 : 0);
      ctx.fillStyle = "#fffbeb";
      ctx.beginPath();
      ctx.moveTo(0, -flameH);
      ctx.quadraticCurveTo(22, 10, 0, 30);
      ctx.quadraticCurveTo(-22, 10, 0, -flameH);
      ctx.fill();
    } else if (animId === "anim_candle_flame") {
      // Yükseltme #103: Hacimsel Şamdan, Işık Geçiren Balmumu & Çift Çekirdekli Alev
      const waxGrad = ctx.createLinearGradient(-40, 10, 40, 185);
      waxGrad.addColorStop(0, "#fef3c7");
      waxGrad.addColorStop(0.35, "#f8fafc");
      waxGrad.addColorStop(1, "#cbd5e1");
      ctx.fillStyle = waxGrad;
      ctx.beginPath();
      ctx.roundRect(-38, 10, 76, 176, [12, 12, 4, 4]);
      ctx.fill();
      // Şamdan tabağı
      const baseG = ctx.createLinearGradient(-86, 185, 86, 185);
      baseG.addColorStop(0, `${cAccent}88`);
      baseG.addColorStop(0.5, "#fef3c7");
      baseG.addColorStop(1, `${cAccent}88`);
      ctx.fillStyle = baseG;
      ctx.beginPath();
      ctx.roundRect(-84, 184, 168, 18, 9);
      ctx.fill();
      const sway = Math.sin(t * 5.2) * 7;
      const fh = 82 + Math.sin(t * 13) * 9 + (isSpeaking ? 9 : 0);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const fg = ctx.createRadialGradient(sway * 0.4, -26, 4, sway * 0.4, -26, 175);
      fg.addColorStop(0, "#ffffff");
      fg.addColorStop(0.26, "#fde047cc");
      fg.addColorStop(0.6, `${cAccent}44`);
      fg.addColorStop(1, "transparent");
      ctx.fillStyle = fg;
      ctx.beginPath();
      ctx.arc(sway * 0.4, -26, 175, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#fb923ccc";
      ctx.beginPath();
      ctx.moveTo(sway, -fh - 10);
      ctx.quadraticCurveTo(36, -8, 0, 12);
      ctx.quadraticCurveTo(-36, -8, sway, -fh - 10);
      ctx.fill();
      ctx.fillStyle = "#fffbeb";
      ctx.beginPath();
      ctx.moveTo(sway * 0.7, -fh + 14);
      ctx.quadraticCurveTo(20, -6, 0, 8);
      ctx.quadraticCurveTo(-20, -6, sway * 0.7, -fh + 14);
      ctx.fill();
      ctx.restore();
    } else if (animId === "anim_prism_rainbow") {
      // Yükseltme #101: Hacimsel Kristal Prizma & Additive 6 Tayf Yelpazesi
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.fillStyle = "rgba(186, 230, 253, 0.14)";
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(0, -145);
      ctx.lineTo(150, 112);
      ctx.lineTo(-150, 112);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      const inG = ctx.createLinearGradient(-360, 40, -65, -20);
      inG.addColorStop(0, "transparent");
      inG.addColorStop(1, "#ffffff");
      ctx.strokeStyle = inG;
      ctx.lineWidth = 8;
      ctx.beginPath();
      ctx.moveTo(-360, 40);
      ctx.lineTo(-65, -20);
      ctx.stroke();
      const colors = ["#f87171", "#fb923c", "#facc15", "#4ade80", "#38bdf8", "#a78bfa"];
      colors.forEach((col, i) => {
        const rg = ctx.createLinearGradient(55, -20 + i * 8, 360, -85 + i * 40);
        rg.addColorStop(0, col);
        rg.addColorStop(1, "transparent");
        ctx.strokeStyle = rg;
        ctx.lineWidth = 10;
        ctx.beginPath();
        ctx.moveTo(55, -20 + i * 8);
        ctx.lineTo(360, -85 + i * 40);
        ctx.stroke();
      });
      ctx.restore();
    } else if (animId === "anim_light_path") {
      // Yükseltme #101: Sinematik Sırat-ı Müstakîm Işık Koridoru & Çift Kemer Kapısı
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const pg = ctx.createLinearGradient(0, -148, 0, 228);
      pg.addColorStop(0, "#ffffff");
      pg.addColorStop(0.45, `${cAccent}99`);
      pg.addColorStop(1, "transparent");
      ctx.fillStyle = pg;
      ctx.beginPath();
      ctx.moveTo(-28, -148);
      ctx.lineTo(28, -148);
      ctx.lineTo(250, 228);
      ctx.lineTo(-250, 228);
      ctx.closePath();
      ctx.fill();
      for (let g = 0; g < 2; g++) {
        ctx.strokeStyle = g === 0 ? "#ffffff" : cAccent;
        ctx.lineWidth = 4 - g;
        ctx.beginPath();
        ctx.arc(0, -142, 68 + g * 24, Math.PI, 0);
        ctx.stroke();
      }
      ctx.restore();
    } else if (animId === "anim_smoke_dissolve") {
      // Yükseltme #157: Çok Loblu Aralanan Vesvese Perdesi & Doğan 6-Huzmeli Şafak Prizması
      const partOffset = p * 190;
      const dawnReveal = Math.min(1, 0.22 + p * 0.95);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const sg = ctx.createRadialGradient(0, 0, 8, 0, 0, 235 * dawnReveal);
      sg.addColorStop(0, "#ffffff");
      sg.addColorStop(0.28, cGlow);
      sg.addColorStop(0.58, `${cAccent}77`);
      sg.addColorStop(1, "transparent");
      ctx.fillStyle = sg;
      ctx.beginPath();
      ctx.arc(0, 0, 235 * dawnReveal, 0, Math.PI * 2);
      ctx.fill();
      for (let ray = 0; ray < 6; ray++) {
        const ra = (ray * Math.PI) / 3 + t * 0.16;
        const rg = ctx.createLinearGradient(0, 0, Math.cos(ra) * 225, Math.sin(ra) * 225);
        rg.addColorStop(0, "#ffffff88");
        rg.addColorStop(0.5, `${cAccent}44`);
        rg.addColorStop(1, "transparent");
        ctx.strokeStyle = rg;
        ctx.lineWidth = 10 * dawnReveal;
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(Math.cos(ra) * 225 * dawnReveal, Math.sin(ra) * 225 * dawnReveal);
        ctx.stroke();
      }
      for (let m = 0; m < 18; m++) {
        const ma = m * 1.37 + t * 0.45;
        const mr = (24 + (m % 5) * 32) * dawnReveal;
        ctx.fillStyle = m % 2 === 0 ? "#ffffffcc" : `${cGlow}cc`;
        ctx.beginPath();
        ctx.arc(Math.cos(ma) * mr, Math.sin(ma) * mr - p * 18, 2.2 + (m % 2), 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
      const cloudAlpha = Math.max(0.18, 0.86 - p * 0.55);
      for (const side of [-1, 1]) {
        for (let lobe = 0; lobe < 3; lobe++) {
          const lx = side * (72 + partOffset + lobe * 34);
          const ly = (lobe - 1) * 46 + Math.sin(t * 1.1 + lobe) * 8;
          const lr = 112 - lobe * 14;
          const smG = ctx.createRadialGradient(lx, ly, 10, lx, ly, lr);
          smG.addColorStop(0, `rgba(7, 10, 20, ${cloudAlpha.toFixed(2)})`);
          smG.addColorStop(0.6, `rgba(15, 23, 42, ${(cloudAlpha * 0.52).toFixed(2)})`);
          smG.addColorStop(1, "transparent");
          ctx.fillStyle = smG;
          ctx.beginPath();
          ctx.arc(lx, ly, lr, 0, Math.PI * 2);
          ctx.fill();
        }
      }
    } else if (animId === "anim_prayer_beads") {
      // Yükseltme #101: 3B Işıltılı 33'lü Kehribar Tesbih & Altın İmame
      const totalBeads = 33;
      const activeBead = Math.floor(p * totalBeads);
      ctx.strokeStyle = `${cAccent}44`;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.ellipse(0, 0, 162, 138, 0, 0, Math.PI * 2);
      ctx.stroke();
      for (let b = 0; b < totalBeads; b++) {
        const a = (b / totalBeads) * Math.PI * 2 - Math.PI / 2;
        const bx = Math.cos(a) * 162;
        const by = Math.sin(a) * 138;
        const isCurr = b === activeBead;
        const br = isCurr ? 14 : b <= activeBead ? 9.5 : 8;
        if (isCurr) {
          const halo = ctx.createRadialGradient(bx, by, 2, bx, by, 34);
          halo.addColorStop(0, "#ffffff");
          halo.addColorStop(0.45, `${cAccent}99`);
          halo.addColorStop(1, "transparent");
          ctx.fillStyle = halo;
          ctx.beginPath();
          ctx.arc(bx, by, 34, 0, Math.PI * 2);
          ctx.fill();
        }
        const bg = ctx.createRadialGradient(bx - 3, by - 3, 1, bx, by, br);
        bg.addColorStop(0, "#ffffff");
        bg.addColorStop(0.45, b <= activeBead ? cAccent : "rgba(148,163,184,0.45)");
        bg.addColorStop(1, "rgba(15,23,42,0.85)");
        ctx.fillStyle = bg;
        ctx.beginPath();
        ctx.arc(bx, by, br, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.fillStyle = cAccent;
      ctx.beginPath();
      ctx.roundRect(-7, -192, 14, 46, 6);
      ctx.fill();
    } else if (animId === "anim_chains_break") {
      // Yükseltme #101: Parçalanıp Altın Nura Çözülen Esaret Zincirleri & Kıvılcım Patlaması
      const gap = 18 + p * 105;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const burst = ctx.createRadialGradient(0, 0, 4, 0, 0, 56 + p * 85);
      burst.addColorStop(0, "#ffffff");
      burst.addColorStop(0.4, `${cAccent}88`);
      burst.addColorStop(1, "transparent");
      ctx.fillStyle = burst;
      ctx.beginPath();
      ctx.arc(0, 0, 56 + p * 85, 0, Math.PI * 2);
      ctx.fill();
      for (let s = 0; s < 14; s++) {
        const sa = (s * Math.PI) / 7 + t * 2;
        const sr = 24 + p * 110;
        ctx.fillStyle = s % 2 === 0 ? "#ffffff" : "#fef08a";
        ctx.beginPath();
        ctx.arc(Math.cos(sa) * sr, Math.sin(sa) * sr, 3.8, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
      ctx.strokeStyle = cGlow;
      ctx.lineWidth = 7;
      for (let c = 0; c < 3; c++) {
        ctx.beginPath();
        ctx.roundRect(-245 + c * 64 - gap, -24, 54, 48, 20);
        ctx.roundRect(gap + c * 64, -24, 54, 48, 20);
        ctx.stroke();
      }
    } else if (animId === "anim_footsteps") {
      // Yükseltme #101: Ufka Doğru Parlayan 7 Menzil Işık Noktası (hanefî zarafetinde soyut yürüyüş izleri)
      const stepsCount = 7;
      const visibleSteps = Math.max(2, Math.ceil(p * stepsCount));
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let s = 0; s < visibleSteps; s++) {
        const sy = 168 - s * 48;
        const sx = (s % 2 === 0 ? -30 : 30) + Math.sin(s * 0.6) * 18;
        const scale = 1 - s * 0.08;
        const sg = ctx.createRadialGradient(sx, sy, 2, sx, sy, 34 * scale);
        sg.addColorStop(0, s === visibleSteps - 1 ? "#ffffff" : cGlow);
        sg.addColorStop(0.5, `${cAccent}66`);
        sg.addColorStop(1, "transparent");
        ctx.fillStyle = sg;
        ctx.beginPath();
        ctx.ellipse(sx, sy, 28 * scale, 16 * scale, 0, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    } else if (animId === "anim_scale_balance" || animId === "mizan_scale") {
      // Yükseltme #103: Altın Adalet Mizanı & Additive Denge Hâlesi (p:0->1 dengeye oturuş)
      const tilt = Math.sin(t * 1.55) * 0.13 * (1 - p * 0.65);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const mzGlow = ctx.createRadialGradient(0, -140, 8, 0, -140, 175);
      mzGlow.addColorStop(0, `${cGlow}48`);
      mzGlow.addColorStop(0.55, `${cAccent}18`);
      mzGlow.addColorStop(1, "transparent");
      ctx.fillStyle = mzGlow;
      ctx.beginPath();
      ctx.arc(0, -140, 175, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      const pillarG = ctx.createLinearGradient(-10, -205, 10, 195);
      pillarG.addColorStop(0, "#fef3c7");
      pillarG.addColorStop(0.5, cAccent);
      pillarG.addColorStop(1, "#b45309");
      ctx.strokeStyle = pillarG;
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.moveTo(0, -206);
      ctx.lineTo(0, 190);
      ctx.stroke();
      ctx.fillStyle = pillarG;
      ctx.beginPath();
      ctx.roundRect(-96, 184, 192, 16, 8);
      ctx.fill();
      ctx.save();
      ctx.translate(0, -150);
      ctx.rotate(tilt);
      ctx.strokeStyle = "#fef3c7";
      ctx.lineWidth = 5.5;
      ctx.beginPath();
      ctx.moveTo(-206, 0);
      ctx.lineTo(206, 0);
      ctx.stroke();
      [-206, 206].forEach((kx, idx) => {
        ctx.save();
        ctx.translate(kx, 0);
        ctx.rotate(-tilt);
        ctx.strokeStyle = `${cAccent}dd`;
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(-48, 120);
        ctx.moveTo(0, 0);
        ctx.lineTo(0, 120);
        ctx.moveTo(0, 0);
        ctx.lineTo(48, 120);
        ctx.stroke();
        ctx.fillStyle = idx === 0 ? `${cAccent}dd` : `${cGlow}dd`;
        ctx.beginPath();
        ctx.arc(0, 120, 54, 0, Math.PI);
        ctx.fill();
        ctx.strokeStyle = "#fef3c7aa";
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        const pg = ctx.createRadialGradient(0, 114, 4, 0, 114, 52);
        pg.addColorStop(0, "#ffffffaa");
        pg.addColorStop(0.5, `${cAccent}44`);
        pg.addColorStop(1, "transparent");
        ctx.fillStyle = pg;
        ctx.beginPath();
        ctx.arc(0, 114, 52, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
        ctx.restore();
      });
      ctx.restore();
    } else if (animId === "anim_heart_ecg" || animId === "anim_kintsugi_heart_heal" || animId === "beating_heart_ecg") {
      // Yükseltme #103: Kintsugi Altın Onarımlı Zikir Nabzı & Additive Işık Hâlesi
      const pulse = 1 + (isSpeaking ? 0.08 : 0.035) * Math.sin(t * 7.5);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const hAura = ctx.createRadialGradient(0, -15, 10, 0, -15, 215 * pulse);
      hAura.addColorStop(0, `${cGlow}55`);
      hAura.addColorStop(0.45, `${cAccent}28`);
      hAura.addColorStop(1, "transparent");
      ctx.fillStyle = hAura;
      ctx.beginPath();
      ctx.arc(0, -15, 215 * pulse, 0, Math.PI * 2);
      ctx.fill();
      ctx.save();
      ctx.scale(pulse, pulse);
      ctx.strokeStyle = cAccent;
      ctx.lineWidth = 5;
      ctx.beginPath();
      ctx.moveTo(0, 96);
      ctx.bezierCurveTo(-158, -10, -168, -148, -76, -148);
      ctx.bezierCurveTo(-24, -148, 0, -96, 0, -70);
      ctx.bezierCurveTo(0, -96, 24, -148, 76, -148);
      ctx.bezierCurveTo(168, -148, 158, -10, 0, 96);
      ctx.stroke();
      ctx.fillStyle = `${cAccent}2e`;
      ctx.fill();
      if (animId === "anim_kintsugi_heart_heal") {
        // Altın Kintsugi şifa damarı
        ctx.strokeStyle = "#fef08a";
        ctx.lineWidth = 3.2;
        ctx.beginPath();
        ctx.moveTo(0, -68);
        ctx.lineTo(-22, -18);
        ctx.lineTo(18, 22);
        ctx.lineTo(0, 92);
        ctx.stroke();
      }
      ctx.restore();
      // Yükseltme #162: Çift Geçişli Additive Zikir Nabzı EKG Dalgası & Hareketli Işık Ucu
      for (const pass of [0, 1]) {
        ctx.strokeStyle = pass === 0 ? `${cGlow}66` : "#ffffff";
        ctx.lineWidth = pass === 0 ? 10 : 3.4;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.beginPath();
        for (let x = -320; x <= 320; x += 5) {
          const phase = (((x + t * 250) % 220) + 220) % 220;
          let y = 0;
          if (phase > 80 && phase < 95) y = -18;
          else if (phase >= 95 && phase < 105) y = 22;
          else if (phase >= 105 && phase < 118) y = -94;
          else if (phase >= 118 && phase < 130) y = 36;
          else if (phase >= 145 && phase < 170) y = -22;
          if (x === -320) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
      const pulseOrbX = (((t * 170) % 640) + 640) % 640 - 320;
      const orbG = ctx.createRadialGradient(pulseOrbX, 0, 2, pulseOrbX, 0, 32);
      orbG.addColorStop(0, "#ffffff");
      orbG.addColorStop(0.4, cGlow);
      orbG.addColorStop(1, "transparent");
      ctx.fillStyle = orbG;
      ctx.beginPath();
      ctx.arc(pulseOrbX, 0, 32, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    } else if (animId === "anim_spectrum_bars" || animId === "dual_wing_spectrum") {
      // Yükseltme #102: Additive Yuvarlatılmış Çift Kanat Ses Spektrumu
      const bars = 28;
      const barSpacing = 14;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let b = 0; b < bars; b++) {
        const amp = isSpeaking
          ? 24 + Math.abs(Math.sin(t * 10 + b * 0.45)) * 135 * (1 - b / (bars * 1.25))
          : 12 + Math.abs(Math.sin(t * 3 + b * 0.3)) * 30;
        const barG = ctx.createLinearGradient(0, -amp, 0, amp);
        barG.addColorStop(0, "transparent");
        barG.addColorStop(0.5, b % 3 === 0 ? "#ffffff" : cAccent);
        barG.addColorStop(1, "transparent");
        ctx.fillStyle = barG;
        ctx.beginPath();
        ctx.roundRect(8 + b * barSpacing, -amp, 8, amp * 2, 4);
        ctx.roundRect(-8 - (b + 1) * barSpacing, -amp, 8, amp * 2, 4);
        ctx.fill();
      }
      ctx.restore();
    } else if (animId === "anim_compass") {
      // Yükseltme #102: Altın Kıble Pusulası & Dengeye Oturan İğne (additive hâle + 8 yön çentiği)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const cg = ctx.createRadialGradient(0, 0, 8, 0, 0, 195);
      cg.addColorStop(0, `${cGlow}44`);
      cg.addColorStop(1, "transparent");
      ctx.fillStyle = cg;
      ctx.beginPath();
      ctx.arc(0, 0, 195, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = cAccent;
      ctx.lineWidth = 4.5;
      ctx.beginPath();
      ctx.arc(0, 0, 168, 0, Math.PI * 2);
      ctx.stroke();
      for (let d = 0; d < 8; d++) {
        const a = (d * Math.PI) / 4;
        ctx.strokeStyle = d % 2 === 0 ? "#ffffff" : `${cGlow}88`;
        ctx.lineWidth = d % 2 === 0 ? 3 : 1.5;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * 145, Math.sin(a) * 145);
        ctx.lineTo(Math.cos(a) * 168, Math.sin(a) * 168);
        ctx.stroke();
      }
      const needleAngle = -Math.PI / 4 + Math.sin(t * 3) * Math.max(0.03, (1 - p) * 0.45);
      ctx.rotate(needleAngle);
      ctx.fillStyle = cAccent;
      ctx.beginPath();
      ctx.moveTo(0, -142);
      ctx.lineTo(18, 0);
      ctx.lineTo(-18, 0);
      ctx.closePath();
      ctx.fill();
      ctx.fillStyle = "rgba(255,255,255,0.55)";
      ctx.beginPath();
      ctx.moveTo(0, 142);
      ctx.lineTo(18, 0);
      ctx.lineTo(-18, 0);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    } else if (animId === "anim_door_opening") {
      // Yükseltme #122: p:0->1 İki Yana Aralanan Rahmet Kapısı Kanatları & Dışarı Taşan Altın Nur Huzmesi
      const openAmt = Math.min(1, Math.max(0.06, p * 1.15));
      const leafSlide = openAmt * 112;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const sg = ctx.createRadialGradient(0, 12, 10, 0, 12, 110 + openAmt * 155);
      sg.addColorStop(0, "#ffffff");
      sg.addColorStop(0.38, `${cGlow}${openAmt > 0.45 ? "cc" : "77"}`);
      sg.addColorStop(0.72, `${cAccent}44`);
      sg.addColorStop(1, "transparent");
      ctx.fillStyle = sg;
      ctx.beginPath();
      ctx.arc(0, 12, 110 + openAmt * 155, 0, Math.PI * 2);
      ctx.fill();
      for (let ray = -2; ray <= 2; ray++) {
        ctx.fillStyle = `${ray % 2 === 0 ? cGlow : "#ffffff"}${openAmt > 0.3 ? "2c" : "12"}`;
        ctx.beginPath();
        ctx.moveTo(ray * 12, -72);
        ctx.lineTo(ray * 84 * openAmt - 26, 210);
        ctx.lineTo(ray * 84 * openAmt + 26, 210);
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();
      ctx.strokeStyle = cAccent;
      ctx.lineWidth = 4.5;
      ctx.beginPath();
      ctx.moveTo(-148, 175);
      ctx.lineTo(-148, -42);
      ctx.quadraticCurveTo(0, -202, 148, -42);
      ctx.lineTo(148, 175);
      ctx.stroke();
      // Yükseltme #153: Düz dikdörtgen kapı blokları yerine kavisli oymalı mabet kapısı kanatları & pirinç tokmak halkası
      for (const side of [-1, 1]) {
        const doorX = side < 0 ? -136 : leafSlide;
        const doorW = Math.max(18, 134 - leafSlide);
        const panelG = ctx.createLinearGradient(doorX, -42, doorX + doorW, 173);
        panelG.addColorStop(0, "rgba(19, 28, 52, 0.92)");
        panelG.addColorStop(0.5, "rgba(10, 16, 32, 0.94)");
        panelG.addColorStop(1, "rgba(24, 20, 14, 0.9)");
        ctx.fillStyle = panelG;
        ctx.strokeStyle = `${cGlow}cc`;
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.roundRect(doorX, -42, doorW, 215, side < 0 ? [12, 4, 4, 4] : [4, 12, 4, 4]);
        ctx.fill();
        ctx.stroke();
        if (doorW > 32) {
          const knockerX = side < 0 ? doorX + doorW - 18 : doorX + 18;
          ctx.strokeStyle = `${cAccent}ee`;
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.arc(knockerX, 66, 9, 0, Math.PI * 2);
          ctx.stroke();
        }
      }
    } else if (animId === "anim_shield_arrows") {
      // Yükseltme #122: Konsantrik Koruma Kalkanı & Işığa Çözülen Gölge Okları
      const pulseSh = 1 + Math.sin(t * 2.4) * 0.04;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let ring = 0; ring < 3; ring++) {
        const rr = (128 + ring * 44) * pulseSh;
        ctx.strokeStyle = ring === 0 ? "#ffffffcc" : ring === 1 ? `${cAccent}aa` : `${cGlow}55`;
        ctx.lineWidth = 4.2 - ring * 1.1;
        ctx.beginPath();
        ctx.arc(0, 10, rr, Math.PI * 1.08, Math.PI * 1.92);
        ctx.stroke();
      }
      for (let a = 0; a < 5; a++) {
        const ang = -Math.PI * 0.82 + a * (Math.PI * 0.64 / 4);
        const travel = (p * 1.45 + a * 0.16) % 1;
        const rHead = 285 - travel * 115;
        const ax = Math.cos(ang) * rHead;
        const ay = 10 + Math.sin(ang) * rHead;
        const deflect = rHead <= 185 ? 1 - (185 - rHead) / 30 : 1;
        if (deflect > 0.08) {
          ctx.strokeStyle = `rgba(248, 113, 113, ${(0.78 * deflect).toFixed(2)})`;
          ctx.lineWidth = 3;
          ctx.beginPath();
          ctx.moveTo(ax, ay);
          ctx.lineTo(ax + Math.cos(ang) * 46, ay + Math.sin(ang) * 46);
          ctx.stroke();
        }
        const impX = Math.cos(ang) * 165;
        const impY = 10 + Math.sin(ang) * 165;
        const spkR = 16 + Math.sin(t * 6 + a) * 6;
        const spG = ctx.createRadialGradient(impX, impY, 1, impX, impY, spkR);
        spG.addColorStop(0, "#ffffff");
        spG.addColorStop(0.45, cGlow);
        spG.addColorStop(1, "transparent");
        ctx.fillStyle = spG;
        ctx.beginPath();
        ctx.arc(impX, impY, spkR, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    } else if (animId === "anim_open_book_glow" || animId === "open_mushaf_rahle") {
      // Yükseltme #102: Nurlu Açık Mushaf & Yükselen Hikmet Huzmesi (rahle + parlayan sayfalar)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const bgGlow = ctx.createRadialGradient(0, -55, 10, 0, -55, 220);
      bgGlow.addColorStop(0, "#ffffff");
      bgGlow.addColorStop(0.35, `${cGlow}66`);
      bgGlow.addColorStop(1, "transparent");
      ctx.fillStyle = bgGlow;
      ctx.beginPath();
      ctx.arc(0, -55, 220, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      ctx.strokeStyle = cAccent;
      ctx.lineWidth = 4.5;
      ctx.fillStyle = "rgba(18, 24, 42, 0.92)";
      ctx.beginPath();
      ctx.moveTo(0, 42);
      ctx.quadraticCurveTo(-110, 18, -214, 45);
      ctx.lineTo(-192, -112);
      ctx.quadraticCurveTo(-100, -138, 0, -106);
      ctx.quadraticCurveTo(100, -138, 192, -112);
      ctx.lineTo(214, 45);
      ctx.quadraticCurveTo(110, 18, 0, 42);
      ctx.fill();
      ctx.stroke();
      // Sayfa altın satır parıltıları
      for (let ln = 0; ln < 4; ln++) {
        const y = -82 + ln * 26;
        ctx.strokeStyle = `${cGlow}66`;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(-160, y);
        ctx.lineTo(-24, y + 6);
        ctx.moveTo(24, y + 6);
        ctx.lineTo(160, y);
        ctx.stroke();
      }
      ctx.strokeStyle = cAccent;
      ctx.lineWidth = 5;
      ctx.beginPath();
      ctx.moveTo(-140, 48);
      ctx.lineTo(95, 185);
      ctx.moveTo(140, 48);
      ctx.lineTo(-95, 185);
      ctx.stroke();
    } else if (animId === "anim_ship_waves") {
      // Yükseltme #158: Mehtaplı Denizde Süzülen Kavisli Hidayet Gemisi (omurga gövdesi + çift rüzgârlı latin yelkeni + pruva feneri + 5 kostik dalga)
      ctx.save();
      const sway = Math.sin(t * 1.35) * 0.055;
      const heave = Math.sin(t * 1.9) * 5;
      ctx.translate(0, heave);
      ctx.rotate(sway);
      // Ufuk mehtap / fener halesi
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const wakeGlow = ctx.createRadialGradient(-20, -35, 14, -20, -35, 220);
      wakeGlow.addColorStop(0, `${cGlow}55`);
      wakeGlow.addColorStop(0.5, `${cAccent}22`);
      wakeGlow.addColorStop(1, "transparent");
      ctx.fillStyle = wakeGlow;
      ctx.beginPath();
      ctx.arc(-20, -35, 220, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      // Kavisli ahşap omurga gövdesi
      const hullG = ctx.createLinearGradient(-155, 18, 155, 108);
      hullG.addColorStop(0, "#78350f");
      hullG.addColorStop(0.35, cAccent);
      hullG.addColorStop(0.65, cGlow);
      hullG.addColorStop(1, "#451a03");
      ctx.fillStyle = hullG;
      ctx.beginPath();
      ctx.moveTo(-152, 22);
      ctx.quadraticCurveTo(0, 48, 156, 16);
      ctx.quadraticCurveTo(132, 92, 86, 102);
      ctx.lineTo(-92, 102);
      ctx.quadraticCurveTo(-136, 88, -152, 22);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = "#fde68acc";
      ctx.lineWidth = 2.4;
      ctx.stroke();
      // Güverte yatay altın şerit
      ctx.beginPath();
      ctx.moveTo(-134, 48);
      ctx.quadraticCurveTo(0, 68, 136, 44);
      ctx.stroke();
      // Çift serenli ana direk ve rüzgârla şişen latin yelkenler
      ctx.strokeStyle = "#fef3c7";
      ctx.lineWidth = 4.2;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(-12, 42);
      ctx.lineTo(-12, -192);
      ctx.moveTo(58, 38);
      ctx.lineTo(58, -126);
      ctx.stroke();
      const billow = Math.sin(t * 2.1) * 9;
      const sailG = ctx.createLinearGradient(-12, -182, 130, 18);
      sailG.addColorStop(0, "#ffffffe6");
      sailG.addColorStop(0.5, `${cGlow}d4`);
      sailG.addColorStop(1, `${cAccent}aa`);
      ctx.fillStyle = sailG;
      ctx.beginPath();
      ctx.moveTo(-6, -184);
      ctx.quadraticCurveTo(118 + billow, -88, 68, 20);
      ctx.quadraticCurveTo(22, 6, -6, 22);
      ctx.closePath();
      ctx.fill();
      ctx.beginPath();
      ctx.moveTo(62, -120);
      ctx.quadraticCurveTo(154 + billow * 0.7, -56, 128, 14);
      ctx.quadraticCurveTo(88, 6, 62, 18);
      ctx.closePath();
      ctx.fill();
      // Pruva feneri & su üstü sıcak akis
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const lanG = ctx.createRadialGradient(-146, 12, 2, -146, 12, 34);
      lanG.addColorStop(0, "#ffffff");
      lanG.addColorStop(0.4, "#fde047");
      lanG.addColorStop(1, "transparent");
      ctx.fillStyle = lanG;
      ctx.beginPath();
      ctx.arc(-146, 12, 34, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      ctx.restore();
      // 5 katmanlı kostik dalga uyanışı
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let w = 0; w < 5; w++) {
        const yBase = 96 + w * 20;
        const wg = ctx.createLinearGradient(-260, yBase, 260, yBase);
        wg.addColorStop(0, "transparent");
        wg.addColorStop(0.5, w % 2 === 0 ? "#ffffff99" : `${cGlow}cc`);
        wg.addColorStop(1, "transparent");
        ctx.strokeStyle = wg;
        ctx.lineWidth = Math.max(1.2, 3.2 - w * 0.45);
        ctx.beginPath();
        for (let x = -250; x <= 250; x += 18) {
          const y = yBase + Math.sin(x * 0.028 + t * (2.6 + w * 0.3) + w) * (7 - w * 0.7);
          if (x === -250) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
      ctx.restore();
    } else if (animId === "anim_tree_growth" || animId === "anim_seed_sprout") {
      // Yükseltme #121: p:0->1 kademeli kök salıp dal-yaprak açan Tayyibe Ağacı (statik çubuk yerine organik büyüme)
      const grow = Math.min(1, Math.max(0.08, p * 1.18));
      const trunkP = Math.min(1, grow / 0.5);
      const branchP = Math.min(1, Math.max(0, (grow - 0.22) / 0.55));
      const bloomP = Math.min(1, Math.max(0, (grow - 0.45) / 0.55));
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const canopy = ctx.createRadialGradient(0, -90, 14, 0, -90, 95 + bloomP * 105);
      canopy.addColorStop(0, `rgba(255, 255, 255, ${(0.18 + bloomP * 0.42).toFixed(3)})`);
      canopy.addColorStop(0.38, `${cAccent}${bloomP > 0.5 ? "77" : "44"}`);
      canopy.addColorStop(1, "transparent");
      ctx.fillStyle = canopy;
      ctx.beginPath();
      ctx.arc(0, -90, 95 + bloomP * 105, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      ctx.strokeStyle = cAccent;
      ctx.lineCap = "round";
      ctx.lineWidth = 9;
      ctx.beginPath();
      ctx.moveTo(0, 175);
      ctx.lineTo(0, 175 - 199 * trunkP);
      ctx.stroke();
      if (branchP > 0.02) {
        const sway = Math.sin(t * 1.4) * 5 * bloomP;
        ctx.lineWidth = 5;
        ctx.beginPath();
        ctx.moveTo(0, 28);
        ctx.quadraticCurveTo(-48 * branchP, 28 - 46 * branchP, (-92 + sway) * branchP, 28 - 110 * branchP);
        ctx.moveTo(0, 12);
        ctx.quadraticCurveTo(48 * branchP, 12 - 40 * branchP, (92 + sway) * branchP, 12 - 104 * branchP);
        ctx.moveTo(0, -24);
        ctx.quadraticCurveTo(-24 * branchP, -24 - 56 * branchP, (-48 + sway) * branchP, -24 - 114 * branchP);
        ctx.moveTo(0, -24);
        ctx.quadraticCurveTo(24 * branchP, -24 - 56 * branchP, (48 + sway) * branchP, -24 - 114 * branchP);
        ctx.stroke();
      }
      if (bloomP > 0.03) {
        const tips: [number, number][] = [[-92, -82], [92, -92], [-48, -138], [48, -138], [0, -158]];
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        tips.forEach(([txp, typ], idx) => {
          const r = 12 + bloomP * 24 + Math.sin(t * 2.2 + idx) * 3;
          const lg = ctx.createRadialGradient(txp, typ, 1, txp, typ, r);
          lg.addColorStop(0, "#ffffffcc");
          lg.addColorStop(0.45, idx % 2 === 0 ? cGlow : cAccent);
          lg.addColorStop(1, "transparent");
          ctx.fillStyle = lg;
          ctx.beginPath();
          ctx.arc(txp, typ, r, 0, Math.PI * 2);
          ctx.fill();
        });
        ctx.restore();
      }
    } else if (animId === "anim_rising_lanterns" || animId === "anim_fireflies_swarm") {
      // Yükseltme #103: Göğe Yükselen 16 Additive Dilek Kandili & Parıltı Kuyrukları
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let k = 0; k < 16; k++) {
        const kx = ((k * 137) % 740) - 370 + Math.sin(t * 0.9 + k) * 28;
        const ky = 250 - ((t * 46 + k * 62) % 600);
        const ks = 0.5 + (k % 4) * 0.19;
        ctx.save();
        ctx.translate(kx, ky);
        ctx.scale(ks, ks);
        const haloG = ctx.createRadialGradient(0, 4, 2, 0, 4, 54);
        haloG.addColorStop(0, "#ffffffcc");
        haloG.addColorStop(0.32, `${cAccent}88`);
        haloG.addColorStop(0.7, `${cGlow}24`);
        haloG.addColorStop(1, "transparent");
        ctx.fillStyle = haloG;
        ctx.beginPath();
        ctx.arc(0, 4, 54, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = "#fffbebcc";
        ctx.beginPath();
        ctx.roundRect(-16, -24, 32, 44, 9);
        ctx.fill();
        ctx.restore();
      }
      ctx.restore();
    } else if (animId === "anim_drop_ripples") {
      // Yükseltme #159: Düşen Sedef Rahmet Damlası, Çarpma Kıvılcımı & Çift Katmanlı Su Ayna Halkaları
      const dropPhase = (t * 0.72) % 1;
      const dropY = dropPhase < 0.34 ? -175 + (dropPhase / 0.34) * 215 : 40;
      const splashAmp = dropPhase >= 0.34 ? Math.max(0, 1 - (dropPhase - 0.34) / 0.28) : 0;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const poolGlow = ctx.createRadialGradient(0, 42, 12, 0, 42, 285);
      poolGlow.addColorStop(0, `${cGlow}38`);
      poolGlow.addColorStop(0.55, `${cAccent}1c`);
      poolGlow.addColorStop(1, "transparent");
      ctx.fillStyle = poolGlow;
      ctx.beginPath();
      ctx.ellipse(0, 42, 285, 102, 0, 0, Math.PI * 2);
      ctx.fill();
      if (dropPhase < 0.36) {
        const dropGrad = ctx.createRadialGradient(0, dropY - 4, 2, 0, dropY, 18);
        dropGrad.addColorStop(0, "#ffffff");
        dropGrad.addColorStop(0.5, cGlow);
        dropGrad.addColorStop(1, `${cAccent}44`);
        ctx.fillStyle = dropGrad;
        ctx.beginPath();
        ctx.moveTo(0, dropY - 24);
        ctx.quadraticCurveTo(13, dropY - 2, 0, dropY + 12);
        ctx.quadraticCurveTo(-13, dropY - 2, 0, dropY - 24);
        ctx.fill();
      }
      if (splashAmp > 0.02) {
        const crown = ctx.createRadialGradient(0, 38, 2, 0, 38, 42 * splashAmp + 8);
        crown.addColorStop(0, "#ffffff");
        crown.addColorStop(0.5, `${cGlow}88`);
        crown.addColorStop(1, "transparent");
        ctx.fillStyle = crown;
        ctx.beginPath();
        ctx.arc(0, 38, 42 * splashAmp + 8, 0, Math.PI * 2);
        ctx.fill();
      }
      for (let r = 0; r < 6; r++) {
        const rp = (t * 0.52 + r * 0.17) % 1;
        ctx.strokeStyle = r % 2 === 0 ? "#ffffffcc" : r % 3 === 0 ? cGlow : cAccent;
        ctx.globalAlpha = (1 - rp) * 0.85;
        ctx.lineWidth = 3.4 * (1 - rp) + 0.9;
        ctx.beginPath();
        ctx.ellipse(0, 42, 16 + rp * 278, 6 + rp * 94, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.restore();
      ctx.globalAlpha = 1;
    } else if (animId === "anim_birds_flock") {
      // Yükseltme #97: Hanefî Fıkhına %100 Uygun V-Nizamı Kılavuz Nur Kervanı (sıfır kuş/canlı figür — saf yıldız ışık kuyrukları)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let b = 0; b < 7; b++) {
        const k = b - 3;
        const bx = k * 72 + Math.sin(t * 1.2 + b) * 14;
        const by = Math.abs(k) * 30 - ((t * 38) % 150) + 35;
        const tail = ctx.createLinearGradient(bx, by, bx - k * 14, by + 58);
        tail.addColorStop(0, k === 0 ? "#ffffff" : cGlow);
        tail.addColorStop(0.45, `${cAccent}88`);
        tail.addColorStop(1, "transparent");
        ctx.strokeStyle = tail;
        ctx.lineWidth = k === 0 ? 4.2 : 2.6;
        ctx.beginPath();
        ctx.moveTo(bx, by);
        ctx.lineTo(bx - k * 14, by + 58);
        ctx.stroke();
        const halo = ctx.createRadialGradient(bx, by, 1, bx, by, k === 0 ? 24 : 15);
        halo.addColorStop(0, "#ffffff");
        halo.addColorStop(0.45, `${cAccent}aa`);
        halo.addColorStop(1, "transparent");
        ctx.fillStyle = halo;
        ctx.beginPath();
        ctx.arc(bx, by, k === 0 ? 24 : 15, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    } else if (animId === "anim_kaaba_tawaf_orbits") {
      // Yükseltme #102: Kâbe-i Muazzama & 7 Additive Tavaf Nur Yörüngesi
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const kHalo = ctx.createRadialGradient(0, -10, 8, 0, -10, 175);
      kHalo.addColorStop(0, "#ffffff88");
      kHalo.addColorStop(0.35, `${cAccent}55`);
      kHalo.addColorStop(1, "transparent");
      ctx.fillStyle = kHalo;
      ctx.beginPath();
      ctx.arc(0, -10, 175, 0, Math.PI * 2);
      ctx.fill();
      for (let r = 1; r <= 7; r++) {
        const rx = 56 + r * 28;
        const ry = 22 + r * 11;
        ctx.strokeStyle = `${cAccent}${r % 2 === 0 ? "88" : "44"}`;
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.ellipse(0, 36, rx, ry, 0, 0, Math.PI * 2);
        ctx.stroke();
        const angle = -t * (1.2 + r * 0.12) + r;
        ctx.fillStyle = "#ffffff";
        ctx.beginPath();
        ctx.arc(Math.cos(angle) * rx, 36 + Math.sin(angle) * ry, 4.8, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
      // Yükseltme #160: Çift Cepheli Perspektif Kâbe-i Muazzama (ipek kisve kıvrımları, altın Hizam, Bâbü'l-Kâbe kapı kemeri & kavisli Hatîm)
      // Ön cephe
      const frontG = ctx.createLinearGradient(-56, -68, 22, 46);
      frontG.addColorStop(0, "#182032");
      frontG.addColorStop(0.45, "#0a0e18");
      frontG.addColorStop(1, "#04060c");
      ctx.fillStyle = frontG;
      ctx.beginPath();
      ctx.moveTo(-56, -64);
      ctx.lineTo(24, -70);
      ctx.lineTo(24, 48);
      ctx.lineTo(-56, 44);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = cGlow;
      ctx.lineWidth = 2.6;
      ctx.stroke();
      // Rükn-i Yemânî derinlik yan cephesi
      const sideG = ctx.createLinearGradient(24, -70, 58, 42);
      sideG.addColorStop(0, "#090d16");
      sideG.addColorStop(1, "#020307");
      ctx.fillStyle = sideG;
      ctx.beginPath();
      ctx.moveTo(24, -70);
      ctx.lineTo(58, -56);
      ctx.lineTo(58, 38);
      ctx.lineTo(24, 48);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = `${cAccent}bb`;
      ctx.lineWidth = 2.0;
      ctx.stroke();
      // Dikey ipek kisve ışık pileleri
      ctx.strokeStyle = "rgba(255,255,255,0.06)";
      ctx.lineWidth = 1.4;
      for (const px of [-38, -18, 2]) {
        ctx.beginPath();
        ctx.moveTo(px, -62);
        ctx.lineTo(px, 42);
        ctx.stroke();
      }
      // Her iki cepheyi saran altın Hizam kuşağı
      const hizamF = ctx.createLinearGradient(-56, -34, 58, -28);
      hizamF.addColorStop(0, cAccent);
      hizamF.addColorStop(0.38, "#fef3c7");
      hizamF.addColorStop(0.7, cAccent);
      hizamF.addColorStop(1, "#92400e");
      ctx.fillStyle = hizamF;
      ctx.beginPath();
      ctx.moveTo(-56, -38);
      ctx.lineTo(24, -42);
      ctx.lineTo(58, -32);
      ctx.lineTo(58, -20);
      ctx.lineTo(24, -29);
      ctx.lineTo(-56, -25);
      ctx.closePath();
      ctx.fill();
      // Mültezem altın Kâbe Kapısı kemeri
      ctx.fillStyle = "#fde68a";
      ctx.beginPath();
      ctx.roundRect(-22, -16, 20, 32, [9, 9, 2, 2]);
      ctx.fill();
      ctx.strokeStyle = "#b45309";
      ctx.lineWidth = 1.6;
      ctx.stroke();
      // Hicr-i İsmâîl Hatîm yarım dairesi (mermer duvar)
      ctx.strokeStyle = `${cAccent}99`;
      ctx.lineWidth = 3.2;
      ctx.beginPath();
      ctx.arc(-84, 14, 34, Math.PI * 0.52, Math.PI * 1.48);
      ctx.stroke();
    } else if (animId === "anim_calligraphy_pen_stroke") {
      // Yükseltme #102: Çift Geçişli Additive Altın Vav/Hilâl Hat Kavisi
      const endAng = 0.2 + Math.PI * 1.45 * Math.min(1, p * 1.2 + 0.2);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (const pass of [0, 1]) {
        ctx.strokeStyle = pass === 0 ? `${cAccent}66` : cGlow;
        ctx.lineWidth = pass === 0 ? 18 : 7;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.arc(0, -10, 122, 0.2, endAng);
        ctx.stroke();
      }
      const px = Math.cos(endAng) * 122;
      const py = -10 + Math.sin(endAng) * 122;
      const tipG = ctx.createRadialGradient(px, py, 2, px, py, 32);
      tipG.addColorStop(0, "#ffffff");
      tipG.addColorStop(0.45, cAccent);
      tipG.addColorStop(1, "transparent");
      ctx.fillStyle = tipG;
      ctx.beginPath();
      ctx.arc(px, py, 32, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    } else if (animId === "anim_astrolabe_celestial_rings") {
      // Yükseltme #102: Altın Usturlab Gök Halkaları (additive + merkez yıldızı)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      [178, 132, 86].forEach((rad, i) => {
        ctx.save();
        ctx.rotate(t * (i % 2 === 0 ? 0.45 : -0.65) + i);
        ctx.strokeStyle = i === 0 ? cAccent : i === 1 ? cGlow : "#ffffff";
        ctx.lineWidth = 4 - i * 0.7;
        ctx.beginPath();
        ctx.ellipse(0, 0, rad, rad * 0.68, 0.3 * i, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      });
      const ag = ctx.createRadialGradient(0, 0, 2, 0, 0, 52);
      ag.addColorStop(0, "#ffffff");
      ag.addColorStop(0.45, cAccent);
      ag.addColorStop(1, "transparent");
      ctx.fillStyle = ag;
      ctx.beginPath();
      ctx.arc(0, 0, 52, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    } else if (animId === "anim_lotus_bloom_water") {
      // Yükseltme #102: Su Üstünde Işıldayarak Açılan Nilüfer Çiçeği (additive taç yapraklar + merkez nuru)
      const petals = 8;
      const openFactor = 0.45 + 0.55 * Math.sin(p * Math.PI * 0.5 + 0.3);
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let i = 0; i < petals; i++) {
        const a = ((i - (petals - 1) / 2) / petals) * Math.PI * 0.9 * openFactor;
        ctx.save();
        ctx.rotate(a);
        ctx.fillStyle = i % 2 === 0 ? `${cAccent}88` : `${cGlow}66`;
        ctx.strokeStyle = "#ffffffaa";
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(0, 40);
        ctx.quadraticCurveTo(-44, -55, 0, -142);
        ctx.quadraticCurveTo(44, -55, 0, 40);
        ctx.fill();
        ctx.stroke();
        ctx.restore();
      }
      ctx.restore();
    } else if (animId === "anim_arch_light_corridor") {
      // Yükseltme #102: Sonsuzluğa Açılan Nurlu Revak Koridoru (additive 5 derinlik kemeri)
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let k = 0; k < 5; k++) {
        const sc = 0.3 + ((k * 0.2 + p * 0.38) % 1) * 0.92;
        ctx.save();
        ctx.scale(sc, sc);
        ctx.strokeStyle = k % 2 === 0 ? cAccent : cGlow;
        ctx.globalAlpha = Math.max(0, 1.1 - sc * 0.75);
        ctx.lineWidth = 4.5;
        ctx.beginPath();
        ctx.moveTo(-182, 182);
        ctx.lineTo(-182, -42);
        ctx.quadraticCurveTo(0, -224, 182, -42);
        ctx.lineTo(182, 182);
        ctx.stroke();
        ctx.restore();
      }
      ctx.restore();
      ctx.globalAlpha = 1;
    } else if (animId === "anim_feather_float_ink") {
      // Yükseltme #103: Süzülen Altın Hat Kalemi & Additive Mürekkep Nur Halkaları
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let r = 0; r < 3; r++) {
        const rr = 34 + ((t * 44 + r * 42) % 128);
        ctx.strokeStyle = cAccent;
        ctx.globalAlpha = Math.max(0, 0.7 - rr / 165);
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.ellipse(0, 108, rr, rr * 0.28, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
      ctx.translate(Math.sin(t * 1.5) * 26, Math.cos(t * 1.2) * 12 - 22);
      ctx.rotate(-0.34 + Math.sin(t * 1.3) * 0.08);
      const qGrad = ctx.createLinearGradient(0, -135, 0, 112);
      qGrad.addColorStop(0, "#ffffff");
      qGrad.addColorStop(0.55, cAccent);
      qGrad.addColorStop(1, cGlow);
      ctx.fillStyle = `${cAccent}88`;
      ctx.beginPath();
      ctx.moveTo(0, 76);
      ctx.quadraticCurveTo(-50, -18, 0, -136);
      ctx.quadraticCurveTo(50, -18, 0, 76);
      ctx.fill();
      ctx.strokeStyle = qGrad;
      ctx.lineWidth = 4.2;
      ctx.beginPath();
      ctx.moveTo(0, 114);
      ctx.quadraticCurveTo(16, -20, 0, -136);
      ctx.stroke();
      const nibG = ctx.createRadialGradient(0, 112, 2, 0, 112, 26);
      nibG.addColorStop(0, "#ffffff");
      nibG.addColorStop(0.5, cGlow);
      nibG.addColorStop(1, "transparent");
      ctx.fillStyle = nibG;
      ctx.beginPath();
      ctx.arc(0, 112, 26, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    } else if (animId === "anim_mountain_echo_rings") {
      // Yükseltme #146: Çift Katmanlı Sıradağ Zirveleri, Şafak Yamaç Işığı & Additive Zikir Yankı Halkaları
      const mtnG = ctx.createLinearGradient(0, -98, 0, 142);
      mtnG.addColorStop(0, `${cMid}dd`);
      mtnG.addColorStop(0.65, `${cTop}ee`);
      mtnG.addColorStop(1, "transparent");
      ctx.fillStyle = mtnG;
      ctx.strokeStyle = `${cAccent}bb`;
      ctx.lineWidth = 2.8;
      ctx.beginPath();
      ctx.moveTo(-255, 142);
      ctx.quadraticCurveTo(-110, 40, -68, -22);
      ctx.lineTo(0, -98);
      ctx.lineTo(74, -14);
      ctx.quadraticCurveTo(135, 45, 255, 142);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (let r = 0; r < 5; r++) {
        const rad = 42 + ((t * 58 + r * 38) % 190);
        ctx.strokeStyle = r % 2 === 0 ? cGlow : cAccent;
        ctx.globalAlpha = Math.max(0, 1 - rad / 232);
        ctx.lineWidth = 2.6;
        ctx.beginPath();
        ctx.arc(0, -98, rad, Math.PI * 1.08, Math.PI * 1.92);
        ctx.stroke();
      }
      ctx.restore();
      ctx.globalAlpha = 1;
    } else if (animId === "anim_rain_umbrella_shield") {
      // Yükseltme #161: Çok Kaburgalı Emniyet Kubbe Kalkanı, Alem Tepeliği & Kalkan Üzerinden Seken 14 Rahmet Damlacığı
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const domeGlow = ctx.createRadialGradient(0, -40, 14, 0, 12, 228);
      domeGlow.addColorStop(0, "#ffffffaa");
      domeGlow.addColorStop(0.38, `${cAccent}77`);
      domeGlow.addColorStop(0.74, `${cGlow}2a`);
      domeGlow.addColorStop(1, "transparent");
      ctx.fillStyle = domeGlow;
      ctx.beginPath();
      ctx.arc(0, 26, 192, Math.PI, 0);
      ctx.fill();
      for (let k = 0; k < 4; k++) {
        ctx.strokeStyle = k === 0 ? "#ffffffcc" : k % 2 === 1 ? cGlow : cAccent;
        ctx.lineWidth = Math.max(1.5, 4.6 - k * 0.85);
        ctx.beginPath();
        ctx.arc(0, 26, 192 - k * 22, Math.PI, 0);
        ctx.stroke();
      }
      for (const rib of [-0.55, -0.28, 0, 0.28, 0.55]) {
        ctx.strokeStyle = `${cGlow}66`;
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(0, -166);
        ctx.quadraticCurveTo(rib * 210, -82, rib * 340, 26);
        ctx.stroke();
      }
      ctx.strokeStyle = cAccent;
      ctx.lineWidth = 3.2;
      ctx.beginPath();
      ctx.moveTo(0, -166);
      ctx.lineTo(0, -206);
      ctx.stroke();
      ctx.fillStyle = "#fef3c7";
      ctx.beginPath();
      ctx.arc(0, -214, 7, 0, Math.PI * 2);
      ctx.fill();
      for (let rd = 0; rd < 14; rd++) {
        const ang = Math.PI + ((rd + 0.5) / 14) * Math.PI;
        const dropPhase = (t * 0.95 + rd * 0.19) % 1;
        const hitX = Math.cos(ang) * 194;
        const hitY = 26 + Math.sin(ang) * 194;
        const curY = hitY - (1 - dropPhase) * 145;
        ctx.strokeStyle = rd % 2 === 0 ? "#ffffffcc" : cGlow;
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(hitX, curY - 16);
        ctx.lineTo(hitX, curY);
        ctx.stroke();
        if (dropPhase > 0.82) {
          const spR = 8 + (dropPhase - 0.82) * 35;
          const spG = ctx.createRadialGradient(hitX, hitY, 1, hitX, hitY, spR);
          spG.addColorStop(0, "#ffffff");
          spG.addColorStop(1, "transparent");
          ctx.fillStyle = spG;
          ctx.beginPath();
          ctx.arc(hitX, hitY, spR, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.restore();
    } else if (animId === "anim_infinity_light_loop") {
      // Yükseltme #162: Çift Harmonik Lemniskat Nur Kurdelesi, 14-Düğümlü Kuyruklu Işık Akışı & Merkez Aura
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const infAura = ctx.createRadialGradient(0, 0, 10, 0, 0, 165);
      infAura.addColorStop(0, `${cGlow}44`);
      infAura.addColorStop(0.55, `${cAccent}1c`);
      infAura.addColorStop(1, "transparent");
      ctx.fillStyle = infAura;
      ctx.beginPath();
      ctx.arc(0, 0, 165, 0, Math.PI * 2);
      ctx.fill();
      for (const pass of [0, 1]) {
        ctx.strokeStyle = pass === 0 ? `${cAccent}55` : `${cGlow}cc`;
        ctx.lineWidth = pass === 0 ? 13 : 3.2;
        ctx.beginPath();
        for (let a = 0; a <= Math.PI * 2; a += 0.08) {
          const denom = 1 + Math.sin(a) * Math.sin(a);
          const lx = (212 * Math.cos(a)) / denom;
          const ly = (212 * Math.sin(a) * Math.cos(a)) / denom;
          if (a === 0) ctx.moveTo(lx, ly);
          else ctx.lineTo(lx, ly);
        }
        ctx.stroke();
      }
      const headA = t * 2.1;
      for (let tr = 13; tr >= 0; tr--) {
        const ta = headA - tr * 0.14;
        const denomT = 1 + Math.sin(ta) * Math.sin(ta);
        const txP = (212 * Math.cos(ta)) / denomT;
        const tyP = (212 * Math.sin(ta) * Math.cos(ta)) / denomT;
        const fade = (14 - tr) / 14;
        const rTail = 14 + fade * 26;
        const tg = ctx.createRadialGradient(txP, tyP, 1, txP, tyP, rTail);
        tg.addColorStop(0, tr === 0 ? "#ffffff" : `rgba(255,255,255,${(fade * 0.72).toFixed(2)})`);
        tg.addColorStop(0.45, cGlow);
        tg.addColorStop(1, "transparent");
        ctx.fillStyle = tg;
        ctx.beginPath();
        ctx.arc(txP, tyP, rTail, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    } else if (animId === "anim_constellation_connect") {
      // Yükseltme #103: Additive Takımyıldız & Kader Hatları (p:0->1 sırayla parlayan 6 yıldız)
      const pts: [number, number][] = [
        [-185, 62],
        [-96, -72],
        [-8, 16],
        [86, -98],
        [188, -22],
        [132, 98],
      ];
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const segs = Math.min(pts.length - 1, Math.max(1, Math.floor((0.25 + p * 0.85) * (pts.length - 1))));
      ctx.strokeStyle = `${cAccent}cc`;
      ctx.lineWidth = 3.2;
      ctx.beginPath();
      for (let i = 0; i <= segs; i++) {
        const [px, py] = pts[i];
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.stroke();
      pts.forEach(([px, py], i) => {
        const r = 10 + Math.sin(t * 3.1 + i) * 3;
        const sg = ctx.createRadialGradient(px, py, 1, px, py, r * 3.2);
        sg.addColorStop(0, "#ffffff");
        sg.addColorStop(0.35, i % 2 === 0 ? cGlow : cAccent);
        sg.addColorStop(1, "transparent");
        ctx.fillStyle = sg;
        ctx.beginPath();
        ctx.arc(px, py, r * 3.2, 0, Math.PI * 2);
        ctx.fill();
      });
      ctx.restore();
    } else if (animId === "anim_calligraphy_sweep_bar") {
      // Yükseltme #154: Dikdörtgen tarama kutusu yerine dikey yumuşak radyal nur süpürmesi & kavisli mısra satırı
      const sweepX = 250 - Math.min(1, Math.max(0, p * 1.1)) * 500;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.strokeStyle = `${cAccent}66`;
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.moveTo(-255, -54);
      ctx.quadraticCurveTo(0, -62, 255, -54);
      ctx.moveTo(-255, 54);
      ctx.quadraticCurveTo(0, 46, 255, 54);
      ctx.stroke();
      const sweepHalo = ctx.createRadialGradient(sweepX, 0, 4, sweepX, 0, 118);
      sweepHalo.addColorStop(0, "#ffffffcc");
      sweepHalo.addColorStop(0.32, `${cAccent}bb`);
      sweepHalo.addColorStop(0.7, `${cGlow}38`);
      sweepHalo.addColorStop(1, "transparent");
      ctx.fillStyle = sweepHalo;
      ctx.beginPath();
      ctx.ellipse(sweepX, 0, 62, 128, 0, 0, Math.PI * 2);
      ctx.fill();
      const spineG = ctx.createLinearGradient(sweepX, -108, sweepX, 108);
      spineG.addColorStop(0, "transparent");
      spineG.addColorStop(0.5, "#ffffff");
      spineG.addColorStop(1, "transparent");
      ctx.strokeStyle = spineG;
      ctx.lineWidth = 2.8;
      ctx.beginPath();
      ctx.moveTo(sweepX, -108);
      ctx.lineTo(sweepX, 108);
      ctx.stroke();
      for (let d = 0; d < 12; d++) {
        const dx = sweepX + 14 + ((d * 27) % 145);
        const dy = Math.sin(t * 4.2 + d * 1.7) * 62;
        ctx.fillStyle = d % 2 === 0 ? "#ffffff" : cGlow;
        ctx.beginPath();
        ctx.arc(dx, dy, 2.5 + (d % 3), 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    } else if (animId === "anim_ayet_rosette_glow") {
      // Yükseltme #103: Çift Katlı Dönen Altın Rub el Hizb Âyet Gülü & Additive Hâle
      const pulse = 1 + Math.sin(t * 2.5) * 0.055;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.scale(pulse, pulse);
      const rg = ctx.createRadialGradient(0, 0, 10, 0, 0, 165);
      rg.addColorStop(0, "#ffffffaa");
      rg.addColorStop(0.35, `${cAccent}77`);
      rg.addColorStop(0.7, `${cGlow}22`);
      rg.addColorStop(1, "transparent");
      ctx.fillStyle = rg;
      ctx.beginPath();
      ctx.arc(0, 0, 165, 0, Math.PI * 2);
      ctx.fill();
      // Yükseltme #163: Pahlı (roundRect) Selçuklu Rub el Hizb Âyet Gülü & Mücevher Çekirdek
      ctx.save();
      ctx.rotate(t * 0.14);
      ctx.strokeStyle = cAccent;
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.roundRect(-76, -76, 152, 152, 12);
      ctx.stroke();
      ctx.rotate(Math.PI / 4);
      ctx.strokeStyle = cGlow;
      ctx.beginPath();
      ctx.roundRect(-76, -76, 152, 152, 12);
      ctx.stroke();
      ctx.restore();
      ctx.save();
      ctx.rotate(-t * 0.22);
      ctx.strokeStyle = "#fef3c7cc";
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      ctx.roundRect(-48, -48, 96, 96, 8);
      ctx.stroke();
      ctx.rotate(Math.PI / 4);
      ctx.beginPath();
      ctx.roundRect(-48, -48, 96, 96, 8);
      ctx.stroke();
      ctx.restore();
      ctx.beginPath();
      ctx.arc(0, 0, 26, 0, Math.PI * 2);
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 2.6;
      ctx.stroke();
      ctx.restore();
    } else if (!renderExtraVisualAnimation(ctx, animId, sc)) {
      // Yükseltme #103: Hacimsel Hilâl & Zühre / Güneş Tutulması Korona Halkası (additive)
      const isEclipse = animId === "anim_eclipse_reveal";
      const isCrescentMoon = animId === "anim_crescent_moon";
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const outerHalo = ctx.createRadialGradient(0, 0, 68, 0, 0, 230);
      outerHalo.addColorStop(0, isEclipse ? "#ffffffaa" : `${cAccent}55`);
      outerHalo.addColorStop(0.45, `${cGlow}26`);
      outerHalo.addColorStop(1, "transparent");
      ctx.fillStyle = outerHalo;
      ctx.beginPath();
      ctx.arc(0, 0, 230, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      if (isEclipse) {
        ctx.fillStyle = cAccent;
        ctx.beginPath();
        ctx.arc(0, 0, 116, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = cTop;
        ctx.beginPath();
        ctx.arc(10, -6, 99, 0, Math.PI * 2);
        ctx.fill();
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        const diaG = ctx.createRadialGradient(-88, -68, 2, -88, -68, 48);
        diaG.addColorStop(0, "#ffffff");
        diaG.addColorStop(0.4, cGlow);
        diaG.addColorStop(1, "transparent");
        ctx.fillStyle = diaG;
        ctx.beginPath();
        ctx.arc(-88, -68, 48, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      } else {
        // Arka bulutsuları delmeyen gerçek kavisli Hilâl yolu (Yükseltme #163)
        const cresG = ctx.createLinearGradient(-114, -100, 90, 100);
        cresG.addColorStop(0, "#fef3c7");
        cresG.addColorStop(0.55, cAccent);
        cresG.addColorStop(1, cGlow);
        ctx.fillStyle = cresG;
        ctx.beginPath();
        ctx.arc(0, 0, 114, 0.22 * Math.PI, 1.44 * Math.PI);
        ctx.bezierCurveTo(-18, -72, -32, 32, 88, 72);
        ctx.closePath();
        ctx.fill();
      }
      if (isCrescentMoon) {
        const twinkle = 0.72 + 0.28 * Math.sin(t * 2.6 + sc.seed);
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        ctx.translate(64, -36);
        ctx.rotate(t * 0.14);
        ctx.fillStyle = "#ffffff";
        ctx.globalAlpha = twinkle;
        ctx.beginPath();
        for (let i = 0; i < 10; i++) {
          const r = i % 2 === 0 ? 20 : 7;
          const a = (i * Math.PI) / 5 - Math.PI / 2;
          if (i === 0) ctx.moveTo(Math.cos(a) * r, Math.sin(a) * r);
          else ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r);
        }
        ctx.closePath();
        ctx.fill();
        ctx.restore();
      }
    }
      ctx.restore();
    }

    ctx.restore(); // Uzak arka plan + kamera (depth=0)

    // ------------------------------------------------------------------------
    // KATMAN C (Yükseltme #113 + Faz 3 · Görev #22): Ön-Plan 2.5D Parçacık Paralaksı (camRig.near)
    // Ön plandaki zerreler/damlalar storyboard derinlik ölçeğine göre arka plandan hızlı akar.
    // ------------------------------------------------------------------------
    ctx.save();
    ctx.translate(W * 0.5 + camRig.near.panX, H * 0.5 + camRig.near.panY);
    ctx.scale(camRig.near.zoom, camRig.near.zoom);
    if (camRig.near.rotDeg !== 0) {
      ctx.rotate((camRig.near.rotDeg * Math.PI) / 180);
    }
    ctx.translate(-W * 0.5, -H * 0.5);
    renderParticleAtmosphere(ctx, spec.particleMode, W, H, t, p, spec.palette, particles);
    ctx.globalAlpha = 1;
    ctx.restore();

    // ------------------------------------------------------------------------
    // KATMAN D (Sinema Motoru Yükseltmesi #135 + #164 + Sinema Görevi #2): Renk-Uyumlu 35mm Optik Sinema Bitişi
    // Fotoğrafik "screen" harmanlama ile neon beyaz/yeşil aşırı pozlama (overexposure) engellenir
    // ------------------------------------------------------------------------
    ctx.save();
    ctx.globalCompositeOperation = "screen";
    const safeGlow = /^#[0-9a-f]{6}$/i.test(cGlow) ? cGlow : "#fbbf24";
    const safeAccent = /^#[0-9a-f]{6}$/i.test(cAccent) ? cAccent : "#f59e0b";
    const opticalBreath = 1 + 0.04 * Math.sin(t * 2.1);
    const isCenterText = textZone === "center";
    const anamorphicGlow = ctx.createRadialGradient(W * 0.5, H * 0.14, 40, W * 0.5, H * 0.14, W * 0.82 * opticalBreath);
    anamorphicGlow.addColorStop(0, isCenterText ? `${safeGlow}10` : isSpeaking ? `${safeGlow}1c` : `${safeGlow}12`);
    anamorphicGlow.addColorStop(0.55, isCenterText ? `${safeAccent}06` : isSpeaking ? `${safeAccent}0e` : `${safeAccent}07`);
    anamorphicGlow.addColorStop(1, "transparent");
    ctx.fillStyle = anamorphicGlow;
    ctx.fillRect(0, 0, W, H);

    if (isSpeaking && !isCenterText) {
      const voiceBloom = ctx.createRadialGradient(W * 0.5, H * 0.42, 30, W * 0.5, H * 0.42, W * 0.46 * opticalBreath);
      voiceBloom.addColorStop(0, `${safeAccent}0d`);
      voiceBloom.addColorStop(1, "transparent");
      ctx.fillStyle = voiceBloom;
      ctx.beginPath();
      ctx.arc(W * 0.5, H * 0.42, W * 0.46 * opticalBreath, 0, Math.PI * 2);
      ctx.fill();
    }

    // 2. Sahne giriş (p < 0.08) ve çıkış (p > 0.92) palet-uyumlu organik sinematik ışık sızması (kontrollü pozlama)
    const edgeKiss =
      p < 0.08 ? Math.sin((1 - p / 0.08) * Math.PI * 0.5) : p > 0.92 ? Math.sin(((p - 0.92) / 0.08) * Math.PI * 0.5) : 0;
    if (edgeKiss > 0.01) {
      const leakX = p < 0.5 ? W * 0.18 : W * 0.82;
      const kissAlpha1 = Math.min(255, Math.round(edgeKiss * (isCenterText ? 18 : 28))).toString(16).padStart(2, "0");
      const kissAlpha2 = Math.min(255, Math.round(edgeKiss * (isCenterText ? 9 : 14))).toString(16).padStart(2, "0");
      const leakGrad = ctx.createRadialGradient(leakX, H * 0.32, 20, leakX, H * 0.32, W * 0.85);
      leakGrad.addColorStop(0, `${safeGlow}${kissAlpha1}`);
      leakGrad.addColorStop(0.45, `${safeAccent}${kissAlpha2}`);
      leakGrad.addColorStop(1, "transparent");
      ctx.fillStyle = leakGrad;
      ctx.fillRect(0, 0, W, H);

      const streak = ctx.createLinearGradient(0, H * 0.32, W, H * 0.32);
      streak.addColorStop(0, "transparent");
      streak.addColorStop(0.5, `${safeGlow}${kissAlpha2}`);
      streak.addColorStop(1, "transparent");
      ctx.fillStyle = streak;
      ctx.fillRect(0, H * 0.32 - 1.5, W, 3);
    }
    ctx.restore();

    // 3. Merkez kutsal metin / âyet kartlarında fotoğrafik okunabilirlik perdesi (patlamış parlak zeminlerde hat ve meâli korur)
    if (isCenterText) {
      ctx.save();
      const centerVeil = ctx.createRadialGradient(W * 0.5, H * 0.47, 90, W * 0.5, H * 0.47, W * 0.86);
      centerVeil.addColorStop(0, "rgba(3, 7, 16, 0.56)");
      centerVeil.addColorStop(0.62, "rgba(3, 7, 16, 0.42)");
      centerVeil.addColorStop(1, "rgba(3, 7, 16, 0.18)");
      ctx.fillStyle = centerVeil;
      ctx.fillRect(0, 0, W, H);
      ctx.restore();
    }

    // 2A (Faz 1 · Görev #6): 4-Perdeli Sahne İçi Dramatik Akış & Ardışık Sahneler Arası Renk Sıcaklığı / Işık Devamlılık Köprüsü
    drawCinemaContinuityOverlay(ctx, W, H, p, prevPalette, spec.palette, nextPalette, isCenterText);

    // 2B (Yükseltme #145): 35mm Dinamik Optik Çevre Vignette Nefesi (gözü kadraj derinliğinin kalbine toplar)
    ctx.save();
    const vigInnerR = W * (isSpeaking ? 0.34 : 0.3);
    const vigAlpha = isSpeaking ? 0.36 : 0.44;
    const vigGrad = ctx.createRadialGradient(W * 0.5, H * 0.45, vigInnerR, W * 0.5, H * 0.48, H * 0.66);
    vigGrad.addColorStop(0, "transparent");
    vigGrad.addColorStop(0.62, "rgba(2, 4, 10, 0.14)");
    vigGrad.addColorStop(1, `rgba(1, 3, 8, ${vigAlpha.toFixed(2)})`);
    ctx.fillStyle = vigGrad;
    ctx.fillRect(0, 0, W, H);
    ctx.restore();

    // 3. Ultra-ince deterministik 35mm mikro film greni (koyu gradyanlarda renk bantlanmasını önler)
    ctx.save();
    const frameGrainSeed = Math.floor(t * 24) * 1973 + (spec.seed || 17) * 31;
    for (let g = 0; g < 90; g++) {
      const h1 = Math.sin(frameGrainSeed + g * 12.9898) * 43758.5453;
      const h2 = Math.sin(frameGrainSeed + g * 78.233) * 24634.6345;
      const gx = (h1 - Math.floor(h1)) * W;
      const gy = (h2 - Math.floor(h2)) * H;
      ctx.fillStyle = g % 2 === 0 ? "rgba(255,255,255,0.035)" : "rgba(0,0,0,0.045)";
      ctx.fillRect(gx, gy, 2.2, 2.2);
    }
    ctx.restore();
  }, [
    cTop,
    cMid,
    cBot,
    cAccent,
    cGlow,
    bgId,
    animId,
    textZone,
    globalSec,
    sceneProgress,
    isSpeaking,
    particles,
    spec.seed,
    spec.cameraMode,
    spec.particleMode,
    spec.symmetry,
    spec.ringCount,
    spec.palette,
    spec.storyboard,
    spec.actId,
    spec.isQuote,
    prevPalette,
    nextPalette,
  ]);

  return (
    <canvas
      ref={canvasRef}
      width={1080}
      height={1920}
      style={{ width: "100%", height: "100%", display: "block" }}
    />
  );
};

// ============================================================================
// 2. METİN (TEXT) SKILLS KATMANI: 7 KATEGORİ / 25 METİN ANİMASYON MOTORU
// ============================================================================
export const getArabicAyahTypo = (textLen: number): { fontSize: number; lineHeight: number } => {
  const safeLen = Number.isFinite(textLen) ? Math.max(0, textLen) : 0;
  if (safeLen > 380) return { fontSize: 22, lineHeight: 1.65 };
  if (safeLen > 260) return { fontSize: 27, lineHeight: 1.72 };
  if (safeLen > 150) return { fontSize: 32, lineHeight: 1.66 };
  if (safeLen > 85) return { fontSize: 37, lineHeight: 1.62 };
  return { fontSize: 44, lineHeight: 1.62 };
};

const SceneTextEngineOverlay: React.FC<{
  spec: SceneSpec;
  words: WordTiming[];
  activeWordIdx: number;
  sceneFrame: number;
  fps: number;
}> = ({ spec, words, activeWordIdx, sceneFrame, fps }) => {
  const resolvedPalette = resolveScenePalette(spec.palette);
  const [, , , cAccent, cGlow] = resolvedPalette;
  const safeFps = clampFinite(fps, 30, 1, 120);
  const safeSceneFrame = Number.isFinite(sceneFrame) ? Math.max(0, sceneFrame) : 0;
  const engine = spec.textEngine || spec.layoutMode || "word_fade_rise";
  const enter = spring({ frame: safeSceneFrame, fps: safeFps, config: { damping: 16, stiffness: 95 } });
  const currentIdx = Math.max(0, Number.isFinite(activeWordIdx) ? activeWordIdx : -1);

  const extraTextNode = renderExtraTextEngine({
    engine,
    words,
    activeWordIdx,
    sceneFrame: safeSceneFrame,
    fps: safeFps,
    palette: spec.palette,
    sceneIndex: spec.sceneIndex ?? 0,
    sceneCaption: spec.sceneCaption,
    textSkillName: spec.textSkillName,
    arabicText: spec.arabicText,
    ayahNo: spec.ayahNo,
    quoteSource: spec.quoteSource,
    quoteBadge: spec.quoteBadge,
    quoteType: spec.quoteType,
  });
  if (extraTextNode !== null) {
    return <>{extraTextNode}</>;
  }

  // --------------------------------------------------------------------------
  // MOTOR GRUBU 1: Yükseltme #133 — Kutusuz & Hapsiz Optik Sismik Âyet/Hikmet Yazısı
  // (Opak cam kutuları, hap rozetleri, slayt ilerleme çubuğu ve kelime arkası CapCut kutuları kaldırıldı)
  // --------------------------------------------------------------------------
  if (
    engine === "ayet_window" ||
    engine === "hadis_window" ||
    engine === "glass_card_quote" ||
    engine === "parchment_scroll" ||
    engine === "emerald_kitabe" ||
    engine === "floating_arabic_badge"
  ) {
    const isHadith = engine === "hadis_window" || spec.quoteType === "hadith";
    const isParchment = engine === "parchment_scroll";
    const { epigraphTitle, footerLabel } = formatSacredQuoteHeaders({
      isHadith,
      quoteSource: spec.quoteSource,
      quoteBadge: spec.quoteBadge,
      fallbackBadge: isHadith ? "HADÎS-İ ŞERÎF" : isParchment ? "HİKMET FERMANI" : "ÂYET-İ KERÎME",
      fallbackFooter: spec.sceneCaption || "KUR'ÂN-I KERÎM",
    });
    const ruleGrow = interpolate(enter, [0, 1], [12, 86]);

    return (
      <div
        style={{
          position: "absolute",
          top: 472,
          left: 64,
          right: 64,
          transform: `translateY(${interpolate(enter, [0, 1], [28, 0])}px)`,
          opacity: enter,
          background:
            "radial-gradient(ellipse at center, rgba(4, 8, 18, 0.56) 0%, rgba(4, 8, 18, 0.24) 58%, transparent 100%)",
          padding: "36px 28px 34px 28px",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          textAlign: "center",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 16,
            marginBottom: 26,
          }}
        >
          <div style={{ width: ruleGrow, height: 1, background: `linear-gradient(90deg, transparent, ${cAccent})` }} />
          <span
            style={{
              color: "#fef3c7",
              fontSize: 18,
              fontWeight: 800,
              letterSpacing: 4.5,
              textShadow: "0 2px 14px rgba(0,0,0,0.95)",
            }}
          >
            {epigraphTitle}
          </span>
          <div style={{ width: ruleGrow, height: 1, background: `linear-gradient(90deg, ${cAccent}, transparent)` }} />
        </div>

        {/* Yükseltme #181: Motor Grubu 1 içinde de Arapça vahiy hattını Zakirun varsayılan fontu ve Ayet Sonu Gülü ile göster */}
        {spec.arabicText && (
          <div
            dir="rtl"
            style={{
              fontFamily: ZAKIRUN_ARABIC_FONT,
              ...getArabicAyahTypo(spec.arabicText.length),
              unicodeBidi: "plaintext",
              overflowWrap: "anywhere",
              color: "#fef3c7",
              marginBottom: 18,
              opacity: enter,
              textShadow: `0 0 22px ${cAccent}88, 0 4px 18px rgba(0,0,0,0.98)`,
            }}
          >
            {spec.arabicText}{" "}
            {spec.quoteType !== "hadith" && (
              <AyetEndRosette
                ayahNo={resolveAyahNumber(spec.ayahNo, spec.quoteSource)}
                size={spec.arabicText.length > 260 ? 32 : 42}
                color="#fef3c7"
                glowColor={cAccent}
                style={{ marginInlineStart: 10 }}
              />
            )}
          </div>
        )}

        <div
          style={{
            fontSize: words.length > 16 ? 38 : 44,
            lineHeight: 1.56,
            fontWeight: 700,
            color: "#f8fafc",
            fontFamily: "'Georgia', 'Times New Roman', serif",
            marginBottom: 28,
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: "8px 12px",
          }}
        >
          {words.map((w, idx) => {
            const isCurrent = idx === currentIdx;
            const isPast = idx < currentIdx;
            return (
              <span
                key={idx}
                style={{
                  color: isCurrent
                    ? "#fef9c3"
                    : isPast
                    ? "#f8fafc"
                    : "rgba(248,250,252,0.54)",
                  transform: isCurrent ? "scale(1.035)" : "scale(1)",
                  transition: "transform 120ms ease-out",
                  borderBottom: isCurrent ? `2px solid ${cAccent}` : "2px solid transparent",
                  paddingBottom: 2,
                  textShadow: isCurrent
                    ? `0 0 26px ${cAccent}cc, 0 3px 16px rgba(0,0,0,0.98)`
                    : "0 3px 16px rgba(0,0,0,0.96), 0 0 8px rgba(0,0,0,0.9)",
                }}
              >
                {w.w}
              </span>
            );
          })}
        </div>

        {footerLabel && (
          <div
            style={{
              fontSize: 19,
              fontWeight: 700,
              letterSpacing: 3.5,
              color: cAccent,
              textShadow: "0 2px 14px rgba(0,0,0,0.96)",
            }}
          >
            — {footerLabel} —
          </div>
        )}
      </div>
    );
  }

  // --------------------------------------------------------------------------
  // MOTOR GRUBU 1B: ŞABLON 1–8 ÂYET SAHNE TİPOGRAFİSİ — Yükseltme #133
  // (Instagram noktaları, koyu cam duvarlar ve hap rozetler kaldırıldı; sahne arkası 2D sinema tablosu serbest bırakıldı)
  // --------------------------------------------------------------------------
  const isAyetSablon =
    engine === "ayet_kisa_lacivert" ||
    engine === "ayet_nur_mihrab" ||
    engine === "ayet_mushaf_kelime" ||
    engine === "ayet_gunun_ayeti" ||
    engine === "ayet_acik_mushaf" ||
    engine === "ayet_ebru_levha" ||
    engine === "ayet_site_temasi";

  if (isAyetSablon) {
    const resolvedAyahNo = resolveAyahNumber(spec.ayahNo, spec.quoteSource);
    const sourceText =
      spec.quoteSource ||
      (spec.surahName
        ? `${spec.surahName}${spec.ayahNo ? ` · ${spec.ayahNo}. Âyet` : ""}`
        : spec.sceneCaption || "KUR'ÂN-I KERÎM");
    const arabicLine =
      spec.arabicText ||
      (spec.quoteType === "verse" ? "بِسْمِ اللّٰهِ الرَّحْمٰنِ الرَّحِيمِ" : "");
    const rosetteSize = arabicLine.length > 260 ? 32 : arabicLine.length > 120 ? 38 : 44;
    const isLongArabicAyah =
      arabicLine.length > 80 || (spec.arabicWords?.length ?? 0) > 8;
    const arabicTypo = getArabicAyahTypo(arabicLine.length);
    const arWords =
      !isLongArabicAyah && spec.arabicWords && spec.arabicWords.length > 0
        ? spec.arabicWords.slice(0, 8)
        : [];
    const ratio =
      words.length > 0 ? Math.min(1, Math.max(0.08, (currentIdx + 1) / words.length)) : 1;
    const sweepReveal = Math.min(1, Math.max(ratio, sceneFrame / Math.max(1, fps * 2.6)));
    const cornerDraw = interpolate(enter, [0, 1], [16, 54]);

    const renderTrackedWords = (darkPaper = false, softVeilReveal = false) => (
      <div
        style={{
          fontSize: words.length > 14 ? 34 : 39,
          lineHeight: 1.54,
          fontWeight: 700,
          fontFamily: "'Georgia', 'Times New Roman', serif",
          color: darkPaper ? "#1f160c" : "#f8fafc",
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: "7px 11px",
        }}
      >
        {words.map((w, idx) => {
          const isCur = idx === currentIdx;
          const isPast = idx < currentIdx;
          const isUpcomingVeiled = softVeilReveal && idx > currentIdx + 1;
          const activeColor = darkPaper
            ? isCur
              ? "#8b1e24"
              : isPast
              ? "#2b1d0e"
              : "rgba(43,29,14,0.48)"
            : isCur
            ? "#fef9c3"
            : isPast
            ? "#f8fafc"
            : isUpcomingVeiled
            ? "rgba(248,250,252,0.34)"
            : "rgba(248,250,252,0.52)";
          return (
            <span
              key={idx}
              style={{
                color: activeColor,
                borderBottom: isCur
                  ? darkPaper
                    ? "2px solid rgba(139,30,36,0.72)"
                    : `2px solid ${cAccent}`
                  : "2px solid transparent",
                paddingBottom: 2,
                textShadow: darkPaper
                  ? "none"
                  : isCur
                  ? `0 0 24px ${cAccent}cc, 0 3px 14px rgba(0,0,0,0.98)`
                  : "0 3px 15px rgba(0,0,0,0.98), 0 0 8px rgba(0,0,0,0.9)",
              }}
            >
              {w.w}
            </span>
          );
        })}
      </div>
    );

    if (engine === "ayet_mushaf_kelime") {
      // Yükseltme #182: Opak bej parşömen/PowerPoint kutusu kaldırıldı; arka 2D sinema tablosunu kapatmayan şeffaf optik kelime-kelime Vahiy sergisi
      return (
        <div
          style={{
            position: "absolute",
            top: arabicLine.length > 220 ? 310 : 390,
            left: 56,
            right: 56,
            transform: `translateY(${interpolate(enter, [0, 1], [34, 0])}px)`,
            opacity: enter,
            background:
              "radial-gradient(ellipse at center, rgba(4, 8, 20, 0.56) 0%, rgba(4, 8, 20, 0.22) 60%, transparent 100%)",
            padding: "36px 32px 34px 32px",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            textAlign: "center",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 22 }}>
            <span
              style={{
                padding: "4px 14px",
                borderBottom: `1.5px solid ${cAccent}`,
                color: "#fef3c7",
                fontSize: 19,
                fontWeight: 800,
                letterSpacing: 3,
                textShadow: "0 2px 14px rgba(0,0,0,0.96)",
              }}
            >
              {sourceText}
            </span>
            <AyetEndRosette ayahNo={resolvedAyahNo} size={38} color={cAccent} glowColor={cAccent} />
          </div>

          {arWords.length > 0 ? (
            <div
              style={{
                width: "100%",
                display: "flex",
                flexDirection: "row-reverse",
                flexWrap: "wrap",
                justifyContent: "center",
                gap: "14px 16px",
                marginBottom: 26,
                padding: "12px 10px",
              }}
            >
              {arWords.map((aw, idx) => {
                const arActive = idx <= Math.floor(sweepReveal * arWords.length);
                return (
                  <div
                    key={idx}
                    style={{
                      display: "flex",
                      flexDirection: "column",
                      alignItems: "center",
                      minWidth: 92,
                      padding: "6px 10px",
                      borderBottom: arActive ? `2px solid ${cAccent}` : "2px solid transparent",
                    }}
                  >
                    <div
                      style={{
                        fontFamily: ZAKIRUN_ARABIC_FONT,
                        direction: "rtl",
                        fontSize: 38,
                        color: arActive ? "#fef3c7" : "rgba(248,250,252,0.48)",
                        lineHeight: 1.45,
                        textShadow: arActive
                          ? `0 0 20px ${cAccent}88, 0 3px 14px rgba(0,0,0,0.98)`
                          : "0 2px 12px rgba(0,0,0,0.95)",
                      }}
                    >
                      {aw.arapca}
                    </div>
                    <div
                      style={{
                        width: "80%",
                        height: 1.5,
                        background: `linear-gradient(90deg, transparent, ${cAccent}, transparent)`,
                        margin: "4px 0 6px 0",
                      }}
                    />
                    <div
                      style={{
                        fontSize: 18,
                        fontWeight: 700,
                        color: arActive ? cGlow : "rgba(226,232,240,0.52)",
                        textShadow: "0 2px 12px rgba(0,0,0,0.96)",
                      }}
                    >
                      {aw.turkce}
                    </div>
                  </div>
                );
              })}
            </div>
          ) : arabicLine ? (
            <div
              dir="rtl"
              style={{
                width: "100%",
                padding: "4px 12px 14px 12px",
                fontFamily: ZAKIRUN_ARABIC_FONT,
                unicodeBidi: "plaintext",
                ...arabicTypo,
                color: "#fef3c7",
                marginBottom: 18,
                textShadow: `0 0 22px ${cAccent}88, 0 4px 18px rgba(0,0,0,0.98)`,
              }}
            >
              {arabicLine}{" "}
              <AyetEndRosette ayahNo={resolvedAyahNo} size={rosetteSize} color="#fef3c7" glowColor={cAccent} style={{ marginInlineStart: 10 }} />
            </div>
          ) : null}

          {renderTrackedWords(false, false)}
          {(spec.primaryMealSource || spec.mushafPage || (words.length === 0 && spec.primaryMeal)) && (
            <div
              style={{
                marginTop: 14,
                maxWidth: 880,
                fontSize: 19,
                lineHeight: 1.45,
                color: "rgba(226, 232, 240, 0.86)",
                textShadow: "0 2px 10px rgba(0,0,0,0.95)",
              }}
            >
              {words.length === 0 && spec.primaryMeal ? (
                <div style={{ marginBottom: 6 }}>{spec.primaryMeal}</div>
              ) : null}
              <div style={{ fontSize: 13, letterSpacing: 1.2, color: cAccent, opacity: 0.9 }}>
                {[
                  spec.primaryMealSource,
                  spec.mushafPage ? `Sayfa ${spec.mushafPage}` : "",
                  spec.juzNo ? `Cüz ${spec.juzNo}` : "",
                ]
                  .filter(Boolean)
                  .join(" · ")}
              </div>
            </div>
          )}
        </div>
      );
    }

    if (engine === "ayet_acik_mushaf") {
      // Yükseltme #183: Opak bej çift sayfa/PowerPoint kartı kaldırıldı; arka 2D sinema tablosunu açık bırakan optik Vahiy sergisi
      return (
        <div
          style={{
            position: "absolute",
            top: arabicLine.length > 220 ? 310 : 385,
            left: 56,
            right: 56,
            transform: `translateY(${interpolate(enter, [0, 1], [34, 0])}px)`,
            opacity: enter,
            display: "flex",
            flexDirection: "column",
            gap: 16,
            background:
              "radial-gradient(ellipse at center, rgba(4, 9, 20, 0.56) 0%, rgba(4, 9, 20, 0.22) 60%, transparent 100%)",
            padding: "32px 34px 30px 34px",
            textAlign: "center",
          }}
        >
          {/* Üst Vahiy Katmanı: Arapça Hat */}
          <div>
            <div
              style={{
                fontSize: 18,
                fontWeight: 800,
                color: cAccent,
                letterSpacing: 3.5,
                marginBottom: 12,
                textShadow: "0 2px 14px rgba(0,0,0,0.96)",
              }}
            >
              MUSHAF-I ŞERÎF · {sourceText}
            </div>
            <div
              dir="rtl"
              style={{
                fontFamily: ZAKIRUN_ARABIC_FONT,
                unicodeBidi: "plaintext",
                ...arabicTypo,
                color: "#fef3c7",
                textShadow: `0 0 22px ${cAccent}88, 0 4px 18px rgba(0,0,0,0.98)`,
              }}
            >
              {arabicLine || sourceText}{" "}
              <AyetEndRosette ayahNo={resolvedAyahNo} size={rosetteSize} color="#fef3c7" glowColor={cAccent} style={{ marginInlineStart: 10 }} />
            </div>
          </div>

          {/* İnce Altın Ayrım Çizgisi */}
          <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
            <div style={{ flex: 1, height: 1, background: `linear-gradient(90deg, transparent, ${cAccent})` }} />
            <span
              style={{
                color: "#fef3c7",
                fontSize: 18,
                fontWeight: 800,
                letterSpacing: 3,
                textShadow: "0 2px 12px rgba(0,0,0,0.96)",
              }}
            >
              {sourceText}
            </span>
            <div style={{ flex: 1, height: 1, background: `linear-gradient(90deg, ${cAccent}, transparent)` }} />
          </div>

          {/* Alt Katman: Türkçe Meâl */}
          <div style={{ paddingTop: 6 }}>{renderTrackedWords(false, false)}</div>
        </div>
      );
    }

    if (engine === "ayet_nur_mihrab") {
      return (
        <div
          style={{
            position: "absolute",
            top: 465,
            left: 58,
            right: 58,
            transform: `translateY(${interpolate(enter, [0, 1], [28, 0])}px)`,
            opacity: enter,
            background:
              "radial-gradient(ellipse at center, rgba(3, 16, 14, 0.68) 0%, rgba(3, 16, 14, 0.32) 64%, transparent 100%)",
            padding: "42px 34px 32px 34px",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            textAlign: "center",
          }}
        >
          <div
            style={{
              color: "#fde68a",
              fontSize: 18,
              fontWeight: 800,
              letterSpacing: 3.5,
              marginBottom: 20,
              textShadow: "0 2px 14px rgba(0,0,0,0.96)",
            }}
          >
            ─── {sourceText} ───
          </div>

          {arabicLine ? (
            <div style={{ position: "relative", padding: "8px 16px", marginBottom: 20 }}>
              <div
                dir="rtl"
                style={{
                  fontFamily: ZAKIRUN_ARABIC_FONT,
                  unicodeBidi: "plaintext",
                  ...arabicTypo,
                  color: "#fde68a",
                  textShadow: "0 0 28px rgba(251,191,36,0.45), 0 4px 18px rgba(0,0,0,0.98)",
                }}
              >
                {arabicLine}{" "}
                <AyetEndRosette ayahNo={resolvedAyahNo} size={rosetteSize} color="#fde68a" glowColor="rgba(251,191,36,0.45)" style={{ marginInlineStart: 10 }} />
              </div>
              <div
                style={{
                  position: "absolute",
                  bottom: 0,
                  left: `${(1 - sweepReveal) * 50}%`,
                  right: `${(1 - sweepReveal) * 50}%`,
                  height: 1.5,
                  background: "linear-gradient(90deg, transparent, #fde68a, transparent)",
                }}
              />
            </div>
          ) : null}

          {renderTrackedWords(false, true)}
        </div>
      );
    }

    if (engine === "ayet_gunun_ayeti" || engine === "ayet_site_temasi") {
      return (
        <div
          style={{
            position: "absolute",
            top: arabicLine.length > 220 ? 320 : 472,
            left: 58,
            right: 58,
            transform: `translateY(${interpolate(enter, [0, 1], [26, 0])}px)`,
            opacity: enter,
            background:
              "radial-gradient(ellipse at center, rgba(6, 10, 20, 0.56) 0%, rgba(6, 10, 20, 0.22) 62%, transparent 100%)",
            padding: "30px 30px 28px 30px",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            textAlign: "center",
          }}
        >
          <div
            style={{
              color: "#6ee7b7",
              fontSize: 18,
              fontWeight: 800,
              letterSpacing: 3.5,
              marginBottom: 18,
              textShadow: "0 2px 14px rgba(0,0,0,0.96)",
            }}
          >
            ─── {sourceText} ───
          </div>

          {arabicLine ? (
            <div
              dir="rtl"
              style={{
                width: "100%",
                padding: "8px 16px 18px 16px",
                fontFamily: ZAKIRUN_ARABIC_FONT,
                unicodeBidi: "plaintext",
                ...arabicTypo,
                color: "#fef3c7",
                textShadow: "0 0 26px rgba(212,175,55,0.4), 0 4px 18px rgba(0,0,0,0.98)",
              }}
            >
              {arabicLine}{" "}
              <AyetEndRosette ayahNo={resolvedAyahNo} size={rosetteSize} color="#fef3c7" glowColor="rgba(212,175,55,0.45)" style={{ marginInlineStart: 10 }} />
            </div>
          ) : null}

          {renderTrackedWords(false, false)}
          {(spec.primaryMealSource || spec.mushafPage || (words.length === 0 && spec.primaryMeal)) && (
            <div
              style={{
                marginTop: 14,
                maxWidth: 880,
                fontSize: 19,
                lineHeight: 1.45,
                color: "rgba(226, 232, 240, 0.86)",
                textShadow: "0 2px 10px rgba(0,0,0,0.95)",
              }}
            >
              {words.length === 0 && spec.primaryMeal ? (
                <div style={{ marginBottom: 6 }}>{spec.primaryMeal}</div>
              ) : null}
              <div style={{ fontSize: 13, letterSpacing: 1.2, color: cAccent, opacity: 0.9 }}>
                {[
                  spec.primaryMealSource,
                  spec.mushafPage ? `Sayfa ${spec.mushafPage}` : "",
                  spec.juzNo ? `Cüz ${spec.juzNo}` : "",
                ]
                  .filter(Boolean)
                  .join(" · ")}
              </div>
            </div>
          )}
        </div>
      );
    }

    // ayet_kisa_lacivert (Şablon 1) veya ayet_ebru_levha (Şablon 7) — Yükseltme #133: Duvar/kutu olmadan 4 Tezhip köşebentli süzülen sinema sahnesi
    const isEbruLevha = engine === "ayet_ebru_levha";
    return (
      <div
        style={{
          position: "absolute",
          top: 472,
          left: 58,
          right: 58,
          transform: `translateY(${interpolate(enter, [0, 1], [26, 0])}px)`,
          opacity: enter,
          background:
            "radial-gradient(ellipse at center, rgba(6, 10, 24, 0.54) 0%, rgba(6, 10, 24, 0.2) 64%, transparent 100%)",
          padding: "38px 34px 32px 34px",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          textAlign: "center",
        }}
      >
        {/* 4 Altın L-Köşebent (kutu duvarı yok, sahne nefes alır) */}
        {[
          { top: 10, left: 10, bt: 2, bl: 2, br: 0, bb: 0 },
          { top: 10, right: 10, bt: 2, bl: 0, br: 2, bb: 0 },
          { bottom: 10, left: 10, bt: 0, bl: 2, br: 0, bb: 2 },
          { bottom: 10, right: 10, bt: 0, bl: 0, br: 2, bb: 2 },
        ].map((b, bi) => (
          <div
            key={bi}
            style={{
              position: "absolute",
              top: b.top,
              bottom: b.bottom,
              left: b.left,
              right: b.right,
              width: cornerDraw,
              height: cornerDraw,
              borderColor: isEbruLevha ? "rgba(245, 158, 11, 0.8)" : "rgba(253, 230, 138, 0.8)",
              borderStyle: "solid",
              borderTopWidth: b.bt,
              borderLeftWidth: b.bl,
              borderRightWidth: b.br,
              borderBottomWidth: b.bb,
            }}
          />
        ))}

        <div
          style={{
            color: "#fef3c7",
            fontSize: 18,
            fontWeight: 800,
            letterSpacing: 3.5,
            marginBottom: 18,
            textShadow: "0 2px 14px rgba(0,0,0,0.96)",
          }}
        >
          ─── {sourceText} ───
        </div>

        {arabicLine ? (
          <div
            dir="rtl"
            style={{
              fontFamily: ZAKIRUN_ARABIC_FONT,
              unicodeBidi: "plaintext",
              ...arabicTypo,
              color: "#fef3c7",
              marginBottom: 14,
              textShadow: "0 0 26px rgba(212,175,55,0.42), 0 4px 18px rgba(0,0,0,0.98)",
            }}
          >
            {arabicLine}{" "}
            <AyetEndRosette ayahNo={resolvedAyahNo} size={rosetteSize} color="#fef3c7" glowColor="rgba(212,175,55,0.42)" style={{ marginInlineStart: 10 }} />
          </div>
        ) : null}

        <div style={{ color: isEbruLevha ? "rgba(245,158,11,0.75)" : "rgba(212,175,55,0.75)", fontSize: 16, marginBottom: 14, letterSpacing: 6 }}>
          ──── ❖ ────
        </div>

        {renderTrackedWords(false, isEbruLevha)}
      </div>
    );
  }

  // --------------------------------------------------------------------------
  // MOTOR GRUBU 2: DAKTİLO, KAMIŞ KALEM & EL YAZISI — Yükseltme #97: Kutusuz alt 1/3 sinematik yazım (ekran ortasını asla kapatmaz!)
  // --------------------------------------------------------------------------
  if (
    engine === "typewriter_mono" ||
    engine === "reed_pen" ||
    engine === "handwritten_note" ||
    engine === "gold_etch_script" ||
    engine === "ink_wash_brush" ||
    engine === "typewriter_card"
  ) {
    const visibleCount =
      activeWordIdx >= 0
        ? activeWordIdx + 1
        : Math.max(1, Math.floor((sceneFrame / 36) * words.length));
    const typedWords = words.slice(0, visibleCount);
    const cursorBlink = Math.floor(sceneFrame / 8) % 2 === 0;
    const isSerifPen =
      engine === "reed_pen" ||
      engine === "handwritten_note" ||
      engine === "gold_etch_script" ||
      engine === "ink_wash_brush";
    const typeBlur = interpolate(enter, [0, 1], [5, 0]);
    const typeLift = interpolate(enter, [0, 1], [16, 0]);
    const adaptiveTypeFont = words.length > 15 ? 35 : words.length > 10 ? 39 : 43;

    return (
      <div
        style={{
          position: "absolute",
          bottom: REELS_SAFE_ZONE.bottomPx,
          left: REELS_SAFE_ZONE.leftPx,
          right: REELS_SAFE_ZONE.rightPx,
          opacity: enter,
          transform: `translateY(${typeLift.toFixed(1)}px)`,
          filter: typeBlur > 0.2 ? `blur(${typeBlur.toFixed(1)}px)` : "none",
          padding: "8px 16px",
          textAlign: "center",
        }}
      >
        <div
          style={{
            fontSize: adaptiveTypeFont,
            lineHeight: 1.5,
            fontWeight: 700,
            color: "#f8fafc",
            fontFamily: isSerifPen ? "'Georgia', serif" : "'Courier New', monospace",
          }}
        >
          {typedWords.map((w, i) => {
            const isLast = i === typedWords.length - 1;
            return (
              <span
                key={i}
                style={{
                  color: isLast ? "#fef9c3" : "#f8fafc",
                  fontWeight: isLast ? 800 : 600,
                  textShadow: isLast
                    ? `0 0 26px ${cAccent}aa, 0 3px 16px rgba(0,0,0,0.98), 0 0 8px rgba(0,0,0,0.95)`
                    : "0 3px 16px rgba(0,0,0,0.98), 0 0 8px rgba(0,0,0,0.92)",
                }}
              >
                {w.w}{" "}
              </span>
            );
          })}
          <span
            style={{
              display: "inline-block",
              width: 2.5,
              height: "0.86em",
              verticalAlign: "middle",
              marginLeft: 4,
              background: `linear-gradient(180deg, ${cGlow}, ${cAccent})`,
              boxShadow: `0 0 12px ${cAccent}`,
              opacity: cursorBlink ? 0.92 : 0.2,
            }}
          />
        </div>
      </div>
    );
  }

  // --------------------------------------------------------------------------
  // MOTOR GRUBU 3: Yükseltme #123 — Kutusuz Sinematik Aşama & Karşılaştırma Tipografisi
  // Slayt rozetleri ("MENZİL 01", "I. BAKIŞ") ve karanlık kutu duvarları kaldırıldı; saf sinema yazısı sahne üstünde yüzer.
  // --------------------------------------------------------------------------
  if (
    engine === "infographic_steps" ||
    engine === "two_column_compare" ||
    engine === "timeline_milestone" ||
    engine === "infographic_card"
  ) {
    if (engine === "timeline_milestone") {
      const nodes = 3;
      const activeNode = Math.min(nodes - 1, Math.floor((currentIdx / Math.max(1, words.length)) * nodes));
      const tlBlur = interpolate(enter, [0, 1], [5, 0]);
      return (
        <div
          style={{
            position: "absolute",
            bottom: REELS_SAFE_ZONE.bottomPx,
            left: REELS_SAFE_ZONE.leftPx,
            right: REELS_SAFE_ZONE.rightPx,
            opacity: enter,
            filter: tlBlur > 0.2 ? `blur(${tlBlur.toFixed(1)}px)` : "none",
            padding: "8px 16px",
          }}
        >
          {/* Yükseltme #153: TikTok hap çubukları yerine incelen zarif ufuk çizgisi */}
          <div
            style={{
              height: 1,
              width: `${Math.round(38 + ((activeNode + 1) / nodes) * 34)}%`,
              margin: "0 auto 14px",
              background: `linear-gradient(90deg, transparent, ${cAccent}, ${cGlow}, transparent)`,
              opacity: 0.78,
            }}
          />
          <div
            style={{
              fontFamily: "'Georgia', serif",
              fontSize: 38,
              lineHeight: 1.48,
              fontWeight: 700,
              color: "#f8fafc",
              textAlign: "center",
            }}
          >
            {words.map((w, idx) => (
              <span
                key={idx}
                style={{
                  color: idx === currentIdx ? "#fef9c3" : idx < currentIdx ? "#f8fafc" : "rgba(226,232,240,0.52)",
                  marginRight: 10,
                  textShadow: idx === currentIdx
                    ? `0 0 26px ${cAccent}aa, 0 3px 16px rgba(0,0,0,0.98)`
                    : "0 3px 16px rgba(0,0,0,0.98), 0 0 8px rgba(0,0,0,0.92)",
                }}
              >
                {w.w}
              </span>
            ))}
          </div>
        </div>
      );
    }
    if (engine === "two_column_compare" && words.length >= 4) {
      const half = Math.ceil(words.length / 2);
      const leftText = words.slice(0, half).map((w) => w.w).join(" ");
      const rightText = words.slice(half).map((w) => w.w).join(" ");
      const isRightActive = currentIdx >= half;
      const cmpBlur = interpolate(enter, [0, 1], [5, 0]);
      const cmpLift = interpolate(enter, [0, 1], [16, 0]);

      return (
        <div
          style={{
            position: "absolute",
            bottom: REELS_SAFE_ZONE.bottomPx,
            left: REELS_SAFE_ZONE.leftPx,
            right: REELS_SAFE_ZONE.rightPx,
            opacity: enter,
            transform: `translateY(${cmpLift.toFixed(1)}px)`,
            filter: cmpBlur > 0.2 ? `blur(${cmpBlur.toFixed(1)}px)` : "none",
            display: "flex",
            gap: 28,
            alignItems: "center",
          }}
        >
          {[leftText, rightText].map((colText, cIdx) => {
            const activeCol = (cIdx === 0 && !isRightActive) || (cIdx === 1 && isRightActive);
            return (
              <div
                key={cIdx}
                style={{
                  flex: 1,
                  padding: "6px 12px",
                  borderLeft: cIdx === 1 ? `1.5px solid ${cAccent}44` : "none",
                  paddingLeft: cIdx === 1 ? 24 : 12,
                }}
              >
                <div
                  style={{
                    fontFamily: "'Georgia', serif",
                    fontSize: 33,
                    lineHeight: 1.44,
                    fontWeight: activeCol ? 800 : 600,
                    color: activeCol ? "#fef9c3" : "rgba(248, 250, 252, 0.72)",
                    textShadow: activeCol
                      ? `0 0 24px ${cAccent}99, 0 3px 16px rgba(0,0,0,0.98)`
                      : "0 3px 16px rgba(0,0,0,0.96), 0 0 8px rgba(0,0,0,0.9)",
                  }}
                >
                  {colText}
                </div>
              </div>
            );
          })}
        </div>
      );
    }

    const third = Math.max(1, Math.ceil(words.length / 3));
    const steps = [
      words.slice(0, third).map((w) => w.w).join(" "),
      words.slice(third, third * 2).map((w) => w.w).join(" "),
      words.slice(third * 2).map((w) => w.w).join(" "),
    ].filter((s) => s.trim().length > 0);
    const activeStep = currentIdx < third ? 0 : currentIdx < third * 2 ? 1 : 2;
    const stepBlur = interpolate(enter, [0, 1], [5, 0]);
    const stepLift = interpolate(enter, [0, 1], [16, 0]);

    return (
      <div
        style={{
          position: "absolute",
          bottom: REELS_SAFE_ZONE.bottomPx,
          left: REELS_SAFE_ZONE.leftPx,
          right: REELS_SAFE_ZONE.rightPx,
          opacity: enter,
          transform: `translateY(${stepLift.toFixed(1)}px)`,
          filter: stepBlur > 0.2 ? `blur(${stepBlur.toFixed(1)}px)` : "none",
          display: "flex",
          flexDirection: "column",
          gap: 10,
          textAlign: "center",
        }}
      >
        {steps.map((stepText, idx) => {
          const isCurrent = idx === activeStep;
          return (
            <div
              key={idx}
              style={{
                fontFamily: "'Georgia', serif",
                fontSize: isCurrent ? 34 : 30,
                fontWeight: isCurrent ? 800 : 600,
                color: isCurrent ? "#fef9c3" : "rgba(248, 250, 252, 0.62)",
                lineHeight: 1.4,
                textShadow: isCurrent
                  ? `0 0 26px ${cAccent}99, 0 3px 16px rgba(0,0,0,0.98)`
                  : "0 3px 16px rgba(0,0,0,0.96), 0 0 8px rgba(0,0,0,0.9)",
              }}
            >
              {stepText}
            </div>
          );
        })}
      </div>
    );
  }

  // --------------------------------------------------------------------------
  // MOTOR GRUBU 4: ŞİİRSEL DİZE AKIŞI — Yükseltme #96: Kutusuz alt 1/3 sinema şiir dizeleri
  // --------------------------------------------------------------------------
  if (
    engine === "vertical_poem" ||
    engine === "wave_serif_flow" ||
    engine === "dual_horizon_split"
  ) {
    const perLine = words.length > 10 ? 4 : 3;
    const stanzas: WordTiming[][] = [];
    for (let i = 0; i < words.length; i += perLine) {
      stanzas.push(words.slice(i, i + perLine));
    }
    const activeStanza = Math.floor(currentIdx / perLine);
    const poemBlur = interpolate(enter, [0, 1], [5, 0]);
    const poemLift = interpolate(enter, [0, 1], [16, 0]);

    return (
      <div
        style={{
          position: "absolute",
          bottom: REELS_SAFE_ZONE.bottomPx,
          left: REELS_SAFE_ZONE.leftPx,
          right: REELS_SAFE_ZONE.rightPx,
          opacity: enter,
          transform: `translateY(${poemLift.toFixed(1)}px)`,
          filter: poemBlur > 0.2 ? `blur(${poemBlur.toFixed(1)}px)` : "none",
          padding: "12px 16px",
          display: "flex",
          flexDirection: "column",
          gap: 12,
          textAlign: "center",
        }}
      >
        {stanzas.map((st, sIdx) => {
          const isCurr = sIdx === activeStanza;
          const isPast = sIdx < activeStanza;
          return (
            <div
              key={sIdx}
              style={{
                fontSize: isCurr ? 42 : 34,
                fontWeight: isCurr ? 800 : 600,
                fontFamily: "'Georgia', serif",
                fontStyle: "italic",
                color: isCurr ? "#fef9c3" : isPast ? "#f8fafc" : "rgba(255,255,255,0.44)",
                transform: isCurr ? "scale(1.03)" : "scale(1)",
                textShadow: isCurr
                  ? `0 0 28px ${cAccent}99, 0 4px 18px rgba(0,0,0,0.98)`
                  : "0 4px 18px rgba(0,0,0,0.96)",
              }}
            >
              {st.map((w) => w.w).join(" ")}
            </div>
          );
        })}
      </div>
    );
  }

  // --------------------------------------------------------------------------
  // MOTOR GRUBU 5: Yükseltme #134 — Yumuşak Anamorfik Sinema Perdesi (cinematic_letterbox)
  // (Sert çerçeve şeritleri kaldırıldı; optik tüylenen mat maske + ince epigraf çizgisi)
  // --------------------------------------------------------------------------
  if (engine === "cinematic_letterbox") {
    const matteRule = interpolate(enter, [0, 1], [14, 72]);
    const captionTitle = (spec.sceneCaption || "SİNEMATİK TEFEKKÜR").replace(/✦/g, "").trim();
    return (
      <>
        <div
          style={{
            position: "absolute",
            top: 0,
            left: 0,
            right: 0,
            height: 184,
            background: "linear-gradient(180deg, #020409 64%, rgba(2,4,9,0.72) 86%, transparent 100%)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: 14,
            opacity: enter,
          }}
        >
          <div style={{ width: matteRule, height: 1, background: `linear-gradient(90deg, transparent, ${cAccent})` }} />
          <span
            style={{
              color: "#fef3c7",
              fontSize: 18,
              fontWeight: 700,
              letterSpacing: 4.2,
              fontFamily: "'Georgia', serif",
              textShadow: "0 2px 14px rgba(0,0,0,0.95)",
            }}
          >
            {captionTitle}
          </span>
          <div style={{ width: matteRule, height: 1, background: `linear-gradient(90deg, ${cAccent}, transparent)` }} />
        </div>
        <div
          style={{
            position: "absolute",
            bottom: 0,
            left: 0,
            right: 0,
            minHeight: 288,
            background: "linear-gradient(0deg, #020409 68%, rgba(2,4,9,0.78) 88%, transparent 100%)",
            padding: "56px 72px 44px 72px",
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "center",
            gap: "10px 14px",
            textAlign: "center",
            opacity: enter,
          }}
        >
          {words.map((w, idx) => {
            const isCurr = idx === currentIdx;
            const isPast = idx < currentIdx;
            return (
              <span
                key={idx}
                style={{
                  fontSize: 40,
                  fontFamily: "'Georgia', serif",
                  fontWeight: isCurr ? 800 : 600,
                  color: isCurr ? "#fef9c3" : isPast ? "#f8fafc" : "rgba(248,250,252,0.52)",
                  borderBottom: isCurr ? `2px solid ${cAccent}` : "2px solid transparent",
                  paddingBottom: 2,
                  textShadow: isCurr
                    ? `0 0 26px ${cAccent}cc, 0 3px 16px rgba(0,0,0,0.98)`
                    : "0 3px 16px rgba(0,0,0,0.95)",
                }}
              >
                {w.w}
              </span>
            );
          })}
        </div>
      </>
    );
  }

  // --------------------------------------------------------------------------
  // MOTOR GRUBU 6: BELGESEL & EDİTORYAL — Yükseltme #96: Kutusuz, alt 1/3 şeffaf film belgeseli katmanı
  // --------------------------------------------------------------------------
  if (
    engine === "lower_third" ||
    engine === "editorial_keyword" ||
    engine === "karaoke_underline" ||
    engine === "calligraphy_ribbon" ||
    engine === "golden_bracket_frame"
  ) {
    const edBlur = interpolate(enter, [0, 1], [5, 0]);
    const edLift = interpolate(enter, [0, 1], [16, 0]);
    const adaptiveEdFont = words.length > 15 ? 35 : words.length > 10 ? 39 : 43;
    return (
      <div
        style={{
          position: "absolute",
          bottom: REELS_SAFE_ZONE.bottomPx,
          left: REELS_SAFE_ZONE.leftPx,
          right: REELS_SAFE_ZONE.rightPx,
          opacity: enter,
          transform: `translateY(${edLift.toFixed(1)}px)`,
          filter: edBlur > 0.2 ? `blur(${edBlur.toFixed(1)}px)` : "none",
          padding: "8px 16px",
          textAlign: "center",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
        }}
      >
        <div
          style={{
            width: 84,
            height: 2,
            marginBottom: 12,
            background: `linear-gradient(90deg, transparent, ${cAccent}aa, transparent)`,
          }}
        />
        <div
          style={{
            color: cGlow,
            fontSize: 16,
            fontWeight: 700,
            letterSpacing: 3.4,
            marginBottom: 10,
            textShadow: "0 2px 14px rgba(0,0,0,0.98)",
          }}
        >
          {/* Yükseltme #156: Türkçe İ/I uyumsuz CSS uppercase yerine doğrudan toLocaleUpperCase("tr-TR") */}
          {(spec.sceneCaption || spec.textSkillName || "HİKMET & TEFEKKÜR").toLocaleUpperCase("tr-TR")}
        </div>
        <div
          style={{
            fontFamily: "'Georgia', serif",
            fontSize: adaptiveEdFont,
            lineHeight: 1.48,
            fontWeight: 700,
            color: "#f8fafc",
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: "8px 12px",
          }}
        >
          {words.map((w, idx) => {
            const isCurr = idx === currentIdx;
            const isPast = idx < currentIdx;
            return (
              <span
                key={idx}
                style={{
                  color: isCurr ? "#fef9c3" : isPast ? "#f8fafc" : "rgba(226,232,240,0.5)",
                  borderBottom: isCurr ? `2px solid ${cAccent}` : "2px solid transparent",
                  paddingBottom: 2,
                  textShadow: isCurr
                    ? `0 0 26px ${cAccent}aa, 0 3px 16px rgba(0,0,0,0.98), 0 0 8px rgba(0,0,0,0.95)`
                    : "0 3px 16px rgba(0,0,0,0.98), 0 0 8px rgba(0,0,0,0.9)",
                }}
              >
                {w.w}
              </span>
            );
          })}
        </div>
      </div>
    );
  }

  // --------------------------------------------------------------------------
  // MOTOR GRUBU 7: CAPCUT KİNETİK BÜYÜK HARF (MAKS. 2 SAHNE!)
  // --------------------------------------------------------------------------
  if (engine === "capcut_pop" || engine === "capcut_highlighter" || engine === "capcut_kinetic") {
    const chunkStart = Math.floor(currentIdx / 3) * 3;
    const chunkWords = words.slice(chunkStart, chunkStart + 3);
    const popSpring = spring({
      frame: safeSceneFrame % 18,
      fps: safeFps,
      config: { damping: 11, stiffness: 180 },
    });

    return (
      <div
        style={{
          position: "absolute",
          top: 760,
          maxHeight: 720,
          overflow: "hidden",
          left: REELS_SAFE_ZONE.leftPx,
          right: REELS_SAFE_ZONE.rightPx,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          textAlign: "center",
        }}
      >
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            alignItems: "center",
            gap: "14px 18px",
          }}
        >
          {chunkWords.map((cw, i) => {
            const globalIdx = chunkStart + i;
            const isCurrent = globalIdx === currentIdx;
            const upper = String(cw?.w ?? "").toLocaleUpperCase("tr-TR");
            if (engine === "capcut_highlighter" && isCurrent) {
              return (
                <span
                  key={globalIdx}
                  style={{
                    fontSize: 70,
                    fontWeight: 900,
                    color: "#fef08a",
                    letterSpacing: 1.5,
                    borderBottom: `3.5px solid ${cAccent}`,
                    padding: "2px 10px 4px",
                    unicodeBidi: "plaintext",
                    overflowWrap: "anywhere",
                    textShadow: `0 0 34px ${cAccent}, 0 6px 22px rgba(0,0,0,0.98)`,
                    transform: `scale(${interpolate(popSpring, [0, 1], [0.92, 1.06])})`,
                  }}
                >
                  {upper}
                </span>
              );
            }
            return (
              <span
                key={globalIdx}
                style={{
                  fontSize: isCurrent ? 72 : 48,
                  fontWeight: 900,
                  color: isCurrent ? cAccent : "#ffffff",
                  unicodeBidi: "plaintext",
                  overflowWrap: "anywhere",
                  textShadow: isCurrent
                    ? `0 0 32px ${cAccent}, 0 8px 24px #000`
                    : "0 6px 18px #000",
                }}
              >
                {upper}
              </span>
            );
          })}
        </div>
      </div>
    );
  }

  // --------------------------------------------------------------------------
  // MOTOR GRUBU 8: ZARİF & SİNEMATİK MİNİMAL — TAMAMEN KUTUSUZ FİLM ALTYAZISI
  // --------------------------------------------------------------------------
  const liftY = interpolate(enter, [0, 1], [18, 0]);
  const enterBlur = interpolate(enter, [0, 1], [5, 0]);
  return (
    <div
      style={{
        position: "absolute",
        bottom: REELS_SAFE_ZONE.bottomPx,
        left: REELS_SAFE_ZONE.leftPx,
        right: REELS_SAFE_ZONE.rightPx,
        opacity: enter,
        transform: `translateY(${liftY}px)`,
        filter: enterBlur > 0.15 ? `blur(${enterBlur.toFixed(2)}px)` : "none",
        padding: "16px 20px",
        textAlign: "center",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          width: 72,
          height: 2,
          marginBottom: 20,
          background: `linear-gradient(90deg, transparent, ${cAccent}aa, transparent)`,
          opacity: 0.78,
        }}
      />
      <div
        style={{
          fontSize: 44,
          lineHeight: 1.48,
          fontWeight: 700,
          fontFamily: "'Georgia', 'Times New Roman', serif",
          letterSpacing: 0.3,
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: "10px 15px",
        }}
      >
        {words.map((w, idx) => {
          const isCurr = idx === currentIdx;
          const isPast = idx < currentIdx;
          const isBlurEngine = engine === "blur_reveal";
          const isSplitMask = engine === "split_mask_reveal";
          const isNeon = engine === "neon_outline";
          const isSpotlight = engine === "spotlight_focus";
          const isSufiWhirl = engine === "sufi_whirl_fade";
          const isWhisperGlow = engine === "whisper_glow_pulse";
          const whisperPulse = isWhisperGlow ? 0.55 + 0.45 * Math.sin(sceneFrame * 0.14) : 1;
          return (
            <span
              key={idx}
              style={{
                color: isNeon && isCurr ? "#ffffff" : isCurr ? cAccent : isPast ? "#ffffff" : "rgba(248,250,252,0.78)",
                opacity: isSpotlight && !isCurr && !isPast ? 0.66 : isWhisperGlow && isCurr ? whisperPulse : 1,
                filter: (isBlurEngine || isSplitMask) && !isCurr && !isPast ? "blur(1.1px)" : "none",
                WebkitTextStroke: isNeon && isCurr ? `1.5px ${cAccent}` : undefined,
                transform: isCurr
                  ? `translateY(-4px) scale(${isSufiWhirl ? 1.09 : 1.06}) rotate(${isSufiWhirl ? Math.sin(sceneFrame * 0.12) * 1.5 : 0}deg)`
                  : "translateY(0px) scale(1)",
                textShadow: isCurr
                  ? `0 0 ${isNeon ? 38 : 28}px ${cAccent}, 0 4px 18px rgba(0,0,0,0.95)`
                  : "0 4px 16px rgba(0,0,0,0.9)",
              }}
            >
              {w.w}
            </span>
          );
        })}
      </div>
    </div>
  );
};

// ============================================================================
// ANA TEFEKKÜR VİDEO BİLEŞENİ
// ============================================================================
export const TefekkurVideo: React.FC<TefekkurProps> = ({
  slug,
  title,
  words,
  audioDurationSec,
  audioFile,
  enableSfx = false,
  ambientMusicFile,
  cinemaSfxBedFile,
  audioMix,
  sceneSpecs: rawSceneSpecs = [],
}) => {
  // Kalıcı Hanefî Fıkhı Kilidi: bu ana şablon yalnızca anikonik atmosfer & hat üretir.
  const hanefiNonFigurativeLocked = HANEFI_NON_FIGURATIVE_LOCK;
  const frame = useCurrentFrame();
  const { fps: rawFps } = useVideoConfig();
  const fps = clampFinite(rawFps, 30, 1, 120);
  const currentSec = frame / fps;
  const safeSlug =
    typeof slug === "string" ? slug.trim().replace(/^\/+|\/+$/g, "") : "";
  const validSlug =
    safeSlug && !safeSlug.includes("..") && !safeSlug.includes("\\") && !/^[a-zA-Z]+:/.test(safeSlug)
      ? safeSlug
      : "";
  const resolvedAudio =
    resolveSafeStaticAudioPath(audioFile) || (validSlug ? `${validSlug}/ses.wav` : null);
  const resolvedCinemaSfxBed = resolveSafeStaticAudioPath(cinemaSfxBedFile);
  const voiceMixMul = clampFinite(audioMix?.voiceGain, 1, 0.2, 1.6);
  const ambientMixMul = clampFinite(audioMix?.ambientGain, 1, 0, 2);
  const sfxMixMul = clampFinite(audioMix?.sfxGain, 1, 0, 2);
  const hasMasterSfxBed = Boolean(hanefiNonFigurativeLocked && enableSfx && resolvedCinemaSfxBed);

  const safeWords = useMemo(() => sanitizeWordTimings(words), [words]);
  const sceneSpecs = useMemo(
    () =>
      Array.isArray(rawSceneSpecs)
        ? rawSceneSpecs.filter((x): x is SceneSpec => Boolean(x && typeof x === "object"))
        : [],
    [rawSceneSpecs]
  );
  const safeAudioDur = clampFinite(audioDurationSec, 30, 0.5, 3600);
  const scenes = useMemo(
    () => buildScenes(safeWords, fps, safeAudioDur, sceneSpecs),
    [safeWords, fps, safeAudioDur, sceneSpecs]
  );

  const totalVideoFrames = Math.max(150, Math.ceil(safeAudioDur * fps));
  const resolvedAmbient =
    resolveSafeStaticAudioPath(ambientMusicFile) || "sfx/ambient_mystic.wav";
  const ambientFramesPerLoop = Math.max(1, 15 * fps);
  const ambientTileCount = Math.min(
    360,
    Math.max(1, Math.ceil(totalVideoFrames / ambientFramesPerLoop))
  );

  const ambientEnvelope = useMemo(() => {
    // Yükseltme #152: Çok-cümleli Sinematik Fon Müziği Akışı (hece arası kısa boşluklarda pompalanmaz; >=0.55sn gerçek nefes/düşünce duraklarında çiçeklenir)
    const env = new Float32Array(totalVideoFrames);
    for (let i = 0; i < totalVideoFrames; i++) {
      env[i] = 0.12;
    }
    const phraseSpans: Array<[number, number]> = [];
    for (const w of safeWords) {
      const ws = Number(w.s);
      const we = Number(w.e);
      if (!Number.isFinite(ws) || !Number.isFinite(we)) continue;
      if (phraseSpans.length > 0 && ws - phraseSpans[phraseSpans.length - 1][1] < 0.55) {
        phraseSpans[phraseSpans.length - 1][1] = Math.max(phraseSpans[phraseSpans.length - 1][1], we);
      } else {
        phraseSpans.push([ws, we]);
      }
    }
    for (const [ps, pe] of phraseSpans) {
      const sF = Math.max(0, Math.floor((ps - 0.22) * fps));
      const eF = Math.min(totalVideoFrames - 1, Math.ceil((pe + 0.26) * fps));
      for (let i = sF; i <= eF; i++) {
        env[i] = 0.042;
      }
    }
    // Faz 3 · Görev #23: Kritik âyet ve doruk sahneleri öncesinde 0.40 sn dramatik sessizlik çukuru
    for (let sIdx = 1; sIdx < scenes.length; sIdx++) {
      const sp = sceneSpecs[sIdx];
      if (sp?.dramaticPauseBefore) {
        const pauseSec = clampFinite(sp.pauseDurationSec, 0.4, 0, 2.5);
        const endF = Math.min(totalVideoFrames - 1, scenes[sIdx].startFrame);
        const startF = Math.max(0, endF - Math.round(pauseSec * fps));
        for (let i = startF; i <= endF; i++) {
          env[i] = 0.005;
        }
      }
    }
    const smooth = new Float32Array(totalVideoFrames);
    const rad = 12;
    for (let i = 0; i < totalVideoFrames; i++) {
      let sum = 0;
      let cnt = 0;
      const a = Math.max(0, i - rad);
      const b = Math.min(totalVideoFrames - 1, i + rad);
      for (let j = a; j <= b; j++) {
        sum += env[j];
        cnt++;
      }
      const fadeIn = Math.min(1, i / Math.max(1, fps * 0.7));
      const fadeOut = Math.min(1, (totalVideoFrames - 1 - i) / Math.max(1, fps * 1.1));
      smooth[i] = (sum / Math.max(1, cnt)) * fadeIn * fadeOut;
    }
    return smooth;
  }, [safeWords, scenes, sceneSpecs, totalVideoFrames, fps]);

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#04060d",
        fontFamily: "'Inter', 'Segoe UI', sans-serif",
      }}
    >
      <style>{`@font-face { font-family: 'Zakirun'; src: local('Zakirun-Regular'), url('${staticFile("fonts/Zakirun-Regular.ttf")}') format('truetype'), url('${staticFile("fonts/Zakirun.ttf")}') format('truetype'); font-weight: normal; font-style: normal; font-display: swap; } @font-face { font-family: 'Zakirun-Regular'; src: url('${staticFile("fonts/Zakirun-Regular.ttf")}') format('truetype'), url('${staticFile("fonts/Zakirun.ttf")}') format('truetype'); font-weight: normal; font-style: normal; font-display: swap; }`}</style>
      {resolvedAudio ? <Audio src={staticFile(resolvedAudio)} volume={() => voiceMixMul} /> : null}
      {hasMasterSfxBed && resolvedCinemaSfxBed ? (
        <Audio
          src={staticFile(resolvedCinemaSfxBed)}
          volume={(f) => {
            const fadeIn = Math.min(1, f / Math.max(1, fps * 0.25));
            const fadeOut = Math.min(1, Math.max(0, (totalVideoFrames - 1 - f) / Math.max(1, fps * 0.4)));
            const combinedMix = 0.9 * (0.65 * sfxMixMul + 0.35 * ambientMixMul);
            return clampFinite(combinedMix * fadeIn * fadeOut, 0, 0, 1.15);
          }}
        />
      ) : null}
      {enableSfx &&
        !hasMasterSfxBed &&
        Array.from({ length: ambientTileCount }).map((_, tileIdx) => {
          const fromFrame = tileIdx * ambientFramesPerLoop;
          const tileDur = Math.max(1, Math.min(ambientFramesPerLoop, totalVideoFrames - fromFrame));
          return (
            <Sequence key={`amb-${tileIdx}`} from={fromFrame} durationInFrames={tileDur}>
              <Audio
                src={staticFile(resolvedAmbient)}
                volume={(f) => {
                  const globalF = Math.min(totalVideoFrames - 1, Math.max(0, fromFrame + f));
                  const edgeIn = tileIdx > 0 ? Math.min(1, f / 4) : 1;
                  const edgeOut = tileIdx < ambientTileCount - 1 ? Math.min(1, Math.max(0, (tileDur - 1 - f) / 4)) : 1;
                  const rawEnv = ambientEnvelope[globalF];
                  const envGain = Number.isFinite(rawEnv) ? rawEnv : 0.045;
                  return clampFinite(envGain * edgeIn * edgeOut * ambientMixMul, 0.045, 0, 1);
                }}
              />
            </Sequence>
          );
        })}

      {scenes.map((scene, idx) => {
        const rawSpec = sceneSpecs[idx];
        const spec: SceneSpec = rawSpec
          ? {
              ...rawSpec,
              seed: clampFinite(rawSpec.seed, (idx + 1) * 9973, 1, 2147483647),
            }
          : {
              sceneIndex: idx,
              env: "default",
              backgroundId: "bg_mosque_skyline",
              animationId: "anim_lantern_swing",
              textEngine: idx % 2 === 0 ? "word_fade_rise" : "typewriter_mono",
              palette: [...DEFAULT_PALETTE_5],
              seed: (idx + 1) * 9973,
              isQuote: false,
              quoteType: null,
              quoteSource: "",
              quoteBadge: "",
            };

        const safeSceneDurFrames = Math.max(
          1,
          Number.isFinite(scene.durationFrames) ? scene.durationFrames : 1
        );
        const sceneFrame = Math.max(0, frame - scene.startFrame);
        const sceneProgress = clampFinite(sceneFrame / safeSceneDurFrames, 0, 0, 1);
        const sceneSfxPath = resolveSafeStaticAudioPath(spec.sfxFile);

        let activeWordIdx = -1;
        for (let wIdx = 0; wIdx < scene.words.length; wIdx++) {
          const w = scene.words[wIdx];
          if (currentSec >= w.s - 0.04 && currentSec <= w.e + 0.12) {
            activeWordIdx = wIdx;
            break;
          }
          if (currentSec >= w.s) {
            activeWordIdx = wIdx;
          }
        }
        const isSpeaking = activeWordIdx >= 0;
        const [, , , cAccent] = resolveScenePalette(spec.palette);
        const engine = spec.textEngine || spec.layoutMode || "word_fade_rise";
        const showBottomSubtitleBar =
          Boolean(spec.subtitleBar) ||
          engine === "capcut_pop" ||
          engine === "capcut_highlighter" ||
          engine === "capcut_kinetic" ||
          engine === "capcut_3d_flip" ||
          engine === "capcut_slam_gold";

        // Sinematik kesintisiz kurgu (Yükseltme #95): sahneler arası siyah çukuru tamamen kaldıran gerçek çapraz örtüşme (seqDuration geçiş motoruna iletilir)
        const overlapFrames = idx < scenes.length - 1 ? Math.min(14, Math.floor(safeSceneDurFrames * 0.25)) : 0;
        const seqDuration = Math.max(1, safeSceneDurFrames + overlapFrames);
        const trOut = computeSceneTransition(
          spec.transition,
          sceneFrame,
          seqDuration,
          fps,
          spec.palette,
          scene.index
        );
        // K-11: İlk 0-3 sn viral açılış kancası (Kare 0 siyah başlamaz, 0-3 sn penceresinde nazikçe sönümlenir)
        const titleFade =
          idx === 0
            ? interpolate(sceneFrame, [0, 5, 72, 90], [0.38, 0.92, 0.92, 0], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              })
            : 0;
        const hookOpticalPulse =
          idx === 0 && currentSec <= 3.0
            ? interpolate(sceneFrame, [0, 14, 72, 90], [0.34, 0.22, 0.12, 0], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              })
            : 0;
        // K-11: Her 8-10 sn'de optik sahne ritim nabzı (screen harmanlama)
        const rhythmPulseOpacity =
          spec.visualRhythmChange && sceneFrame <= 22
            ? interpolate(sceneFrame, [0, 7, 22], [0, 0.24, 0], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              })
            : 0;
        const anamorphicSweep = 22 + sceneProgress * 56;
        // Yükseltme #132: 14 karelik sahne geçiş örtüşmesinde eski yazının yeni sahne yazısıyla çakışmaması için temiz erken metin sönümü
        const textExitEnd = Math.max(12, safeSceneDurFrames);
        const textExitStart = Math.max(2, textExitEnd - 10);
        const textExitAlpha =
          idx < scenes.length - 1
            ? interpolate(sceneFrame, [textExitStart, textExitEnd], [1, 0], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              })
            : 1;

        return (
          <Sequence
            key={scene.index}
            from={scene.startFrame}
            durationInFrames={seqDuration}
          >
            <AbsoluteFill style={trOut.containerStyle}>
              {enableSfx && !hasMasterSfxBed && sceneSfxPath ? (
                <Audio
                  src={staticFile(sceneSfxPath)}
                  volume={(f) => {
                    const fadeInEnd = Math.min(6, Math.max(1, Math.floor(seqDuration * 0.15)));
                    const peakEnd = Math.max(fadeInEnd + 2, Math.min(36, seqDuration - 8));
                    const tailEnd = Math.max(peakEnd + 2, Math.min(54, seqDuration));
                    const rawSfxEnv = interpolate(f, [0, fadeInEnd, peakEnd, tailEnd], [0, 0.135, 0.115, 0], {
                      extrapolateLeft: "clamp",
                      extrapolateRight: "clamp",
                    });
                    return clampFinite(rawSfxEnv * sfxMixMul, 0, 0, 0.6);
                  }}
                />
              ) : null}
              {/* 1. Görsel Skills Katmanı: Çok Katmanlı Paralaks 2D Sinema + Parçacık + Kamera + Renk Devamlılık Köprüsü */}
              <SceneVisualCanvas2D
                spec={spec}
                sceneProgress={sceneProgress}
                globalSec={currentSec}
                isSpeaking={isSpeaking}
                prevPalette={idx > 0 ? sceneSpecs[idx - 1]?.palette : undefined}
                nextPalette={idx < scenes.length - 1 ? sceneSpecs[idx + 1]?.palette : undefined}
              />

              {/* 1B. Sinematik Optik Post-Process: Anamorfik Renk Nefesi + Kanca/Ritim Nabzı + Vignette */}
              {(hookOpticalPulse > 0.005 || rhythmPulseOpacity > 0.005) && (
                <AbsoluteFill
                  style={{
                    pointerEvents: "none",
                    mixBlendMode: "screen",
                    opacity: Math.max(hookOpticalPulse, rhythmPulseOpacity),
                    background: `radial-gradient(ellipse 92% 42% at 50% 42%, ${cAccent}66 0%, transparent 74%)`,
                  }}
                />
              )}
              <AbsoluteFill
                style={{
                  pointerEvents: "none",
                  mixBlendMode: "screen",
                  opacity: 0.24,
                  background: `radial-gradient(ellipse 75% 24% at ${anamorphicSweep.toFixed(1)}% 38%, ${cAccent}55 0%, transparent 72%)`,
                }}
              />
              <AbsoluteFill
                style={{
                  pointerEvents: "none",
                  background:
                    "radial-gradient(ellipse 84% 76% at 50% 44%, transparent 48%, rgba(2, 4, 10, 0.54) 100%)",
                }}
              />
              <AbsoluteFill
                style={{
                  pointerEvents: "none",
                  background:
                    "linear-gradient(180deg, rgba(2, 4, 10, 0.30) 0%, transparent 18%, transparent 58%, rgba(2, 4, 10, 0.78) 100%)",
                }}
              />
              {/* 1B. Optik geçiş parlaması tipografi ve altyazı katmanının ALTINDA sahne dünyasını aydınlatır */}
              {trOut.overlayStyle ? (
                <AbsoluteFill
                  style={{
                    pointerEvents: "none",
                    mixBlendMode: String(trOut.overlayStyle.background || "").includes("rgba(0,0,0") ? "normal" : "screen",
                    ...trOut.overlayStyle,
                  }}
                />
              ) : null}
              {/* 2. Sinematik Açılış Başlığı — K-11 İlk 0-3 sn Viral Kanca (Reels/Shorts üst güvenli alanında) */}
              {titleFade > 0.01 && engine !== "cinematic_letterbox" && (
                <div
                  style={{
                    position: "absolute",
                    top: REELS_SAFE_ZONE.topPx,
                    left: REELS_SAFE_ZONE.leftPx,
                    right: REELS_SAFE_ZONE.rightPx,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    gap: 16,
                    opacity: titleFade,
                    pointerEvents: "none",
                  }}
                >
                  <div
                    style={{
                      width: 52,
                      height: 1,
                      background: `linear-gradient(90deg, transparent, ${cAccent})`,
                    }}
                  />
                  <div
                    style={{
                      color: "#fef9c3",
                      fontSize: 19,
                      fontWeight: 700,
                      letterSpacing: 3.6,
                      fontFamily: "'Georgia', serif",
                      textShadow: "0 3px 18px rgba(0,0,0,0.98), 0 0 12px rgba(0,0,0,0.92)",
                    }}
                  >
                    {/* Yükseltme #169: Açılış film başlığında Türkçe İ/I bozulmasını önle */}
                    {(title || "").toLocaleUpperCase("tr-TR")}
                  </div>
                  <div
                    style={{
                      width: 52,
                      height: 1,
                      background: `linear-gradient(90deg, ${cAccent}, transparent)`,
                    }}
                  />
                </div>
              )}

              {/* 3. Metin (Text) Skills Katmanı: 75 Metin Animasyon Motoru (erken sönümle hayalet yazı engellenir) */}
              <AbsoluteFill style={{ opacity: textExitAlpha, pointerEvents: "none" }}>
                <SceneTextEngineOverlay
                  spec={spec}
                  words={scene.words}
                  activeWordIdx={activeWordIdx}
                  sceneFrame={sceneFrame}
                  fps={fps}
                />
              </AbsoluteFill>

              {/* 4. Alt Altyazı Bandı (Yalnızca CapCut/Anahtar Kelime motorlarında tam cümle: kutusuz, çerçevesiz saf sinema altyazısı) */}
              {showBottomSubtitleBar && (
                <div
                  style={{
                    position: "absolute",
                    bottom: REELS_SAFE_ZONE.bottomPx,
                    left: REELS_SAFE_ZONE.leftPx,
                    right: REELS_SAFE_ZONE.rightPx,
                    padding: "6px 12px",
                    opacity: textExitAlpha,
                    display: "flex",
                    flexWrap: "wrap",
                    justifyContent: "center",
                    gap: "8px 11px",
                    textAlign: "center",
                  }}
                >
                  {scene.words.map((w, wIdx) => {
                    const isCurr = wIdx === activeWordIdx;
                    return (
                      <span
                        key={wIdx}
                        style={{
                          fontSize: 31,
                          fontWeight: isCurr ? 900 : 600,
                          color: isCurr ? "#fef9c3" : "rgba(241, 245, 249, 0.86)",
                          unicodeBidi: "plaintext",
                          overflowWrap: "anywhere",
                          textShadow: isCurr
                            ? `0 0 24px ${cAccent}, 0 3px 16px rgba(0,0,0,0.98), 0 0 6px rgba(0,0,0,0.95)`
                            : "0 2px 14px rgba(0,0,0,0.98), 0 0 8px rgba(0,0,0,0.95)",
                          padding: "2px 4px",
                          borderBottom: isCurr ? `2px solid ${cAccent}` : "2px solid transparent",
                        }}
                      >
                        {w.w}
                      </span>
                    );
                  })}
                </div>
              )}
            </AbsoluteFill>
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
