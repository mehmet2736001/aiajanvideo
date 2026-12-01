import React from "react";
import { interpolate, spring } from "remotion";
import { clamp, finiteOr, smoothstep, smootherstep, withAlpha } from "./mathUtils";

export const CAMERA_MODE_IDS = [
  "zoom_in",
  "zoom_out",
  "pan_left",
  "pan_right",
  "float_up",
  "float_down",
  "ken_burns_nw",
  "ken_burns_ne",
  "ken_burns_sw",
  "ken_burns_se",
  "dolly_push_breathe",
  "orbit_sway",
  "pendulum_arc",
  "handheld_doc",
  "crane_descend",
  "crane_ascend",
  "spiral_drift",
  "horizon_glide",
  "focus_pull_zoom",
  "micro_shake_impact",
  "tilt_shift_rock",
  "contemplative_still_breathe",
  "macro_creep_in",
  "majestic_pullback",
] as const;

export const TRANSITION_IDS = [
  "crossfade",
  "zoom_in",
  "zoom_out",
  "slide_up",
  "slide_left",
  "wipe_right",
  "iris_open",
  "blur_in",
  "wipe_down",
  "flash_gold",
  "curtain_split",
  "depth_drop",
  "slide_right",
  "slide_down",
  "wipe_left",
  "wipe_up",
  "iris_close_reopen",
  "diagonal_wipe_ne",
  "diagonal_wipe_sw",
  "diamond_iris",
  "octagram_iris",
  "horizontal_blinds",
  "vertical_blinds",
  "flash_white_nur",
  "flash_emerald",
  "flip_3d_y",
  "flip_3d_x",
  "swing_door_left",
  "kaleido_twist_in",
  "film_burn_warm",
  "vignette_bloom",
  "mihrab_arch_reveal",
  "split_top_bottom",
  "elastic_snap_zoom",
  "shimmer_dissolve",
  "ink_bleed_reveal",
] as const;

export interface CameraTransform {
  zoom: number;
  panX: number;
  panY: number;
  rotDeg: number;
}

export interface StoryboardCameraDirective {
  zoomStart?: number;
  zoomEnd?: number;
  panBiasX?: number;
  panBiasY?: number;
  depthParallax?: number;
  parallaxScale?: number;
  motionEnergy?: number;
}

export interface ThreeLayerParallaxRig {
  /** Uzak gökyüzü & ufuk katmanı (0.55x yavaş hareket — gerçek atmosferik mesafe) */
  far: CameraTransform;
  /** Orta-plan sinema dünyası & mimari (1.0x ana kamera koreografisi) */
  mid: CameraTransform;
  /** Ön-plan parçacık & alan derinliği katmanı (1.52x+ hızlı 2.5D derinlik paralaksı) */
  near: CameraTransform;
}

/**
 * Faz 3 · Görev #22: Gerçek 3-Katmanlı 2.5D Derinlik Paralaksı & Duygu/Storyboard Kamera Koreografisi
 * - Storyboard çekim ölçeği (Geniş/Orta/Yakın/Doruk/Sükûnet) ve motionEnergy değerlerini
 *   temel 24-modlu kamera motoruyla harmanlar.
 * - Kutsal âyet (isQuote) sahnelerinde sarsıntıyı sıfırlar, dingin nefesli yakınlaşma uygular.
 */
