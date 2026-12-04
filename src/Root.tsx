import React from 'react';
import { Composition, staticFile } from 'remotion';
import { NotebookVideo } from './NotebookVideo';
import { IslamicMotionVideo } from './IslamicMotionVideo';
import { OlumSonMuVideo, sure as OLUM_FRAMES } from './olum-son-mu/Video';
import { Hud112Video, sureKare as HUD112_FRAMES } from './hud-112/Video';
import { TefekkurVideo, TefekkurProps, computeDurationFrames } from './templates/TefekkurVideo';
import {
  QuranDataArtVideo,
  QuranDataArtProps,
  DEFAULT_QURAN_DATA_ART_PROPS,
  computeQuranDataArtFrames,
} from './templates/QuranDataArtVideo';
import {
  SurahRingMirrorVideo,
  SurahRingMirrorProps,
  DEFAULT_SURAH_RING_PROPS,
  computeSurahRingFrames,
} from './templates/SurahRingMirrorVideo';
import { finiteOr } from './templates/animations/mathUtils';
import generatedJson from './generatedData.json';
import olumWords from './olum-son-mu/kelimeler.json';
import type { VideoData } from './types';
import { CanvasStoryVideo, TOTAL_FRAMES as CANVAS_STORY_FRAMES } from './canvas-story-demo/CanvasStoryVideo';
import { GunesDogmadigindaCanvas, TOTAL_FRAMES as GUNES_CANVAS_FRAMES } from './canvas-story-demo/GunesDogmadigindaCanvas';
import { MedineBatanGunesCanvas, TOTAL_FRAMES as MEDINE_CANVAS_FRAMES } from './canvas-story-demo/MedineBatanGunesCanvas';

const FPS = 30;
const activeProps = generatedJson as unknown as VideoData;

