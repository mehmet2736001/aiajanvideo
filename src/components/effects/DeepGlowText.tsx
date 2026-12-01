import React from 'react';
import { useCurrentFrame, interpolate, spring, useVideoConfig } from 'remotion';
import { clamp, finiteOr, withAlpha } from '../../templates/animations/mathUtils';
import { ZAKIRUN_ARABIC_FONT } from '../../fonts';

interface DeepGlowTextProps {
  arabicText?: string;
  turkishMeal?: string;
  keywordHighlight?: string;
  subtext?: string;
  glowColor?: string;
  primaryColor?: string;
  yPosition?: number;
}

/**
 * DeepGlowText (İslami Hareketli Tipografi ve Derin Parlama Bileşeni)
 * 
 * Sufariq, Yaqeen ve Visual Deen ekolünün en belirgin özelliği olan
 * Uthmani Mushaf hattı ve Türkçe mealin içten dışa 3 kademeli altın
 * ışımasıyla (Deep Glow) parıldamasını sağlayan sinematik tipografi motoru.
 */
export const DeepGlowText: React.FC<DeepGlowTextProps> = ({
  arabicText,
  turkishMeal,
  keywordHighlight,
  subtext,
  glowColor = '#f3d081',
  primaryColor = '#f8fafc',
  yPosition = 500,
}) => {
  const frame = Math.max(0, finiteOr(useCurrentFrame(), 0));
  const { fps: rawFps } = useVideoConfig();
  const fps = clamp(rawFps, 1, 120);
  const safeY = clamp(finiteOr(yPosition, 500), 40, 1720);

  // Entrance spring animation
  const enterScale = finiteOr(
    spring({
      frame,
      fps,
      config: { damping: 16, stiffness: 80 },
    }),
    1
  );

  const enterOpacity = interpolate(frame, [0, 15], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  // Breathing spiritual luminescence
  const glowIntensity = 1 + Math.sin(frame * 0.05) * 0.16;
  const safeArabic = typeof arabicText === 'string' ? arabicText : '';
  const safeMeal = typeof turkishMeal === 'string' ? turkishMeal : '';
  const safeKeyword = typeof keywordHighlight === 'string' && keywordHighlight.trim().length > 0 ? keywordHighlight.trim() : '';
  const safeSubtext = typeof subtext === 'string' && subtext.trim().length > 0 ? subtext.toLocaleUpperCase('tr-TR') : '';
  const arabicFontSize =
    safeArabic.length > 380 ? '28px' : safeArabic.length > 240 ? '34px' : safeArabic.length > 120 ? '44px' : '56px';
  const keywordRegex = safeKeyword ? new RegExp(`(${safeKeyword.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'i') : null;

  return (
    <div
      style={{
        position: 'absolute',
        top: safeY,
        left: 0,
        width: 1080,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '0 60px',
        textAlign: 'center',
        zIndex: 25,
        opacity: enterOpacity,
        transform: `scale(${enterScale})`,
        pointerEvents: 'none',
      }}
    >
      {/* Arabic Calligraphy with 3-Layer Deep Glow */}
      {safeArabic && (
        <div
          style={{
            fontFamily: ZAKIRUN_ARABIC_FONT,
            fontSize: arabicFontSize,
            lineHeight: safeArabic.length > 240 ? '1.45' : '1.6',
            unicodeBidi: 'plaintext',
            overflowWrap: 'anywhere',
            maxWidth: '940px',
            color: '#ffffff',
            direction: 'rtl',
            marginBottom: '24px',
            textShadow: `
              0 0 10px ${glowColor},
              0 0 25px ${glowColor},
              0 0 60px ${withAlpha(glowColor, 0.67)},
              0 0 100px ${withAlpha(glowColor, 0.27)}
            `,
            transform: `scale(${glowIntensity})`,
            transition: 'transform 0.1s ease',
          }}
        >
          {safeArabic}
        </div>
      )}

      {/* Turkish Meaning with Accent Highlight */}
      {safeMeal && (
        <div
          style={{
            fontFamily: "'Cinzel', 'Cormorant Garamond', Georgia, serif",
            fontSize: safeMeal.length > 220 ? '26px' : '32px',
            lineHeight: '1.5',
            color: primaryColor,
            maxWidth: '960px',
            letterSpacing: '0.5px',
            overflowWrap: 'anywhere',
            textShadow: '0 4px 16px rgba(0, 0, 0, 0.9)',
          }}
        >
          {keywordRegex ? (
            <span>
              {safeMeal.split(keywordRegex).map((part, i) => {
                const isMatch = part.toLocaleLowerCase('tr-TR') === safeKeyword.toLocaleLowerCase('tr-TR');
                return isMatch ? (
                  <span
                    key={i}
                    style={{
                      color: glowColor,
                      fontWeight: 700,
                      textShadow: `0 0 16px ${glowColor}, 0 0 35px ${withAlpha(glowColor, 0.53)}`,
                      padding: '0 6px',
                    }}
                  >
                    {part}
                  </span>
                ) : (
                  <React.Fragment key={i}>{part}</React.Fragment>
                );
              })}
            </span>
          ) : (
            safeMeal
          )}
        </div>
      )}

      {/* Surah Citation & Reference Badge */}
      {safeSubtext && (
        <div
          style={{
            marginTop: '20px',
            padding: '6px 20px',
            borderRadius: '9999px',
            border: `1px solid ${withAlpha(glowColor, 0.27)}`,
            background: 'rgba(5, 8, 20, 0.75)',
            backdropFilter: 'blur(8px)',
            fontFamily: "'Cinzel', 'Georgia', serif",
            fontSize: '18px',
            letterSpacing: '2px',
            color: glowColor,
            overflowWrap: 'anywhere',
            boxShadow: `0 0 20px ${withAlpha(glowColor, 0.13)}`,
          }}
        >
          {safeSubtext}
        </div>
      )}
    </div>
  );
};