export function computeThreeLayerParallaxCamera(
  cameraMode: string | undefined,
  p: number,
  t: number,
  seed: number,
  directive?: StoryboardCameraDirective,
  isQuote: boolean = false,
  actId?: string
): ThreeLayerParallaxRig {
  const safeP = clamp(p, 0, 1);
  const safeT = finiteOr(t, 0);
  const safeSeed = finiteOr(seed, 0);
  const base = computeCameraTransform(cameraMode, safeP, safeT, safeSeed);
  const e = smootherstep(0, 1, safeP);

  const energy = clamp(directive?.motionEnergy ?? 0.72, 0.35, 1.0);
  const depthMul = clamp(directive?.parallaxScale ?? directive?.depthParallax ?? 1.08, 0.75, 1.45);
  const zStart = finiteOr(directive?.zoomStart ?? NaN, base.zoom);
  const zEnd = finiteOr(directive?.zoomEnd ?? NaN, base.zoom);
  const sbZoom =
    directive?.zoomStart !== undefined && directive?.zoomEnd !== undefined
      ? clamp(zStart + (zEnd - zStart) * e, 1.01, 1.45)
      : base.zoom;

  // 5-Perdeli Duyguya Göre Kamera Koreografisi (açılış itişi, doruk vinç yükselişi, final dingin nefes)
  let actLiftY = 0;
  let actBreathZoom = 0;
  if (actId === "ACT_1_HOOK") {
    actBreathZoom = smoothstep(0, 0.45, safeP) * 0.028;
    actLiftY = -8 * e;
  } else if (actId === "ACT_4_CLIMAX_AWE") {
    actLiftY = -18 * Math.sin(e * Math.PI * 0.85);
    actBreathZoom = 0.022 * Math.sin(e * Math.PI);
  } else if (actId === "ACT_5_SEAL_SERENITY") {
    actBreathZoom = -0.012 * e + 0.006 * Math.sin(safeT * 0.85);
    actLiftY = -6 * e;
  } else if (actId === "ACT_3_TURN_REVELATION") {
    actBreathZoom = 0.014 * e;
  }

  const panBiasX = finiteOr(directive?.panBiasX ?? 0, 0) * (e - 0.5) * 1.15;
  const panBiasY = finiteOr(directive?.panBiasY ?? 0, 0) * (e - 0.5) * 1.15 + actLiftY;

  const quoteDamp = isQuote ? 0.42 : 1.0;
  const midZoom = Math.max(1.018, base.zoom * 0.52 + sbZoom * 0.48 + actBreathZoom * quoteDamp);
  const midPanX = (base.panX * energy + panBiasX) * quoteDamp;
  const midPanY = (base.panY * energy + panBiasY) * quoteDamp;
  const midRot = isQuote ? base.rotDeg * 0.18 : base.rotDeg * energy;

  const far: CameraTransform = {
    zoom: Math.max(1.012, 1 + (midZoom - 1) * 0.56),
    panX: midPanX * 0.52,
    panY: midPanY * 0.52,
    rotDeg: midRot * 0.45,
  };

  const mid: CameraTransform = {
    zoom: midZoom,
    panX: midPanX,
    panY: midPanY,
    rotDeg: midRot,
  };

  const nearScale = 1.48 * depthMul;
  const near: CameraTransform = {
    zoom: Math.max(1.02, 1 + (midZoom - 1) * (1.32 * depthMul)),
    panX: midPanX * nearScale,
    panY: midPanY * nearScale,
    rotDeg: midRot * 1.12,
  };

  return { far, mid, near };
}

/**
 * 24 sinematik kamera hareketi için deterministik kadraj dönüşümü üretir.
 * Kenarlarda siyah boşluk görünmemesi için zoom daima >= 1.015 tutulur.
 */
