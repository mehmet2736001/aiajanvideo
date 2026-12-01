import React from 'react';
import { Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { clamp, finiteOr } from '../../templates/animations/mathUtils';

export interface TornPaperImageProps {
  imageSrc: string;
  caption?: string;
  rotation?: number;
  width?: number;
  style?: React.CSSProperties;
  isRTL?: boolean;
}

const resolveSafeTornImageSrc = (rawUrl: unknown): string => {
  if (typeof rawUrl !== 'string') return '';
  const trimmed = rawUrl.trim();
  if (!trimmed || trimmed.includes('\x00') || trimmed.includes('..')) return '';
  if (/^(https?:|blob:|data:)/i.test(trimmed)) return trimmed;
  return staticFile(trimmed.replace(/^\/?(public\/)?/, ''));
};

export const TornPaperImage: React.FC<TornPaperImageProps> = ({
  imageSrc,
  caption,
  rotation = 1.8,
  width = 620,
  style = {},
  isRTL = false,
}) => {
  const frame = Math.max(0, finiteOr(useCurrentFrame(), 0));
  const { fps: rawFps } = useVideoConfig();
  const fps = clamp(rawFps, 1, 120);
  const safeWidth = clamp(finiteOr(width, 620), 80, 1800);
  const safeRotation = clamp(finiteOr(rotation, 1.8), -45, 45);

  const entrance = finiteOr(
    spring({
      frame,
      fps,
      config: { damping: 13, stiffness: 95 },
    }),
    1
  );

  const scale = interpolate(entrance, [0, 1], [0.92, 1.0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const opacity = interpolate(frame, [0, 12], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const subtleFloat = Math.sin(frame / 28) * 3;

  const fullSrc = resolveSafeTornImageSrc(imageSrc);
  const safeCaption = typeof caption === 'string' && caption.trim() ? caption : '';

  return (
    <div
      style={{
        position: 'relative',
        display: 'inline-block',
        userSelect: 'none',
        transform: `translateY(${subtleFloat}px) scale(${scale}) rotate(${safeRotation}deg)`,
        opacity,
        filter: 'drop-shadow(0 20px 30px rgba(0,0,0,0.6))',
        ...style
      }}
    >
      {/* Tape Strip across the center top */}
      <div
        style={{
          position: 'absolute',
          top: -12,
          left: '50%',
          transform: 'translateX(-50%) rotate(-2deg)',
          zIndex: 20,
          pointerEvents: 'none',
          width: 140,
          height: 32,
          backgroundColor: 'rgba(235, 220, 190, 0.7)',
          borderLeft: '2px dashed rgba(180, 160, 120, 0.5)',
          borderRight: '2px dashed rgba(180, 160, 120, 0.5)',
          boxShadow: '0 4px 6px rgba(0,0,0,0.15)'
        }}
      />

      {/* Torn Paper Body */}
      <div
        style={{
          width: safeWidth,
          padding: 12,
          backgroundColor: '#fdfbf7',
          border: '2px solid rgba(168, 162, 158, 0.7)',
          clipPath: 'polygon(0% 2%, 3% 0%, 97% 1%, 100% 3%, 99% 97%, 97% 100%, 3% 99%, 0% 97%)',
          boxShadow: 'inset 0 0 15px rgba(0,0,0,0.06)',
          boxSizing: 'border-box'
        }}
      >
        <div
          style={{
            position: 'relative',
            overflow: 'hidden',
            width: '100%',
            height: Math.round(safeWidth * 0.75),
            borderRadius: 2,
            backgroundColor: '#000000'
          }}
        >
          {fullSrc && (
            <Img
              src={fullSrc}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
              }}
            />
          )}
          <div
            style={{
              position: 'absolute',
              top: 0,
              left: 0,
              right: 0,
              bottom: 0,
              pointerEvents: 'none',
              background: 'linear-gradient(to bottom, rgba(0,0,0,0.15) 0%, transparent 20%, transparent 80%, rgba(0,0,0,0.3) 100%)'
            }}
          />
        </div>

        {safeCaption && (
          <div
            style={{
              paddingTop: 10,
              paddingBottom: 4,
              textAlign: 'center',
              direction: isRTL ? 'rtl' : 'ltr',
              unicodeBidi: 'plaintext',
              overflowWrap: 'anywhere',
              fontWeight: 700,
              color: '#292524',
              fontSize: safeCaption.length > 80 ? 20 : (isRTL ? 28 : 26),
              fontFamily: isRTL ? '"Zakirun", "Zakirun-Regular", "Amiri", "Traditional Arabic", "Cairo", serif' : '"Caveat", "Kalam", cursive',
              letterSpacing: isRTL ? 'normal' : '0.04em'
            }}
          >
            {safeCaption}
          </div>
        )}
      </div>
    </div>
  );
};
