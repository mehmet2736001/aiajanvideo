import React from 'react';
import { useCurrentFrame, spring, useVideoConfig } from 'remotion';
import { clamp, finiteOr } from '../../templates/animations/mathUtils';

export type SilhouettePosture = 'sujood' | 'dua' | 'traveler' | 'contemplation';

interface HalalSilhouetteRigProps {
  posture?: SilhouettePosture;
  scale?: number;
  xOffset?: number;
  yOffset?: number;
  glowColor?: string;
  rimColor?: string;
  showAuraParticles?: boolean;
}

/**
 * HalalSilhouetteRig (%100 Hanefi Fikhina Uygun Mimari & Geometrik Atmosfer Katmani)
 * 
 * Insan, yuz, el, beden veya canli sureti kesinlikle icermez.
 * Mihrap kemeri, kandil isigi, Rub'ul-Hizb yildizi, hilal ve ufuk kemeri gibi
 * soyut İslami mimari ve nur motiflerini altin kenar isigiyla canlandirir.
 */
export const HalalSilhouetteRig: React.FC<HalalSilhouetteRigProps> = ({
  posture = 'sujood',
  scale = 1.0,
  xOffset = 0,
  yOffset = 0,
  glowColor: _glowColor = 'rgba(243, 208, 129, 0.45)',
  rimColor = '#f3d081',
  showAuraParticles = true,
}) => {
  const frame = Math.max(0, finiteOr(useCurrentFrame(), 0));
  const rawCfg = useVideoConfig();
  const fps = clamp(rawCfg.fps, 1, 120);
  const compWidth = Math.max(1, finiteOr(rawCfg.width, 1080));
  const compHeight = Math.max(1, finiteOr(rawCfg.height, 1920));
  const safeScale = clamp(finiteOr(scale, 1.0), 0.1, 3.0);
  const safeX = finiteOr(xOffset, 0);
  const safeY = finiteOr(yOffset, 0);

  // Gentle spiritual breathing cycle
  const breath = Math.sin(frame * 0.045) * 0.025;
  const pulseAura = 0.85 + Math.sin(frame * 0.06) * 0.15;

  // Entrance spring
  const enterScale = finiteOr(
    spring({
      frame,
      fps,
      config: { damping: 14, stiffness: 60 },
    }),
    1
  );

  // Pure aniconic Islamic architecture & geometric motifs (zero human/animal silhouettes)
  const getSacredGeometryContent = () => {
    switch (posture) {
      case 'sujood':
        // Sacred Pointed Mihrab Arch & Suspended Mosque Lamp (Kandil)
        return (
          <g transform="translate(240, 950)">
            <ellipse cx="300" cy="660" rx="380" ry="24" fill="url(#groundGlow)" opacity={0.6 * pulseAura} />
            <path
              d="M 110 660 L 110 340 Q 115 170 300 70 Q 485 170 490 340 L 490 660"
              fill="#060913"
              fillOpacity="0.65"
              stroke={rimColor}
              strokeWidth="4"
              filter="url(#silhouetteGlow)"
            />
            <line x1="300" y1="70" x2="300" y2="270" stroke={rimColor} strokeWidth="2.5" strokeDasharray="6 6" />
            <polygon
              points="300,270 335,340 300,400 265,340"
              fill="#060913"
              stroke={rimColor}
              strokeWidth="3.5"
              filter="url(#silhouetteGlow)"
            />
            <circle cx="300" cy="340" r="14" fill="#fef08a" opacity={pulseAura} />
          </g>
        );

      case 'dua':
        // Ascending Rub'ul-Hizb 8-Pointed Star & Vertical Nur Axis
        return (
          <g transform="translate(320, 920)">
            <ellipse cx="220" cy="240" rx="190" ry="260" fill="url(#groundGlow)" opacity={0.28 * pulseAura} />
            <rect
              x="120"
              y="180"
              width="200"
              height="200"
              fill="#060913"
              fillOpacity="0.55"
              stroke={rimColor}
              strokeWidth="3.5"
              filter="url(#silhouetteGlow)"
            />
            <rect
              x="120"
              y="180"
              width="200"
              height="200"
              fill="#060913"
              fillOpacity="0.55"
              stroke={rimColor}
              strokeWidth="3.5"
              transform="rotate(45 220 280)"
              filter="url(#silhouetteGlow)"
            />
            <circle cx="220" cy="280" r="38" fill="#060913" stroke={rimColor} strokeWidth="3" />
          </g>
        );

      case 'traveler':
        // Desert Horizon Sand Dunes & Guiding Crescent Beacon
        return (
          <g transform="translate(200, 960)">
            <path
              d="M 40 580 Q 220 430 400 520 Q 560 440 680 580 Z"
              fill="#060913"
              stroke={rimColor}
              strokeWidth="3.5"
              filter="url(#silhouetteGlow)"
            />
            <path
              d="M 380 120 A 75 75 0 1 0 380 270 A 56 56 0 1 1 380 120 Z"
              fill="#fef08a"
              stroke={rimColor}
              strokeWidth="2.5"
              opacity={pulseAura}
              filter="url(#silhouetteGlow)"
            />
          </g>
        );

      case 'contemplation':
      default:
        // Celestial Horizon Rings & Geometric Dome Frame
        return (
          <g transform="translate(240, 940)">
            <circle cx="300" cy="300" r="210" fill="none" stroke={rimColor} strokeWidth="3" strokeDasharray="10 12" opacity={pulseAura} />
            <circle cx="300" cy="300" r="145" fill="#060913" fillOpacity="0.55" stroke={rimColor} strokeWidth="3.5" filter="url(#silhouetteGlow)" />
            <circle cx="300" cy="300" r="45" fill="url(#groundGlow)" stroke={rimColor} strokeWidth="2.5" />
          </g>
        );
    }
  };

  // Generate floating spiritual gold dust particles around the architectural motif
  const particles = Array.from({ length: 16 }).map((_, i) => {
    const seed = (i * 73) % 100;
    const px = 200 + (seed * 6.8);
    const speed = 0.8 + (i % 5) * 0.3;
    const py = 1600 - ((frame * speed * 2 + i * 90) % 800);
    const pAlpha = 0.3 + Math.sin(frame * 0.05 + i) * 0.4;
    const pRadius = 1.5 + (i % 3);

    return (
      <circle
        key={i}
        cx={px}
        cy={py}
        r={pRadius}
        fill="#f3d081"
        opacity={clamp(pAlpha, 0, 1)}
        filter="url(#particleBlur)"
      />
    );
  });

  return (
    <div
      style={{
        position: 'absolute',
        top: 0,
        left: 0,
        width: compWidth,
        height: compHeight,
        pointerEvents: 'none',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        transform: `translate(${safeX}px, ${safeY}px) scale(${(safeScale + breath) * enterScale})`,
        transformOrigin: 'bottom center',
        zIndex: 10,
      }}
    >
      <svg
        viewBox="0 0 1080 1920"
        style={{
          width: '100%',
          height: '100%',
        }}
      >
        <defs>
          {/* Intense golden rim glow for geometric borders */}
          <filter id="silhouetteGlow" x="-30%" y="-30%" width="160%" height="160%">
            <feGaussianBlur in="SourceGraphic" stdDeviation="6" result="blur1" />
            <feGaussianBlur in="SourceGraphic" stdDeviation="18" result="blur2" />
            <feMerge>
              <feMergeNode in="blur2" />
              <feMergeNode in="blur1" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>

          <filter id="particleBlur" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur in="SourceGraphic" stdDeviation="2" />
          </filter>

          {/* Gradients */}
          <radialGradient id="groundGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#f3d081" stopOpacity="0.45" />
            <stop offset="60%" stopColor="#d4af37" stopOpacity="0.15" />
            <stop offset="100%" stopColor="#050814" stopOpacity="0" />
          </radialGradient>

          <linearGradient id="heavenlyNur" x1="50%" y1="0%" x2="50%" y2="100%">
            <stop offset="0%" stopColor="#ffffff" stopOpacity="0.6" />
            <stop offset="60%" stopColor="#f3d081" stopOpacity="0.25" />
            <stop offset="100%" stopColor="#f3d081" stopOpacity="0" />
          </linearGradient>
        </defs>

        {/* Aura Particles */}
        {showAuraParticles && <g>{particles}</g>}

        {/* Main Sacred Architecture / Geometric Motif */}
        {getSacredGeometryContent()}
      </svg>
    </div>
  );
};
