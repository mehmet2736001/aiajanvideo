import React from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { Icon } from '../Icons';
import { clamp, finiteOr, withAlpha } from '../../templates/animations/mathUtils';

interface IconGridProps {
  title?: string;
  subtitle?: string;
  iconType?: 'fingerprint' | 'star' | 'dna' | 'atom' | 'human';
  itemCount?: number;
  accentColor?: string;
  badgeText?: string;
}

const resolveSafeGridIcon = (raw: unknown): 'fingerprint' | 'star' | 'dna' | 'atom' => {
  const clean = typeof raw === 'string' ? raw.trim().toLowerCase() : '';
  return clean === 'star' || clean === 'dna' || clean === 'atom' || clean === 'fingerprint' ? clean : 'fingerprint';
};

export const IconGridExplosion: React.FC<IconGridProps> = ({
  title = 'MİLYARLARCA İNSAN',
  subtitle = 'HİÇBİRİNİN PARMAK İZİ AYNI DEĞİL',
  iconType = 'fingerprint',
  itemCount = 12,
  accentColor = '#facc15',
  badgeText,
}) => {
  const frame = Math.max(0, finiteOr(useCurrentFrame(), 0));
  const { fps: rawFps } = useVideoConfig();
  const fps = clamp(rawFps, 1, 120);
  const safeCount = Math.max(0, Math.min(16, Math.round(finiteOr(itemCount, 12))));
  const safeAccent = typeof accentColor === 'string' && accentColor.trim() ? accentColor : '#facc15';
  const safeTitle = typeof title === 'string' ? title.trim() : '';
  const titleParts = safeTitle ? safeTitle.split(/\s+/).filter(Boolean) : [];
  const badgeUpper = typeof badgeText === 'string' && badgeText.trim() ? badgeText.toLocaleUpperCase('tr-TR') : '';
  const safeSub = typeof subtitle === 'string' ? subtitle : '';
  const safeIcon = resolveSafeGridIcon(iconType);

  const items = Array.from({ length: safeCount });

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '10px 30px',
        width: '100%',
      }}
    >
      {/* Top Badge */}
      {badgeUpper && (
        <div
          style={{
            fontSize: 24,
            fontWeight: 800,
            color: safeAccent,
            border: `2px solid ${withAlpha(safeAccent, 0.38)}`,
            borderRadius: 30,
            padding: '6px 24px',
            marginBottom: 16,
            letterSpacing: 2,
            backgroundColor: withAlpha(safeAccent, 0.08),
            overflowWrap: 'anywhere',
            textAlign: 'center',
          }}
        >
          {badgeUpper}
        </div>
      )}

      {/* Main Title */}
      {titleParts.length > 0 && (
        <h2
          style={{
            fontSize: safeTitle.length > 26 ? 48 : 64,
            fontWeight: 900,
            color: '#ffffff',
            letterSpacing: 2,
            textAlign: 'center',
            marginBottom: 32,
            lineHeight: 1.1,
            overflowWrap: 'anywhere',
            textShadow: '0 4px 20px rgba(0,0,0,0.8)',
          }}
        >
          {titleParts[0]}{' '}
          <span style={{ color: safeAccent, textShadow: `0 0 24px ${withAlpha(safeAccent, 0.5)}` }}>
            {titleParts.slice(1).join(' ')}
          </span>
        </h2>
      )}

      {/* 3x4 Icon Matrix */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(4, 1fr)',
          gap: 22,
          width: '100%',
          maxWidth: 720,
          marginBottom: 36,
        }}
      >
        {items.map((_, i) => {
          // Staggered spring entrance
          const delay = i * 2;
          const scale = finiteOr(
            spring({
              frame: Math.max(0, frame - delay),
              fps,
              config: { damping: 12, mass: 0.6 },
            }),
            1
          );

          // Gentle ambient pulse
          const pulse = Math.sin((frame + i * 15) * 0.08) * 0.06;

          return (
            <div
              key={i}
              style={{
                transform: `scale(${Math.max(0, scale + pulse)})`,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                background: 'radial-gradient(circle, rgba(250, 204, 21, 0.12) 0%, rgba(10, 16, 26, 0.6) 80%)',
                border: `1.5px solid ${withAlpha(safeAccent, 0.25)}`,
                borderRadius: 20,
                padding: 16,
                boxShadow: `0 8px 24px rgba(0,0,0,0.4), inset 0 0 16px ${withAlpha(safeAccent, 0.08)}`,
              }}
            >
              <Icon name={safeIcon} size={64} color={safeAccent} />
            </div>
          );
        })}
      </div>

      {/* Subtitle / Takeaway */}
      {safeSub && (
        <p
          style={{
            fontSize: safeSub.length > 52 ? 32 : 42,
            fontWeight: 800,
            color: '#ffffff',
            letterSpacing: 1.5,
            textAlign: 'center',
            maxWidth: 820,
            lineHeight: 1.25,
            overflowWrap: 'anywhere',
            textShadow: '0 2px 12px rgba(0,0,0,0.8)',
          }}
        >
          {safeSub}
        </p>
      )}
    </div>
  );
};