export function computeCameraTransform(
  cameraMode: string | undefined,
  rawP: number,
  rawT: number,
  rawSeed: number
): CameraTransform {
  const mode = cameraMode || "zoom_in";
  const p = clamp(rawP, 0, 1);
  const t = finiteOr(rawT, 0);
  const seed = finiteOr(rawSeed, 0);
  const e = smootherstep(0, 1, p);
  const ph = (seed % 997) * 0.013;
  // Yükseltme #104: Organik 35mm lens mikro-nefes salınımı (robotik doğrusal kamera hissini kırar)
  const breathX = Math.sin(t * 0.42 + ph) * 3.5;
  const breathY = Math.cos(t * 0.34 + ph * 1.3) * 2.8;
  const breathRot = Math.sin(t * 0.27 + ph) * 0.14;

  switch (mode) {
    case "zoom_in":
      return { zoom: 1.02 + 0.088 * e, panX: Math.sin(t * 0.35 + ph) * 8 + breathX, panY: Math.cos(t * 0.28 + ph) * 6 + breathY, rotDeg: breathRot };
    case "zoom_out":
      return { zoom: 1.115 - 0.085 * e, panX: Math.sin(t * 0.3 + ph) * 8 + breathX, panY: breathY, rotDeg: -breathRot };
    case "pan_left":
      return { zoom: 1.058 + 0.012 * e, panX: 30 - 60 * e + breathX * 0.45, panY: Math.sin(t * 0.4 + ph) * 6 + breathY, rotDeg: breathRot };
    case "pan_right":
      return { zoom: 1.058 + 0.012 * e, panX: -30 + 60 * e + breathX * 0.45, panY: Math.sin(t * 0.4 + ph) * 6 + breathY, rotDeg: -breathRot };
    case "float_up":
      return { zoom: 1.05 + 0.018 * e, panX: Math.sin(t * 0.45 + ph) * 10 + breathX * 0.5, panY: 28 - 56 * e + breathY * 0.45, rotDeg: breathRot };
    case "float_down":
      return { zoom: 1.05 + 0.018 * e, panX: Math.cos(t * 0.45 + ph) * 10 + breathX * 0.5, panY: -28 + 56 * e + breathY * 0.45, rotDeg: -breathRot };
    case "ken_burns_nw":
      return { zoom: 1.03 + 0.075 * e, panX: -24 * e + breathX * 0.55, panY: -24 * e + breathY * 0.55, rotDeg: -0.35 * e + breathRot * 0.5 };
    case "ken_burns_ne":
      return { zoom: 1.03 + 0.075 * e, panX: 24 * e + breathX * 0.55, panY: -24 * e + breathY * 0.55, rotDeg: 0.35 * e - breathRot * 0.5 };
    case "ken_burns_sw":
      return { zoom: 1.03 + 0.075 * e, panX: -24 * e + breathX * 0.55, panY: 24 * e + breathY * 0.55, rotDeg: 0.25 * e + breathRot * 0.5 };
    case "ken_burns_se":
      return { zoom: 1.03 + 0.075 * e, panX: 24 * e + breathX * 0.55, panY: 24 * e + breathY * 0.55, rotDeg: -0.25 * e - breathRot * 0.5 };
    case "dolly_push_breathe":
      return {
        zoom: 1.03 + 0.065 * e + 0.012 * Math.sin(t * 1.1 + ph),
        panX: Math.sin(t * 0.5 + ph) * 7,
        panY: Math.cos(t * 0.4 + ph) * 5,
        rotDeg: Math.sin(t * 0.3 + ph) * 0.35,
      };
    case "orbit_sway": {
      // Yükseltme #173: Sahne giriş-çıkışta sıfırdan yumuşak zarf (kesimde sıçramayı önler)
      const env = Math.sin(p * Math.PI);
      return {
        zoom: 1.04 + 0.03 * env,
        panX: Math.sin(p * Math.PI * 1.4 + ph) * 26 * env + breathX * 0.4,
        panY: Math.cos(p * Math.PI * 1.4 + ph) * 16 * env + breathY * 0.4,
        rotDeg: Math.sin(p * Math.PI * 2 + ph) * 0.6 * env,
      };
    }
    case "pendulum_arc":
      return {
        zoom: 1.05,
        panX: Math.sin((p - 0.5) * Math.PI) * 32,
        panY: -Math.abs(Math.sin((p - 0.5) * Math.PI)) * 18,
        rotDeg: Math.sin((p - 0.5) * Math.PI) * 0.75,
      };
    case "handheld_doc":
      return {
        zoom: 1.05,
        panX: Math.sin(t * 1.7 + ph) * 9 + Math.cos(t * 3.1) * 3,
        panY: Math.cos(t * 1.4 + ph) * 8 + Math.sin(t * 2.7) * 3,
        rotDeg: Math.sin(t * 1.2 + ph) * 0.45,
      };
    case "crane_descend":
      return { zoom: 1.08 - 0.04 * e, panX: breathX, panY: -36 * (1 - e) + 12 * e + breathY * 0.5, rotDeg: breathRot };
    case "crane_ascend":
      return { zoom: 1.04 + 0.05 * e, panX: -breathX, panY: 36 * (1 - e) - 14 * e + breathY * 0.5, rotDeg: -breathRot };
    case "spiral_drift":
      return {
        zoom: 1.04 + 0.06 * e,
        panX: Math.cos(p * Math.PI * 2 + ph) * 22 * (1 - p * 0.5),
        panY: Math.sin(p * Math.PI * 2 + ph) * 22 * (1 - p * 0.5),
        rotDeg: Math.sin(p * Math.PI) * 0.85,
      };
    case "horizon_glide":
      return {
        zoom: 1.055,
        panX: (e - 0.5) * 64 + breathX,
        panY: Math.sin(p * Math.PI) * -10 + breathY,
        rotDeg: breathRot,
      };
    case "focus_pull_zoom": {
      const pull = smoothstep(0, 0.35, p);
      return { zoom: 1.13 - 0.08 * pull + 0.02 * e, panX: Math.sin(t * 0.3 + ph) * 6 + breathX, panY: breathY, rotDeg: breathRot };
    }
    case "micro_shake_impact": {
      const decay = Math.exp(-p * 5.0);
      return {
        zoom: 1.05 + 0.04 * smoothstep(0, 0.25, p),
        panX: Math.sin(t * 28 + ph) * 14 * decay,
        panY: Math.cos(t * 24 + ph) * 12 * decay,
        rotDeg: Math.sin(t * 20) * 0.8 * decay,
      };
    }
    case "tilt_shift_rock": {
      // Yükseltme #173: Cut giriş-çıkışında ani eğim sıçramasını gideren sinüzoidal sönümleme
      const rockEnv = Math.sin(p * Math.PI);
      return {
        zoom: 1.045 + 0.018 * rockEnv,
        panX: Math.sin(p * Math.PI * 2) * 14 * rockEnv + breathX * 0.4,
        panY: (Math.sin(p * Math.PI) * 10 - 4 * rockEnv) + breathY * 0.4,
        rotDeg: Math.sin(p * Math.PI * 2) * 0.88 * rockEnv,
      };
    }
    case "contemplative_still_breathe":
      return {
        zoom: 1.018 + 0.016 * Math.sin(p * Math.PI),
        panX: breathX * 0.75,
        panY: Math.sin(t * 0.35 + ph) * 4 + breathY * 0.75,
        rotDeg: breathRot * 0.8,
      };
    case "macro_creep_in":
      return { zoom: 1.02 + 0.125 * (p * p), panX: Math.sin(t * 0.25) * 5 + breathX * 0.6, panY: -8 * e + breathY * 0.6, rotDeg: 0.2 * e + breathRot * 0.5 };
    case "majestic_pullback":
      return { zoom: 1.14 - 0.11 * e, panX: breathX, panY: -12 * (1 - e) + breathY, rotDeg: breathRot };
    default:
      return { zoom: 1.02 + 0.04 * Math.sin(p * Math.PI), panX: Math.sin(t * 0.32 + seed) * 12, panY: Math.cos(t * 0.26 + seed) * 8, rotDeg: 0 };
  }
}

