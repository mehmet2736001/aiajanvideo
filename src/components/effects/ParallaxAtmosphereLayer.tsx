import React from 'react';
import { useCurrentFrame, interpolate, useVideoConfig } from 'remotion';
import { clamp, finiteOr } from '../../templates/animations/mathUtils';

interface ParallaxAtmosphereLayerProps {
  children?: React.ReactNode;
  backgroundContent?: React.ReactNode;
  midgroundContent?: React.ReactNode;
  zoomSpeed?: number; // Zoom percentage, e.g. 0.08 for 8% zoom over duration
  panDirection?: 'up' | 'down' | 'left' | 'right' | 'none';
  showGoldDust?: boolean;
}

/**
 * ParallaxAtmosphereLayer (2.5D Parallax ve Atmosferik Derinlik Motoru)
 * 
 * İslami Motion Design ekolünde durağan görselleri büyüleyici bir sinemaya
 * dönüştüren; arka plan, orta plan ve ön planı 3 farklı hızda hareket ettirerek
 * derinlik ve 3D kamera hissi veren katman yöneticisi.
 */
export const ParallaxAtmosphereLayer: React.FC<ParallaxAtmosphereLayerProps> = ({
  children,
  backgroundContent,
  midgroundContent,
  zoomSpeed = 0.06,
  panDirection = 'up',
  showGoldDust = true,
}) => {
  const frame = Math.max(0, finiteOr(useCurrentFrame(), 0));
  const rawCfg = useVideoConfig();
  const safeDuration = Math.max(1, finiteOr(rawCfg.durationInFrames, 180));
  const compWidth = Math.max(1, finiteOr(rawCfg.width, 1080));
  const compHeight = Math.max(1, finiteOr(rawCfg.height, 1920));
  const safeZoomSpeed = clamp(finiteOr(zoomSpeed, 0.06), -0.5, 0.8);

  // Slow, smooth cinematic push-in (Zoom-In)
  const currentProgress = clamp(frame / safeDuration, 0, 1);
  const cameraZoom = Math.max(0.2, 1.0 + currentProgress * safeZoomSpeed);

  // Parallax offsets honoring vertical, horizontal, and 'none' modes
  const signY = panDirection === 'up' ? -1 : panDirection === 'down' ? 1 : 0;
  const signX = panDirection === 'left' ? -1 : panDirection === 'right' ? 1 : 0;
  const bgPanY = interpolate(currentProgress, [0, 1], [0, signY * 25], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const midPanY = interpolate(currentProgress, [0, 1], [0, signY * 60], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const fgPanY = interpolate(currentProgress, [0, 1], [0, signY * 120], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const bgPanX = interpolate(currentProgress, [0, 1], [0, signX * 25], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const midPanX = interpolate(currentProgress, [0, 1], [0, signX * 60], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const fgPanX = interpolate(currentProgress, [0, 1], [0, signX * 120], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  // Floating gold dust particles for the foreground layer
  const dustParticles = Array.from({ length: 24 }).map((_, i) => {
    const seedX = (i * 97) % compWidth;
    const speed = 0.5 + (i % 6) * 0.25;
    const posY = compHeight - ((frame * speed * 2 + i * 80) % compHeight);
    const alpha = 0.2 + Math.sin(frame * 0.04 + i) * 0.3;
    const r = 1.5 + (i % 3);

    return (
      <div
        key={i}
        style={{
          position: 'absolute',
          left: seedX,
          top: posY,
          width: r * 2,
          height: r * 2,
          borderRadius: '50%',
          backgroundColor: '#f3d081',
          boxShadow: '0 0 8px #f3d081',
          opacity: clamp(alpha, 0, 1),
          pointerEvents: 'none',
        }}
      />
    );
  });

  return (
    <div
      style={{
        position: 'relative',
        width: compWidth,
        height: compHeight,
        overflow: 'hidden',
        backgroundColor: '#050814',
      }}
    >
      {/* 1. LAYER: Background (Deep Cosmos / Architecture / Landscape) */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          width: '100%',
          height: '100%',
          transform: `scale(${cameraZoom * 1.02}) translate(${bgPanX}px, ${bgPanY}px)`,
          transformOrigin: 'center center',
          zIndex: 1,
        }}
      >
        {backgroundContent}
      </div>

      {/* 2. LAYER: Midground (Sacred Geometry / Quran Calligraphy) */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          width: '100%',
          height: '100%',
          transform: `scale(${cameraZoom * 1.05}) translate(${midPanX}px, ${midPanY}px)`,
          transformOrigin: 'bottom center',
          zIndex: 5,
        }}
      >
        {midgroundContent}
      </div>

      {/* 3. LAYER: Children (Interactive Remotion Elements / Text) */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          width: '100%',
          height: '100%',
          zIndex: 10,
        }}
      >
        {children}
      </div>

      {/* 4. LAYER: Foreground Atmospheric Gold Dust & Light Leaks */}
      {showGoldDust && (
        <div
          style={{
            position: 'absolute',
            top: 0,
            left: 0,
            width: '100%',
            height: '100%',
            transform: `translate(${fgPanX}px, ${fgPanY}px)`,
            pointerEvents: 'none',
            zIndex: 30,
          }}
        >
          {dustParticles}
        </div>
      )}
    </div>
  );
};
