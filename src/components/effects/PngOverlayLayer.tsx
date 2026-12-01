import React from 'react';
import { Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { OverlayImageItem } from '../../types';
import { clamp, finiteOr } from '../../templates/animations/mathUtils';

export interface PngOverlayLayerProps {
  overlayImages?: OverlayImageItem[];
}

const resolveSafeOverlayImageSrc = (rawUrl: unknown): string => {
  if (typeof rawUrl !== 'string') return '';
  const trimmed = rawUrl.trim();
  if (!trimmed || trimmed.includes('\x00') || trimmed.includes('..')) return '';
  if (/^(https?:|blob:|data:)/i.test(trimmed)) return trimmed;
  const cleanPath = trimmed.replace(/^\/?(public\/)?/, '');
  return staticFile(cleanPath);
};

export const PngOverlayLayer: React.FC<PngOverlayLayerProps> = ({ overlayImages = [] }) => {
  const frame = Math.max(0, finiteOr(useCurrentFrame(), 0));
  const { fps: rawFps } = useVideoConfig();
  const fps = clamp(rawFps, 1, 120);
  const currentTimeSec = frame / fps;

  const safeOverlays = Array.isArray(overlayImages)
    ? overlayImages.filter((ov): ov is OverlayImageItem => Boolean(ov && typeof ov === 'object'))
    : [];
  if (safeOverlays.length === 0) return null;

  return (
    <div
      style={{
        position: 'absolute',
        top: 0,
        left: 0,
        width: '100%',
        height: '100%',
        pointerEvents: 'none',
        zIndex: 42,
      }}
    >
      {safeOverlays.map((ov) => {
        const startSec = Math.max(0, finiteOr(ov.startTime ?? 0, 0));
        const endSec = Math.max(startSec + 0.1, finiteOr(ov.endTime ?? 9999, 9999));

        if (currentTimeSec < startSec || currentTimeSec > endSec) {
          return null;
        }

        const resolvedSrc = resolveSafeOverlayImageSrc(ov.imageUrl);
        if (!resolvedSrc) return null;

        const startFrame = Math.round(startSec * fps);
        const endFrame = Math.max(startFrame + 2, Math.round(endSec * fps));
        const localFrame = Math.max(0, frame - startFrame);

        // Animations
        const anim = ov.animation || 'bounce';
        let scale = 1;
        let translateY = 0;
        let rotate = finiteOr(ov.rotation ?? 0, 0);

        if (anim === 'bounce') {
          scale = clamp(
            spring({
              frame: localFrame,
              fps,
              config: { damping: 12, stiffness: 100 },
            }),
            0,
            1.5
          );
        } else if (anim === 'slide_up') {
          const slideSpring = clamp(
            spring({
              frame: localFrame,
              fps,
              config: { damping: 14, stiffness: 80 },
            }),
            0,
            1.5
          );
          translateY = interpolate(slideSpring, [0, 1], [60, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
        } else if (anim === 'spin') {
          rotate += localFrame * 1.5;
        }

        // Fade in & out with monotonic bounds
        const fadeIn = interpolate(localFrame, [0, 12], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
        const fadeStart = Math.min(endFrame - 1, Math.max(startFrame, endFrame - 12));
        const fadeOut = interpolate(frame, [fadeStart, endFrame], [1, 0], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        });
        const currentOpacity = clamp(finiteOr(ov.opacity ?? 1.0, 1.0), 0, 1) * fadeIn * fadeOut;

        // Positioning
        let posStyle: React.CSSProperties = {};
        const pos = ov.position || 'top-right';

        if (ov.x !== undefined || ov.y !== undefined) {
          posStyle = {
            left: typeof ov.x === 'number' && Number.isFinite(ov.x) ? `${ov.x}px` : undefined,
            top: typeof ov.y === 'number' && Number.isFinite(ov.y) ? `${ov.y}px` : undefined,
          };
        } else {
          switch (pos) {
            case 'top-left':
              posStyle = { top: 90, left: 50 };
              break;
            case 'bottom-left':
              posStyle = { bottom: 180, left: 50 };
              break;
            case 'bottom-right':
              posStyle = { bottom: 180, right: 50 };
              break;
            case 'center':
              posStyle = { top: '50%', left: '50%', transform: 'translate(-50%, -50%)' };
              break;
            case 'top-banner':
              posStyle = { top: 40, left: '50%', transform: 'translateX(-50%)' };
              break;
            case 'bottom-banner':
              posStyle = { bottom: 120, left: '50%', transform: 'translateX(-50%)' };
              break;
            case 'top-right':
            default:
              posStyle = { top: 90, right: 50 };
              break;
          }
        }

        const width = clamp(finiteOr(ov.width ?? 180, 180), 20, 1920);
        const height = typeof ov.height === 'number' && ov.height > 0 ? clamp(finiteOr(ov.height, 0), 20, 1920) : undefined;

        return (
          <div
            key={ov.id || `${startSec}_${ov.imageUrl}`}
            style={{
              position: 'absolute',
              ...posStyle,
              width,
              height: height ? height : 'auto',
              transform: `${posStyle.transform || ''} translateY(${translateY}px) scale(${scale}) rotate(${rotate}deg)`,
              opacity: currentOpacity,
              filter: 'drop-shadow(0 10px 20px rgba(0,0,0,0.45))',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <Img
              src={resolvedSrc}
              style={{
                width: '100%',
                height: height ? '100%' : 'auto',
                objectFit: 'contain',
              }}
            />
          </div>
        );
      })}
    </div>
  );
};
