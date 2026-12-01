import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { clamp, finiteOr } from '../../templates/animations/mathUtils';

interface StrikethroughTextProps {
  prefixText?: string;
  strikeText: string;
  suffixText?: string;
  startFrame?: number;
  strikeDuration?: number;
  textColor?: string;
  strikeColor?: string;
  fontSize?: number;
  theme?: string;
}

export const StrikethroughText: React.FC<StrikethroughTextProps> = ({
  prefixText = 'SIRADAN BİR FİİL DEĞİL',
  strikeText = '"YARATMAK"',
  suffixText = '',
  startFrame = 25,
  strikeDuration = 20,
  textColor = '#ffffff',
  strikeColor = '#ef4444',
  fontSize = 68,
}) => {
  const frame = Math.max(0, finiteOr(useCurrentFrame(), 0));
  const { fps: rawFps } = useVideoConfig();
  const fps = clamp(rawFps, 1, 120);
  const safeStartFrame = Math.max(0, finiteOr(startFrame, 25));
  const safeStrikeDuration = Math.max(1, finiteOr(strikeDuration, 20));
  const safeFontSize = clamp(finiteOr(fontSize, 68), 16, 160);
  const safePrefix = typeof prefixText === 'string' && prefixText.trim() ? prefixText.toLocaleUpperCase('tr-TR') : '';
  const safeStrike = typeof strikeText === 'string' ? strikeText : '';
  const safeSuffix = typeof suffixText === 'string' ? suffixText : '';

  // Entrance spring
  const scale = finiteOr(
    spring({
      frame,
      fps,
      config: { damping: 14, mass: 0.8 },
    }),
    1
  );

  // Animated strike line width progress (0% to 105%) with strict monotonic bounds
  const strikeProgress = interpolate(
    frame,
    [safeStartFrame, safeStartFrame + safeStrikeDuration],
    [0, 105],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
  );

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        textAlign: 'center',
        transform: `scale(${scale})`,
        margin: '12px 0 8px 0',
      }}
    >
      {safePrefix && (
        <div
          style={{
            fontSize: safeFontSize * 0.45,
            fontWeight: 800,
            color: '#fbbf24',
            letterSpacing: 2,
            marginBottom: 6,
            overflowWrap: 'anywhere',
          }}
        >
          {safePrefix}
        </div>
      )}

      {/* Word to be crossed out */}
      <div
        style={{
          position: 'relative',
          display: 'inline-block',
          padding: '4px 16px',
        }}
      >
        <span
          style={{
            fontSize: safeFontSize,
            fontWeight: 900,
            color: strikeProgress >= 80 ? 'rgba(255, 255, 255, 0.45)' : textColor,
            letterSpacing: 3,
            overflowWrap: 'anywhere',
            transition: 'color 0.2s ease',
          }}
        >
          {safeStrike}
        </span>

        {/* The Animated Red Strike Line */}
        <div
          style={{
            position: 'absolute',
            left: 0,
            top: '52%',
            height: 7,
            width: `${strikeProgress}%`,
            backgroundColor: strikeColor,
            borderRadius: 4,
            transform: 'translateY(-50%) rotate(-1.5deg)',
            boxShadow: `0 0 16px ${strikeColor}`,
          }}
        />
      </div>

      {safeSuffix && (
        <div
          style={{
            fontSize: safeFontSize * 0.5,
            fontWeight: 700,
            color: '#94a3b8',
            marginTop: 8,
            overflowWrap: 'anywhere',
          }}
        >
          {safeSuffix}
        </div>
      )}
    </div>
  );
};
