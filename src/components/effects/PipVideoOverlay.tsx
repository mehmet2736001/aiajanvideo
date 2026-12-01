import React from 'react';
import { interpolate, spring, staticFile, useCurrentFrame, useVideoConfig, Video } from 'remotion';
import { PipVideoItem } from '../../types';
import { clamp, finiteOr } from '../../templates/animations/mathUtils';

export interface PipVideoOverlayProps {
  pipVideos?: PipVideoItem[];
}

const resolveSafePipMediaSrc = (rawUrl: unknown): string => {
  if (typeof rawUrl !== 'string') return '';
  const trimmed = rawUrl.trim();
  if (!trimmed || trimmed.includes('\x00') || trimmed.includes('..')) return '';
  if (/^(https?:|blob:|data:)/i.test(trimmed)) return trimmed;
  const cleanPath = trimmed.replace(/^\/?(public\/)?/, '');
  return staticFile(cleanPath);
};

export const PipVideoOverlay: React.FC<PipVideoOverlayProps> = ({ pipVideos = [] }) => {
  const frame = Math.max(0, finiteOr(useCurrentFrame(), 0));
  const { fps: rawFps } = useVideoConfig();
  const fps = clamp(rawFps, 1, 120);
  const currentTimeSec = frame / fps;

  const safePips = Array.isArray(pipVideos)
    ? pipVideos.filter((pip): pip is PipVideoItem => Boolean(pip && typeof pip === 'object'))
    : [];
  if (safePips.length === 0) return null;

  return (
    <div
      style={{
        position: 'absolute',
        top: 0,
        left: 0,
        width: '100%',
        height: '100%',
        pointerEvents: 'none',
        zIndex: 45,
      }}
    >
      {safePips.map((pip) => {
        const startSec = Math.max(0, finiteOr(pip.startTime ?? 0, 0));
        const endSec = Math.max(startSec + 0.1, finiteOr(pip.endTime ?? 9999, 9999));

        if (currentTimeSec < startSec || currentTimeSec > endSec) {
          return null;
        }

        const resolvedSrc = resolveSafePipMediaSrc(pip.videoUrl);
        if (!resolvedSrc) return null;

        const startFrame = Math.round(startSec * fps);
        const endFrame = Math.max(startFrame + 2, Math.round(endSec * fps));
        const localFrame = Math.max(0, frame - startFrame);

        // Spring entrance animation
        const enterSpring = clamp(
          spring({
            frame: localFrame,
            fps,
            config: { damping: 13, stiffness: 90 },
          }),
          0,
          1.4
        );

        // Fade out at end with monotonic range guarantee
        const fadeStart = Math.min(endFrame - 1, Math.max(startFrame, endFrame - 15));
        const exitOpacity = interpolate(
          frame,
          [fadeStart, endFrame],
          [1, 0],
          { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
        );

        const overallScale = enterSpring;
        const overallOpacity = clamp(finiteOr(pip.opacity ?? 1.0, 1.0), 0, 1) * exitOpacity;

        // Dimensions
        const pipW = clamp(finiteOr(pip.width ?? 340, 340), 40, 1920);
        const rawH = typeof pip.height === 'number' && pip.height > 0 ? finiteOr(pip.height, 0) : 0;
        const pipH = rawH > 0 ? clamp(rawH, 40, 1920) : (pip.shape === 'circle' ? pipW : Math.round(pipW * 1.35));

        // Position coordinates
        let posStyle: React.CSSProperties = {};
        const pos = pip.position || 'top-right';

        if (pip.x !== undefined || pip.y !== undefined) {
          posStyle = {
            left: typeof pip.x === 'number' && Number.isFinite(pip.x) ? `${pip.x}px` : undefined,
            top: typeof pip.y === 'number' && Number.isFinite(pip.y) ? `${pip.y}px` : undefined,
          };
        } else {
          switch (pos) {
            case 'top-left':
              posStyle = { top: 120, left: 40 };
              break;
            case 'bottom-left':
              posStyle = { bottom: 220, left: 40 };
              break;
            case 'bottom-right':
              posStyle = { bottom: 220, right: 40 };
              break;
            case 'center':
              posStyle = { top: '50%', left: '50%', transform: 'translate(-50%, -50%)' };
              break;
            case 'top-right':
            default:
              posStyle = { top: 120, right: 40 };
              break;
          }
        }

        // Shape styling
        let shapeRadius = 24;
        let isCircle = false;
        let isPhone = false;

        if (pip.shape === 'circle') {
          shapeRadius = 9999;
          isCircle = true;
        } else if (pip.shape === 'phone') {
          shapeRadius = 36;
          isPhone = true;
        } else if (pip.shape === 'rectangle') {
          shapeRadius = 8;
        }

        const borderColor = pip.borderColor || '#38bdf8';
        const borderWidth = clamp(finiteOr(pip.borderWidth ?? (isPhone ? 6 : 4), isPhone ? 6 : 4), 0, 24);

        return (
          <div
            key={pip.id || `${startSec}_${pip.videoUrl}`}
            style={{
              position: 'absolute',
              ...posStyle,
              width: pipW,
              height: pipH,
              transform: `${posStyle.transform || ''} scale(${overallScale})`,
              opacity: overallOpacity,
              borderRadius: shapeRadius,
              overflow: 'hidden',
              boxShadow: isCircle
                ? '0 12px 35px rgba(0, 0, 0, 0.7), 0 0 25px rgba(56, 189, 248, 0.35)'
                : '0 20px 50px rgba(0, 0, 0, 0.8), 0 0 30px rgba(0, 0, 0, 0.5)',
              border: `${borderWidth}px solid ${borderColor}`,
              backgroundColor: '#020617',
              zIndex: 50,
            }}
          >
            {/* Phone Speaker Notch if shape is phone */}
            {isPhone && (
              <div
                style={{
                  position: 'absolute',
                  top: 8,
                  left: '50%',
                  transform: 'translateX(-50%)',
                  width: 70,
                  height: 10,
                  borderRadius: 20,
                  backgroundColor: '#0f172a',
                  zIndex: 2,
                  border: '1px solid #334155',
                }}
              />
            )}

            <Video
              src={resolvedSrc}
              volume={pip.muted ? 0 : clamp(finiteOr(pip.volume ?? 1.0, 1.0), 0, 1)}
              muted={pip.muted ?? false}
              loop
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
              }}
            />

            {/* Glowing Accent Ring */}
            <div
              style={{
                position: 'absolute',
                inset: 0,
                borderRadius: shapeRadius,
                boxShadow: 'inset 0 0 15px rgba(0, 0, 0, 0.6)',
                pointerEvents: 'none',
              }}
            />
          </div>
        );
      })}
    </div>
  );
};
