import React from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { CardItem } from '../types';
import { Icon } from './Icons';
import { clamp, finiteOr, withAlpha } from '../templates/animations/mathUtils';

interface CardGridProps {
  cards: CardItem[];
  startFrame?: number;
  theme?: 'notebook' | 'kraft' | 'chalkboard' | 'parchment' | 'blueprint';
}

const resolveSafeCardIcon = (raw: unknown): string => {
  const cleaned = typeof raw === 'string' ? raw.trim().toLowerCase() : '';
  if (!cleaned || cleaned === 'eye' || cleaned === 'goz' || cleaned === 'face' || cleaned === 'person' || cleaned === 'human') {
    return 'islamic_star';
  }
  return String(raw);
};

export const CardGrid: React.FC<CardGridProps> = ({
  cards,
  startFrame = 15,
  theme = 'notebook',
}) => {
  const frame = Math.max(0, finiteOr(useCurrentFrame(), 0));
  const { fps: rawFps } = useVideoConfig();
  const fps = clamp(rawFps, 1, 120);
  const safeStartFrame = Math.max(0, finiteOr(startFrame, 15));
  const safeCards = Array.isArray(cards) ? cards.filter((c): c is CardItem => Boolean(c && typeof c === 'object')) : [];

  if (safeCards.length === 0) return null;

  const isChalkboard = theme === 'chalkboard';
  const isBlueprint = theme === 'blueprint';
  const isParchment = theme === 'parchment';
  const isKraft = theme === 'kraft';

  return (
    <div
      style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        gap: 24,
        paddingLeft: 40,
        paddingRight: 40,
        marginTop: 40,
        width: '100%',
        boxSizing: 'border-box',
      }}
    >
      {safeCards.map((card, index) => {
        const delay = safeStartFrame + index * 8;
        const currentLocalFrame = Math.max(0, frame - delay);

        const cardSpring = finiteOr(
          spring({
            frame: currentLocalFrame,
            fps,
            config: { damping: 14, mass: 0.7, stiffness: 120 },
          }),
          1
        );

        // Theme adaptive card colors
        const cardBg = isChalkboard
          ? 'rgba(15, 32, 23, 0.88)'
          : isBlueprint
          ? 'rgba(12, 36, 60, 0.92)'
          : isParchment
          ? 'rgba(254, 250, 240, 0.92)'
          : isKraft
          ? 'rgba(254, 252, 245, 0.90)'
          : 'rgba(255, 255, 255, 0.92)';

        const rawColor = typeof card.color === 'string' && card.color.trim() ? card.color : '#1e3a8a';
        const borderColor = isChalkboard
          ? rawColor === '#1e3a8a' ? '#38bdf8' : rawColor
          : isBlueprint
          ? '#38bdf8'
          : isParchment
          ? '#b45309'
          : rawColor;

        const valueColor = isChalkboard || isBlueprint ? '#f8fafc' : isParchment ? '#451a03' : '#0f172a';
        const labelStr = typeof card.label === 'string' ? card.label : '';
        const valueStr = typeof card.value === 'string' || typeof card.value === 'number' ? String(card.value) : '';

        return (
          <div
            key={card.id || index}
            style={{
              width: 290,
              height: 480,
              backgroundColor: cardBg,
              borderRadius: 24,
              border: `3.5px solid ${borderColor}`,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: '30px 16px',
              boxSizing: 'border-box',
              boxShadow: isChalkboard
                ? `0 0 15px ${withAlpha(borderColor, 0.19)}`
                : isBlueprint
                ? '0 0 20px rgba(56, 189, 248, 0.3)'
                : isParchment
                ? '0 8px 18px rgba(120, 53, 15, 0.12)'
                : '0 8px 18px rgba(0, 0, 0, 0.04)',
              transform: `scale(${Math.max(0, cardSpring)}) translateY(${(1 - cardSpring) * 30}px)`,
              opacity: clamp(cardSpring, 0, 1),
            }}
          >
            {/* Top Icon */}
            <div
              style={{
                height: 140,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                filter: isChalkboard || isBlueprint ? 'drop-shadow(0 0 8px rgba(56, 189, 248, 0.4))' : undefined,
              }}
            >
              <Icon name={resolveSafeCardIcon(card.icon)} color={borderColor} size={110} />
            </div>

            {/* Label */}
            <div
              style={{
                fontSize: labelStr.length > 18 ? 30 : 42,
                fontWeight: 700,
                color: borderColor,
                fontStyle: 'italic',
                textAlign: 'center',
                overflowWrap: 'anywhere',
              }}
            >
              {labelStr}
            </div>

            {/* Value */}
            <div
              style={{
                fontSize: valueStr.length > 10 ? 38 : 54,
                fontWeight: 900,
                color: valueColor,
                textAlign: 'center',
                letterSpacing: 1,
                overflowWrap: 'anywhere',
                marginBottom: 8,
                textShadow: isChalkboard || isBlueprint ? '0 0 8px rgba(255,255,255,0.4)' : undefined,
              }}
            >
              {valueStr}
            </div>
          </div>
        );
      })}
    </div>
  );
};