/** NotebookVideo'daki tüm izleri (sahne, alıntı videoları, PIP, altyazı, ses) tarayıp süreyi saniye olarak verir. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const notebookSeconds = (p: any): number => {
  let max = 5.0;
  for (const s of Array.isArray(p?.scenes) ? p.scenes : []) {
    if (typeof s?.endTime === 'number' && Number.isFinite(s.endTime)) max = Math.max(max, s.endTime);
  }
  for (const q of Array.isArray(p?.quoteVideos) ? p.quoteVideos : []) {
    const start = finiteOr(q?.timelineStart, 0);
    const dur = finiteOr(q?.duration, Math.max(1, finiteOr(q?.trimEnd, 6) - finiteOr(q?.trimStart, 0)));
    max = Math.max(max, Math.max(0, start) + Math.max(0.1, dur));
  }
  for (const v of Array.isArray(p?.pipVideos) ? p.pipVideos : []) {
    const start = finiteOr(v?.timelineStart, 0);
    const dur = finiteOr(v?.duration, Math.max(1, finiteOr(v?.trimEnd, 5) - finiteOr(v?.trimStart, 0)));
    max = Math.max(max, Math.max(0, start) + Math.max(0.1, dur));
  }
  for (const sub of Array.isArray(p?.subtitles) ? p.subtitles : []) {
    if (typeof sub?.end === 'number' && Number.isFinite(sub.end)) max = Math.max(max, sub.end);
  }
  if (typeof p?.totalDuration === 'number' && Number.isFinite(p.totalDuration)) max = Math.max(max, p.totalDuration);
  return finiteOr(max, 5.0);
};

const notebookFrames = (p: unknown): number => Math.max(150, Math.ceil((notebookSeconds(p) + 0.5) * FPS));

const sanitizeTefekkurProps = (raw: TefekkurProps | undefined): TefekkurProps => ({
  ...(raw || tefekkurDefaults),
  useCharacter: false,
  characterImageUrl: undefined,
});

const sanitizeNotebookProps = (raw: VideoData | undefined): VideoData => {
  const clean = { ...(raw || activeProps) } as VideoData & Record<string, unknown>;
  delete clean.useCharacter;
  delete clean.characterImageUrl;
  return clean;
};

const notebookMeta = ({ props }: { props: VideoData }) => {
  const safe = sanitizeNotebookProps(props);
  return { durationInFrames: notebookFrames(safe), props: safe };
};

const tefekkurDefaults: TefekkurProps = {
  slug: 'olum-son-mu',
  title: 'Ölüm Gerçekten Son Mu?',
  words: olumWords as TefekkurProps['words'],
  audioDurationSec: 44.11,
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <style>{`@font-face { font-family: 'Zakirun'; src: local('Zakirun-Regular'), url('${staticFile("fonts/Zakirun-Regular.ttf")}') format('truetype'), url('${staticFile("fonts/Zakirun.ttf")}') format('truetype'); font-weight: normal; font-style: normal; font-display: swap; } @font-face { font-family: 'Zakirun-Regular'; src: url('${staticFile("fonts/Zakirun-Regular.ttf")}') format('truetype'), url('${staticFile("fonts/Zakirun.ttf")}') format('truetype'); font-weight: normal; font-style: normal; font-display: swap; }`}</style>
      {/* 0. Veri güdümlü genel şablon: orkestratör yeni senaryoları bununla render eder */}
      <Composition
        id="TefekkurVideo"
        component={TefekkurVideo as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={computeDurationFrames(tefekkurDefaults, FPS)}
        fps={FPS}
        width={1080}
        height={1920}
        defaultProps={tefekkurDefaults as unknown as Record<string, unknown>}
        calculateMetadata={({ props }) => {
          const safe = sanitizeTefekkurProps(props as unknown as TefekkurProps);
          return {
            durationInFrames: computeDurationFrames(safe, FPS),
            props: safe as unknown as Record<string, unknown>,
          };
        }}
      />

      {/* 0b. 6.236 Âyet Kur'ân Veri-Sanat & Kare-Hassas Akustik Şablonu (Döngü #1) */}
      <Composition
        id="QuranDataArtVideo"
        component={QuranDataArtVideo as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={computeQuranDataArtFrames(DEFAULT_QURAN_DATA_ART_PROPS, FPS)}
        fps={FPS}
        width={1080}
        height={1920}
        defaultProps={DEFAULT_QURAN_DATA_ART_PROPS as unknown as Record<string, unknown>}
        calculateMetadata={({ props }) => {
          const merged = {
            ...DEFAULT_QURAN_DATA_ART_PROPS,
            ...(props as unknown as Partial<QuranDataArtProps>),
          } as QuranDataArtProps;
          return {
            durationInFrames: computeQuranDataArtFrames(merged, FPS),
            props: merged as unknown as Record<string, unknown>,
          };
        }}
      />

      {/* 0c. Sûre Halka & Ayna Mimarisi Şablonu (Döngü #2 — Bakara 286 Âyet) */}
      <Composition
        id="SurahRingMirrorVideo"
        component={SurahRingMirrorVideo as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={computeSurahRingFrames(DEFAULT_SURAH_RING_PROPS, FPS)}
        fps={FPS}
        width={1080}
        height={1920}
        defaultProps={DEFAULT_SURAH_RING_PROPS as unknown as Record<string, unknown>}
        calculateMetadata={({ props }) => {
          const merged = {
            ...DEFAULT_SURAH_RING_PROPS,
            ...(props as unknown as Partial<SurahRingMirrorProps>),
          } as SurahRingMirrorProps;
          return {
            durationInFrames: computeSurahRingFrames(merged, FPS),
            props: merged as unknown as Record<string, unknown>,
          };
        }}
      />

      {/* 1. 9:16 Dikey (TikTok, Reels, Shorts) */}
      <Composition
        id="NotebookVideo"
        component={NotebookVideo as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={notebookFrames(activeProps)}
        fps={FPS}
        width={1080}
        height={1920}
        defaultProps={activeProps as unknown as Record<string, unknown>}
        calculateMetadata={notebookMeta as any}
      />

      {/* 2. 16:9 Yatay */}
      <Composition
        id="NotebookVideo-Horizontal"
        component={NotebookVideo as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={notebookFrames(activeProps)}
        fps={FPS}
        width={1920}
        height={1080}
        defaultProps={activeProps as unknown as Record<string, unknown>}
        calculateMetadata={notebookMeta as any}
      />

      {/* 3. 1:1 Kare */}
      <Composition
        id="NotebookVideo-Square"
        component={NotebookVideo as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={notebookFrames(activeProps)}
        fps={FPS}
        width={1080}
        height={1080}
        defaultProps={activeProps as unknown as Record<string, unknown>}
        calculateMetadata={notebookMeta as any}
      />

      {/* 4. İslami hareket tasarımı */}
      <Composition
        id="IslamicMotionVideo"
        component={IslamicMotionVideo}
        durationInFrames={2078}
        fps={FPS}
        width={1080}
        height={1920}
        calculateMetadata={() => {
          let frames = 2078;
          try {
            // eslint-disable-next-line @typescript-eslint/no-var-requires
            const c = require('./activeConcept.json');
            if (typeof c?.totalFrames === 'number' && Number.isFinite(c.totalFrames)) {
              frames = Math.max(30, Math.round(c.totalFrames));
            }
          } catch (e) {
            // varsayılan süre
          }
          return { durationInFrames: frames };
        }}
      />

      {/* 5. Elle hazırlanmış özel videolar (kendi index.ts dosyalarıyla da render edilebilir) */}
      <Composition id="OlumSonMu" component={OlumSonMuVideo} durationInFrames={OLUM_FRAMES} fps={FPS} width={1080} height={1920} />
      <Composition id="Hud112" component={Hud112Video} durationInFrames={HUD112_FRAMES} fps={FPS} width={1080} height={1920} />
      <Composition id="CanvasStoryDemo" component={CanvasStoryVideo} durationInFrames={CANVAS_STORY_FRAMES} fps={FPS} width={1080} height={1920} />
      <Composition id="GunesDogmadigindaCanvas" component={GunesDogmadigindaCanvas} durationInFrames={GUNES_CANVAS_FRAMES} fps={FPS} width={1080} height={1920} />
      <Composition id="MedineBatanGunesCanvas" component={MedineBatanGunesCanvas} durationInFrames={MEDINE_CANVAS_FRAMES} fps={FPS} width={1080} height={1920} />
    </>
  );
};