export interface SceneTransitionOutput {
  containerStyle: React.CSSProperties;
  overlayStyle?: React.CSSProperties;
}

/**
 * 36 sinematik sahne geçişi için Remotion kare bazlı giriş/çıkış stili.
 */
export function computeSceneTransition(
  transitionId: string | undefined,
  rawSceneFrame: number,
  rawDurationFrames: number,
  rawFps: number,
  palette: [string, string, string, string, string],
  sceneIndex: number
): SceneTransitionOutput {
  // Yükseltme #104: 35mm Sinema Kurgu Geçişleri — 14-kare seamless overlap ile uyumlu smootherstep cross-dissolve,
  // keskin slayt kaymaları/ezilmeleri yerine optik zoom-settle, filmik derinlik bulanıklığı ve anamorfik ışık öpücüğü
  const tr = transitionId || "crossfade";
  const fps = clamp(rawFps, 1, 120);
  const durationFrames = Math.max(1, finiteOr(rawDurationFrames, fps));
  const sceneFrame = clamp(rawSceneFrame, 0, durationFrames);
  const inFrames = Math.min(20, Math.max(12, Math.round(fps * 0.58)));
  const outFrames = Math.min(16, Math.max(10, Math.round(fps * 0.46)));

  const tIn = clamp(sceneFrame / inFrames, 0, 1);
  const eIn = smootherstep(0, 1, tIn);
  const spr = spring({ frame: sceneFrame, fps, config: { damping: 18, stiffness: 95, mass: 0.9 } });

  const tailLeft = durationFrames - 1 - sceneFrame;
  const fadeOut = tailLeft < outFrames ? smootherstep(0, 1, clamp(tailLeft / outFrames, 0, 1)) : 1;

  const cAccent = palette?.[3] || "#d4af37";
  const cGlow = palette?.[4] || "#fef3c7";
  const cMid = palette?.[1] || "#0d2a2f";

  // İlk sahne her zaman anında görünür (kare 0 boş kalmaz!)
  if (sceneIndex === 0 && sceneFrame === 0) {
    return {
      containerStyle: { opacity: 1 },
    };
  }

  let opacity = eIn * fadeOut;
  let transform = "";
  let clipPath = "";
  let filter = "";
  let overlayStyle: React.CSSProperties | undefined;

  const edgeKiss = Math.sin(tIn * Math.PI) * 0.34;

  if (sceneFrame < inFrames + 4) {
    switch (tr) {
      case "crossfade":
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.028, 1]).toFixed(4)})`;
        if (edgeKiss > 0.02) {
          overlayStyle = {
            background: `radial-gradient(ellipse at 50% 42%, ${withAlpha(cGlow, edgeKiss * 0.42)}, transparent 72%)`,
          };
        }
        break;
      case "zoom_in":
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.11, 1]).toFixed(4)})`;
        filter = eIn < 0.85 ? `blur(${((1 - eIn) * 5).toFixed(1)}px)` : "";
        break;
      case "zoom_out":
        // Yükseltme #176: Scale >= 1.000 garantisi — kare küçülüp siyah çerçeve kenarlığı çıkarmaz
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.055, 1]).toFixed(4)})`;
        filter = eIn < 0.85 ? `blur(${((1 - eIn) * 4.5).toFixed(1)}px)` : "";
        break;
      case "slide_up":
        // Yükseltme #174: Taşmasız kenar garantisi — scale overscan (>= 1.085) her zaman translate mesafesini aşar (siyah kenar şeridi oluşmaz)
        opacity = eIn * fadeOut;
        transform = `translateY(${Math.round((1 - eIn) * 38)}px) scale(${interpolate(eIn, [0, 1], [1.085, 1]).toFixed(4)})`;
        filter = eIn < 0.8 ? `blur(${((1 - eIn) * 4.5).toFixed(1)}px)` : "";
        break;
      case "slide_down":
        opacity = eIn * fadeOut;
        transform = `translateY(${Math.round((1 - eIn) * -38)}px) scale(${interpolate(eIn, [0, 1], [1.085, 1]).toFixed(4)})`;
        filter = eIn < 0.8 ? `blur(${((1 - eIn) * 4.5).toFixed(1)}px)` : "";
        break;
      case "slide_left":
        opacity = eIn * fadeOut;
        transform = `translateX(${Math.round((1 - eIn) * 42)}px) scale(${interpolate(eIn, [0, 1], [1.085, 1]).toFixed(4)})`;
        filter = eIn < 0.8 ? `blur(${((1 - eIn) * 4.5).toFixed(1)}px)` : "";
        break;
      case "slide_right":
        opacity = eIn * fadeOut;
        transform = `translateX(${Math.round((1 - eIn) * -42)}px) scale(${interpolate(eIn, [0, 1], [1.085, 1]).toFixed(4)})`;
        filter = eIn < 0.8 ? `blur(${((1 - eIn) * 4.5).toFixed(1)}px)` : "";
        break;
      case "wipe_right":
      case "wipe_left": {
        // Yükseltme #144 & #175: Yatay ışık süpürmesinde sıfır siyah kenar taşması (scale overscan >= 1.085)
        const dir = tr === "wipe_right" ? -1 : 1;
        opacity = eIn * fadeOut;
        transform = `translateX(${Math.round((1 - eIn) * 36 * dir)}px) scale(${interpolate(eIn, [0, 1], [1.085, 1]).toFixed(4)})`;
        filter = eIn < 0.85 ? `blur(${((1 - eIn) * 4.5).toFixed(1)}px)` : "";
        if (edgeKiss > 0.02) {
          const edgeX = tr === "wipe_right" ? eIn * 100 : (1 - eIn) * 100;
          overlayStyle = {
            background: `linear-gradient(90deg, transparent ${Math.max(0, edgeX - 18).toFixed(1)}%, ${withAlpha(cGlow, edgeKiss * 0.58)} ${edgeX.toFixed(1)}%, transparent ${Math.min(100, edgeX + 18).toFixed(1)}%)`,
          };
        }
        break;
      }
      case "wipe_down":
      case "wipe_up": {
        // Yükseltme #144 & #175: Dikey ufuk süzülmesinde tam kadraj kapsama (scale overscan >= 1.085)
        const dirY = tr === "wipe_down" ? -1 : 1;
        opacity = eIn * fadeOut;
        transform = `translateY(${Math.round((1 - eIn) * 34 * dirY)}px) scale(${interpolate(eIn, [0, 1], [1.085, 1]).toFixed(4)})`;
        filter = eIn < 0.85 ? `blur(${((1 - eIn) * 4.5).toFixed(1)}px)` : "";
        if (edgeKiss > 0.02) {
          const edgeY = tr === "wipe_down" ? eIn * 100 : (1 - eIn) * 100;
          overlayStyle = {
            background: `linear-gradient(180deg, transparent ${Math.max(0, edgeY - 18).toFixed(1)}%, ${withAlpha(cGlow, edgeKiss * 0.55)} ${edgeY.toFixed(1)}%, transparent ${Math.min(100, edgeY + 18).toFixed(1)}%)`,
          };
        }
        break;
      }
      case "iris_open":
      case "diamond_iris":
      case "octagram_iris": {
        // Yükseltme #144 & #176: Siyah kenarlı küçülme yerine scale >= 1.028 üzerinde yumuşak 35mm optik diyafram açılışı
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.036, 1]).toFixed(4)})`;
        filter = eIn < 0.88 ? `blur(${((1 - eIn) * 5.2).toFixed(1)}px) brightness(${interpolate(eIn, [0, 1], [0.84, 1]).toFixed(3)})` : "";
        if (edgeKiss > 0.02) {
          const rad = 24 + eIn * 64;
          overlayStyle = {
            background: `radial-gradient(circle at 50% 48%, ${withAlpha(cGlow, edgeKiss * 0.42)} 0%, transparent ${rad.toFixed(0)}%, rgba(0,0,0,${((1 - eIn) * 0.28).toFixed(3)}) 100%)`,
          };
        }
        break;
      }
      case "iris_close_reopen": {
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.04, 1]).toFixed(4)})`;
        filter = eIn < 0.86 ? `blur(${((1 - eIn) * 5.0).toFixed(1)}px) brightness(${interpolate(eIn, [0, 1], [0.68, 1]).toFixed(3)})` : "";
        break;
      }
      case "blur_in":
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.04, 1]).toFixed(4)})`;
        filter = `blur(${((1 - eIn) * 14).toFixed(1)}px) brightness(${interpolate(eIn, [0, 1], [1.14, 1]).toFixed(3)})`;
        break;
      case "flash_gold": {
        opacity = interpolate(eIn, [0, 0.4, 1], [0.15, 0.96, 1]) * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.035, 1]).toFixed(4)})`;
        const flashA = clamp((1 - tIn * 1.45) * 0.38, 0, 0.38);
        if (flashA > 0.01) {
          overlayStyle = {
            background: `radial-gradient(circle at 50% 44%, ${withAlpha(cGlow, flashA)}, ${withAlpha(cAccent, flashA * 0.56)}, transparent 76%)`,
          };
        }
        break;
      }
      case "flash_white_nur": {
        opacity = interpolate(eIn, [0, 0.4, 1], [0.18, 0.96, 1]) * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.04, 1]).toFixed(4)})`;
        const flashA = clamp((1 - tIn * 1.5) * 0.36, 0, 0.36);
        if (flashA > 0.01) {
          overlayStyle = {
            background: `radial-gradient(circle at 50% 48%, rgba(255,255,255,${flashA.toFixed(3)}), ${withAlpha(cGlow, flashA * 0.48)}, transparent 80%)`,
          };
        }
        break;
      }
      case "flash_emerald": {
        opacity = interpolate(eIn, [0, 0.42, 1], [0.15, 0.96, 1]) * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.035, 1]).toFixed(4)})`;
        const flashA = clamp((1 - tIn * 1.45) * 0.34, 0, 0.34);
        if (flashA > 0.01) {
          overlayStyle = {
            background: `radial-gradient(circle at 50% 45%, ${withAlpha("#34d399", flashA)}, ${withAlpha(cMid, flashA * 0.62)}, transparent 80%)`,
          };
        }
        break;
      }
      case "curtain_split":
      case "split_top_bottom": {
        // Yükseltme #144: PowerPoint perde dikdörtgenleri yerine sinematik tül aralanışı & anamorfik ışık yarığı
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.045, 1]).toFixed(4)})`;
        filter = eIn < 0.86 ? `blur(${((1 - eIn) * 4.8).toFixed(1)}px) brightness(${interpolate(eIn, [0, 1], [0.8, 1]).toFixed(3)})` : "";
        if (edgeKiss > 0.02) {
          overlayStyle = {
            background:
              tr === "curtain_split"
                ? `radial-gradient(ellipse at 50% 48%, ${withAlpha(cGlow, edgeKiss * 0.48)}, transparent 68%)`
                : `linear-gradient(180deg, transparent 22%, ${withAlpha(cGlow, edgeKiss * 0.42)} 50%, transparent 78%)`,
          };
        }
        break;
      }
      case "depth_drop":
        opacity = eIn * fadeOut;
        transform = `perspective(1400px) translateZ(${Math.round((1 - eIn) * 110)}px) scale(${interpolate(eIn, [0, 1], [1.07, 1]).toFixed(4)})`;
        filter = eIn < 0.88 ? `blur(${((1 - eIn) * 6).toFixed(1)}px)` : "";
        break;
      case "diagonal_wipe_ne":
      case "diagonal_wipe_sw": {
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.032, 1]).toFixed(4)})`;
        filter = eIn < 0.85 ? `blur(${((1 - eIn) * 4.5).toFixed(1)}px)` : "";
        break;
      }
      case "horizontal_blinds":
      case "vertical_blinds": {
        // Yükseltme #119: Jaluzi dilimleri yerine 35mm yumuşak optik pozlama ve odak geçişi
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.032, 1]).toFixed(4)})`;
        filter = `brightness(${interpolate(eIn, [0, 1], [0.76, 1]).toFixed(3)}) blur(${((1 - eIn) * 3.5).toFixed(1)}px)`;
        break;
      }
      case "flip_3d_y":
      case "flip_3d_x":
      case "swing_door_left":
      case "kaleido_twist_in":
        // Yükseltme #119: Slayt 3D kart döndürme yerine yumuşak sinematik odaklanma ve süzülüm
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.038, 1]).toFixed(4)})`;
        filter = eIn < 0.85 ? `blur(${((1 - eIn) * 4.5).toFixed(1)}px)` : "";
        break;
      case "film_burn_warm": {
        opacity = interpolate(eIn, [0, 0.45, 1], [0.18, 0.95, 1]) * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.03, 1]).toFixed(4)})`;
        const burnA = clamp((1 - tIn * 1.25) * 0.66, 0, 0.66);
        if (burnA > 0.01) {
          overlayStyle = {
            background: `linear-gradient(125deg, ${withAlpha("#f59e0b", burnA)}, ${withAlpha("#b91c1c", burnA * 0.42)}, transparent 72%)`,
          };
        }
        break;
      }
      case "vignette_bloom":
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.03, 1]).toFixed(4)})`;
        filter = `brightness(${interpolate(eIn, [0, 1], [0.58, 1]).toFixed(3)}) contrast(${interpolate(eIn, [0, 1], [1.18, 1]).toFixed(3)})`;
        break;
      case "mihrab_arch_reveal": {
        // Yükseltme #144: Keskin mihrap çokgeni yerine üst kubbeden süzülen yumuşak nur açılışı
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.036, 1]).toFixed(4)})`;
        filter = eIn < 0.86 ? `blur(${((1 - eIn) * 4.2).toFixed(1)}px)` : "";
        if (edgeKiss > 0.02) {
          overlayStyle = {
            background: `radial-gradient(ellipse at 50% 34%, ${withAlpha(cGlow, edgeKiss * 0.56)}, ${withAlpha(cAccent, edgeKiss * 0.24)} 48%, transparent 74%)`,
          };
        }
        break;
      }
      case "elastic_snap_zoom":
        // Yükseltme #176: Scale < 1.0 siyah kenarlığı olmadan yumuşak yaylı optik odak
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(spr, [0, 1], [1.048, 1]).toFixed(4)})`;
        filter = eIn < 0.85 ? `blur(${((1 - eIn) * 3.8).toFixed(1)}px)` : "";
        break;
      case "shimmer_dissolve": {
        // Yükseltme #144: Çapraz 45deg şekerleme çizgileri yerine çift odak altın ışık tülü geçişi
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.028, 1]).toFixed(4)})`;
        filter = eIn < 0.85 ? `blur(${((1 - eIn) * 4.0).toFixed(1)}px)` : "";
        const shim = clamp((1 - tIn * 1.25) * 0.52, 0, 0.52);
        if (shim > 0.01) {
          overlayStyle = {
            background: `radial-gradient(ellipse at 35% 35%, ${withAlpha(cGlow, shim * 0.55)}, transparent 65%), radial-gradient(ellipse at 65% 65%, ${withAlpha(cAccent, shim * 0.45)}, transparent 68%)`,
          };
        }
        break;
      }
      case "ink_bleed_reveal":
        // Yükseltme #144: Sert daire maskesi yerine yumuşak mürekkep/gölge dağılımı ve kontrast dengeleme
        opacity = eIn * fadeOut;
        transform = `scale(${interpolate(eIn, [0, 1], [1.035, 1]).toFixed(4)})`;
        filter = eIn < 0.85 ? `blur(${((1 - eIn) * 6.5).toFixed(1)}px) contrast(${interpolate(eIn, [0, 1], [1.16, 1]).toFixed(3)})` : "";
        break;
      default:
        opacity = eIn * fadeOut;
    }
  }

  return {
    containerStyle: {
      opacity: clamp(opacity, 0, 1),
      ...(transform ? { transform } : {}),
      ...(clipPath ? { clipPath } : {}),
      ...(filter ? { filter } : {}),
      transformOrigin: tr === "swing_door_left" ? "left center" : "center center",
    },
    ...(overlayStyle ? { overlayStyle } : {}),
  };
}
