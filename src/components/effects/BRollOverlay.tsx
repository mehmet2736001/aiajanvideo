import React from 'react';
import { interpolate, staticFile, useCurrentFrame, useVideoConfig, Video } from 'remotion';
import { clamp, finiteOr } from '../../templates/animations/mathUtils';

export interface BRollOverlayProps {
  type?: 'none' | 'cosmic' | 'clouds' | 'waves' | 'ink' | 'gold_dust' | string;
  brollUrl?: string;
  opacity?: number;
  blendMode?: 'screen' | 'overlay' | 'soft-light' | 'normal';
}

const resolveSafeBrollSrc = (rawUrl: unknown): string => {
  if (typeof rawUrl !== 'string') return '';
  const trimmed = rawUrl.trim();
  if (!trimmed || trimmed.includes('\x00') || trimmed.includes('..')) return '';
  if (/^(https?:|blob:|data:)/i.test(trimmed)) return trimmed;
  const clean = trimmed.replace(/^\/?(public\/)?/, '');
  return staticFile(clean);
};

export const BRollOverlay: React.FC<BRollOverlayProps> = ({
  type = 'cosmic',
  brollUrl,
  opacity = 0.8,
  blendMode = 'normal',
}) => {
  const frame = Math.max(0, finiteOr(useCurrentFrame(), 0));
  const rawCfg = useVideoConfig();
  const safeDuration = Math.max(1, finiteOr(rawCfg.durationInFrames, 150));
  const compWidth = Math.max(1, finiteOr(rawCfg.width, 1080));
  const compHeight = Math.max(1, finiteOr(rawCfg.height, 1920));
  const safeOpacity = clamp(finiteOr(opacity, 0.8), 0, 1);

  // If explicitly none and no url, render nothing
  if ((!type || type === 'none') && !brollUrl) {
    return null;
  }

  // Resolve video path
  let videoPath = typeof brollUrl === 'string' && brollUrl.trim() ? brollUrl.trim() : '';
  const validBrollList = ['cosmic', 'clouds', 'waves', 'ink', 'gold_dust'];
  if (!videoPath) {
    if (type && validBrollList.includes(type)) {
      videoPath = 'broll/' + type + '.mp4';
    } else {
      videoPath = 'broll/gold_dust.mp4';
    }
  }

  const resolvedSrc = resolveSafeBrollSrc(videoPath);
  if (!resolvedSrc) return null;

  // Subtle slow cinematic drift/zoom with strict monotonic bounds
  const zoom = interpolate(frame, [0, safeDuration], [1.0, 1.06], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <div
      style={{
        position: 'absolute',
        top: 0,
        left: 0,
        width: compWidth,
        height: compHeight,
        zIndex: 1,
        pointerEvents: 'none',
        overflow: 'hidden',
      }}
    >
      {/* Background Animated Video */}
      <div
        style={{
          width: '100%',
          height: '100%',
          position: 'absolute',
          top: 0,
          left: 0,
          opacity: safeOpacity,
          mixBlendMode: blendMode,
        }}
      >
        <Video
          src={resolvedSrc}
          loop
          muted
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            transform: `scale(${zoom})`,
            filter: 'contrast(1.08) brightness(0.95) saturate(1.15)',
          }}
        />
      </div>

      {/* Cinematic Dark Vignette & Edge Shadow Layer for Text Legibility */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          width: '100%',
          height: '100%',
          background:
            'radial-gradient(ellipse at center, rgba(5,7,14,0.2) 0%, rgba(5,7,14,0.65) 70%, rgba(3,5,10,0.85) 100%)',
          pointerEvents: 'none',
        }}
      />
    </div>
  );
};
