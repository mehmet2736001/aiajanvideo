import React from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { TriConceptData } from '../../types';
import { Icon } from '../Icons';
import { clamp, finiteOr, withAlpha } from '../../templates/animations/mathUtils';

interface TriConceptProps {
  data?: TriConceptData;
  theme?: string;
}

const resolveNonFigurativeIcon = (raw: unknown): string => {
  const cleaned = typeof raw === 'string' ? raw.trim().toLowerCase() : '';
  if (!cleaned || cleaned === 'eye' || cleaned === 'goz' || cleaned === 'face' || cleaned === 'person' || cleaned === 'human') {
    return 'islamic_star';
  }
  return String(raw);
};

export const TriConceptView: React.FC<TriConceptProps> = ({ data, theme: _theme = 'dark_minimalist' }) => {
  const frame = Math.max(0, finiteOr(useCurrentFrame(), 0));
  const { fps: rawFps } = useVideoConfig();
  const fps = clamp(rawFps, 1, 120);

  const c1 = data?.concept1 || { title: 'TEFEKKÜR', subtitle: 'İlim & Akıl', icon: 'islamic_star', color: '#38bdf8' };
  const c2 = data?.concept2 || { title: 'MİZAN', subtitle: 'Ölçü & Denge', icon: 'scale', color: '#10b981' };
  const c3 = data?.concept3 || { title: 'HİKMET', subtitle: 'Vahiy & Kitap', icon: 'book', color: '#facc15' };

  const concepts = [c1, c2, c3];
  const badgeUpper = typeof data?.badge === 'string' && data.badge.trim() ? data.badge.toLocaleUpperCase('tr-TR') : '';
  const bottomUpper =
    typeof data?.bottomNote === 'string' && data.bottomNote.trim() ? data.bottomNote.toLocaleUpperCase('tr-TR') : '';

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '20px 24px',
        width: '100%',
      }}
    >
      {/* Top Badge */}
      {badgeUpper && (
        <div
          style={{
            fontSize: 26,
            fontWeight: 800,
            color: '#facc15',
            backgroundColor: 'rgba(250, 204, 21, 0.12)',
            border: '2px solid rgba(250, 204, 21, 0.4)',
            borderRadius: 30,
            padding: '6px 26px',
            marginBottom: 28,
            letterSpacing: 2,
            overflowWrap: 'anywhere',
            textAlign: 'center',
          }}
        >
          {badgeUpper}
        </div>
      )}

      {/* 3 Concept Cards in Row */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(3, 1fr)',
          gap: 20,
          width: '100%',
          maxWidth: 920,
          marginBottom: 36,
        }}
      >
        {concepts.map((c, i) => {
          const delay = i * 4;
          const scale = finiteOr(
            spring({
              frame: Math.max(0, frame - delay),
              fps,
              config: { damping: 13, mass: 0.7 },
            }),
            1
          );

          const float = Math.sin((frame + i * 20) * 0.08) * 8;
          const cardColor = typeof c.color === 'string' && c.color.trim() ? c.color : '#38bdf8';
          const cardTitle = typeof c.title === 'string' ? c.title : '';
          const titleFontSize = cardTitle.length > 14 ? 26 : cardTitle.length > 9 ? 32 : 38;

          return (
            <div
              key={i}
              style={{
                transform: `scale(${Math.max(0, scale)}) translateY(${float}px)`,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                textAlign: 'center',
                background: 'linear-gradient(180deg, rgba(15, 23, 42, 0.85) 0%, rgba(8, 12, 20, 0.95) 100%)',
                border: `2px solid ${withAlpha(cardColor, 0.38)}`,
                borderRadius: 24,
                padding: '32px 16px',
                boxShadow: `0 12px 32px rgba(0,0,0,0.5), 0 0 24px ${withAlpha(cardColor, 0.15)}`,
              }}
            >
              {/* Icon Container */}
              <div
                style={{
                  width: 90,
                  height: 90,
                  borderRadius: '50%',
                  backgroundColor: withAlpha(cardColor, 0.12),
                  border: `2px solid ${withAlpha(cardColor, 0.5)}`,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  marginBottom: 18,
                  boxShadow: `0 0 20px ${withAlpha(cardColor, 0.25)}`,
                }}
              >
                <Icon name={resolveNonFigurativeIcon(c.icon)} size={48} color={cardColor} />
              </div>

              {/* Title */}
              <div
                style={{
                  fontSize: titleFontSize,
                  fontWeight: 900,
                  color: '#ffffff',
                  letterSpacing: 1.5,
                  marginBottom: 6,
                  overflowWrap: 'anywhere',
                }}
              >
                {cardTitle}
              </div>

              {/* Subtitle */}
              {c.subtitle && (
                <div
                  style={{
                    fontSize: 22,
                    fontWeight: 600,
                    color: '#94a3b8',
                    overflowWrap: 'anywhere',
                  }}
                >
                  {c.subtitle}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Bottom Takeaway Note */}
      {bottomUpper && (
        <div
          style={{
            fontSize: 34,
            fontWeight: 800,
            color: '#fbbf24',
            letterSpacing: 2,
            textAlign: 'center',
            overflowWrap: 'anywhere',
            textShadow: '0 2px 14px rgba(251, 191, 36, 0.4)',
          }}
        >
          {bottomUpper}
        </div>
      )}
    </div>
  );
};
