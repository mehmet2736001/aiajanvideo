import React from 'react';
import { interpolate, spring, staticFile, useCurrentFrame, useVideoConfig, Video } from 'remotion';
import { QuoteVideoItem } from '../../types';
import { clamp, finiteOr } from '../../templates/animations/mathUtils';

export interface QuoteVideoFrameProps {
  quoteVideos?: QuoteVideoItem[];
}

const resolveSafeQuoteVideoSrc = (rawUrl: unknown): string => {
  if (typeof rawUrl !== 'string') return '';
  const trimmed = rawUrl.trim();
  if (!trimmed || trimmed.includes('\x00') || trimmed.includes('..')) return '';
  if (/^(https?:|blob:|data:)/i.test(trimmed)) return trimmed;
  const cleanPath = trimmed.replace(/^\/?(public\/)?/, '');
  return staticFile(cleanPath);
};

export const QuoteVideoFrame: React.FC<QuoteVideoFrameProps> = ({ quoteVideos = [] }) => {
  const frame = Math.max(0, finiteOr(useCurrentFrame(), 0));
  const rawCfg = useVideoConfig();
  const fps = clamp(rawCfg.fps, 1, 120);
  const width = Math.max(1, finiteOr(rawCfg.width, 1080));
  const height = Math.max(1, finiteOr(rawCfg.height, 1920));
  const currentTimeSec = frame / fps;

  const safeItems = Array.isArray(quoteVideos)
    ? quoteVideos.filter((qv): qv is QuoteVideoItem => Boolean(qv && typeof qv === 'object'))
    : [];
  if (safeItems.length === 0) return null;

  return (
    <div
      style={{
        position: 'absolute',
        top: 0,
        left: 0,
        width: '100%',
        height: '100%',
        pointerEvents: 'none',
        zIndex: 48,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      {safeItems.map((qv) => {
        const startSec = Math.max(0, finiteOr(qv.timelineStart, 0));
        const rawTrimStart = Math.max(0, finiteOr(qv.trimStart, 0));
        const rawTrimEnd = finiteOr(qv.trimEnd, rawTrimStart + 6);
        const dur = Math.max(0.2, finiteOr(qv.duration, Math.max(1, rawTrimEnd - rawTrimStart)));
        const endSec = startSec + dur;

        if (currentTimeSec < startSec || currentTimeSec > endSec) {
          return null;
        }

        const startFrame = Math.round(startSec * fps);
        const endFrame = Math.max(startFrame + 2, Math.round(endSec * fps));
        const localFrame = Math.max(0, frame - startFrame);
        const totalFrames = Math.max(2, endFrame - startFrame);

        // Entrance & Exit Transitions (Smooth Spring scale + fade)
        const enterSpring = clamp(
          spring({
            frame: localFrame,
            fps,
            config: { damping: 14, stiffness: 90 },
          }),
          0,
          1.2
        );

        const fadeStart = Math.min(totalFrames - 1, Math.max(0, totalFrames - 12));
        const exitFade = interpolate(
          localFrame,
          [fadeStart, totalFrames],
          [1, 0],
          { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
        );

        const currentOpacity = clamp(enterSpring, 0, 1) * exitFade;
        const currentScale = interpolate(clamp(enterSpring, 0, 1.2), [0, 1], [0.88, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

        // Video playback trimmed range
        const trimStartSec = rawTrimStart;
        const trimEndSec = Math.max(trimStartSec + 0.1, finiteOr(qv.trimEnd, trimStartSec + dur));
        const trimStartFrame = Math.max(0, Math.round(trimStartSec * fps));
        const trimEndFrame = Math.max(trimStartFrame + 1, Math.round(trimEndSec * fps));

        // Resolve video source URL safely
        const resolvedSrc = resolveSafeQuoteVideoSrc(qv.videoUrl || (qv as any).url || '');
        if (!resolvedSrc) return null;

        // Animated Stamp calculation (appears during last 1.8 seconds)
        const stampStartFrame = Math.min(totalFrames - 1, Math.max(2, totalFrames - Math.round(1.8 * fps)));
        const stampLocalFrame = localFrame - stampStartFrame;
        const showStamp = qv.stamp && qv.stamp !== 'none' && stampLocalFrame >= 0;

        const stampSpring = showStamp
          ? clamp(
              spring({
                frame: Math.max(0, stampLocalFrame),
                fps,
                config: { damping: 10, stiffness: 180 },
              }),
              0,
              1.5
            )
          : 0;

        const stampScale = interpolate(stampSpring, [0, 1], [2.4, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
        const stampOpacity = interpolate(stampSpring, [0, 0.4, 1], [0, 0.8, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

        // Frame dimensions (If 9:16 vertical project, quote video is 9:16)
        const isVerticalAspect = width < height;
        const is916 = isVerticalAspect;
        const isFullScreenMode = qv.displayMode === 'fullscreen';
        const safeQvWidth = typeof qv.width === 'number' ? finiteOr(qv.width, 0) : 0;
        const videoWidth = isFullScreenMode
          ? width
          : (is916 ? Math.min(width * 0.92, 980) : (safeQvWidth > 0 ? Math.min(width, safeQvWidth) : Math.min(width * 0.90, 1200)));
        const videoAspectRatio = isFullScreenMode ? undefined : (is916 ? '9/16' : (qv.theme === 'social_phone' ? '9/16' : '16/9'));

        const themeBadge = (
          qv.theme === 'red_alert'
            ? '🚨 DİKKAT: YANILTICI İÇERİK'
            : qv.theme === 'court_evidence'
            ? '⚖️ DELİL DOSYASI & İNCELEME'
            : qv.theme === 'news_broadcast'
            ? '🔴 SON DAKİKA / İDDİA'
            : qv.theme === 'social_phone'
            ? '📱 SOSYAL MEDYA İDDİASI'
            : '💬 ALINTI KESİT'
        ).toLocaleUpperCase('tr-TR');

        const stampText = (
          qv.stamp === 'yalan'
            ? '❌ YALAN / ÇÜRÜTÜLDÜ'
            : qv.stamp === 'iddia'
            ? '⚠️ KANITSIZ İDDİA'
            : qv.stamp === 'carpitma'
            ? '🔴 ÇARPITILMIŞ İÇERİK'
            : '🚨 YANILTICI BİLGİ'
        ).toLocaleUpperCase('tr-TR');

        return (
          <div
            key={qv.id || `quote_${startSec}`}
            style={{
              position: 'absolute',
              top: 0,
              left: 0,
              width: '100%',
              height: '100%',
              opacity: currentOpacity,
              backgroundColor: '#05070e', // 100% OPAQUE FULL SCREEN STUDIO: Hides notebook paper, theme, texts & subtitles!
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              padding: is916 ? '40px 24px' : '24px 40px',
              zIndex: 48,
            }}
          >
            {/* Center Stage Container */}
            <div
              style={{
                width: is916 ? '100%' : videoWidth,
                maxWidth: '96%',
                transform: `scale(${currentScale})`,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                filter: 'drop-shadow(0 25px 50px rgba(0, 0, 0, 0.95))',
              }}
            >
            {/* 1. TOP CALLOUT BANNER ("Arkadaşlar bu videoyu iyi izleyin...") */}
            <div
              style={{
                width: '100%',
                marginBottom: 14,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                textAlign: 'center',
              }}
            >
              {/* Badge Tag */}
              <div
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 8,
                  padding: '6px 16px',
                  borderRadius: 9999,
                  background:
                    qv.theme === 'red_alert'
                      ? 'linear-gradient(90deg, rgba(239, 68, 68, 0.95), rgba(185, 28, 28, 0.95))'
                      : qv.theme === 'court_evidence'
                      ? 'linear-gradient(90deg, rgba(217, 119, 6, 0.95), rgba(180, 83, 9, 0.95))'
                      : qv.theme === 'news_broadcast'
                      ? 'linear-gradient(90deg, rgba(225, 29, 72, 0.95), rgba(159, 18, 57, 0.95))'
                      : 'linear-gradient(90deg, rgba(99, 102, 241, 0.95), rgba(79, 70, 229, 0.95))',
                  color: '#ffffff',
                  fontSize: 14,
                  fontWeight: 900,
                  letterSpacing: '0.08em',
                  overflowWrap: 'anywhere',
                  boxShadow: '0 4px 15px rgba(0,0,0,0.5)',
                  marginBottom: 8,
                }}
              >
                <span>{themeBadge}</span>
              </div>

              {/* Main Header Text */}
              <div
                style={{
                  fontFamily: 'system-ui, -apple-system, sans-serif',
                  fontSize: isVerticalAspect ? 24 : 28,
                  fontWeight: 900,
                  color: '#ffffff',
                  lineHeight: 1.25,
                  overflowWrap: 'anywhere',
                  textShadow: '0 3px 12px rgba(0, 0, 0, 0.9), 0 0 25px rgba(239, 68, 68, 0.4)',
                  padding: '0 12px',
                }}
              >
                {qv.headerText || 'Arkadaşlar bu videoyu iyi izleyin...'}
              </div>

              {/* Subheader & Author Handle */}
              {(qv.subHeaderText || qv.authorTag) && (
                <div
                  style={{
                    fontSize: 13,
                    fontWeight: 700,
                    color: '#cbd5e1',
                    marginTop: 4,
                    display: 'flex',
                    alignItems: 'center',
                    gap: 8,
                    fontFamily: 'monospace',
                  }}
                >
                  {qv.subHeaderText && <span>{qv.subHeaderText}</span>}
                  {qv.authorTag && (
                    <span style={{ color: '#38bdf8', background: 'rgba(56, 189, 248, 0.15)', padding: '2px 8px', borderRadius: 6 }}>
                      {qv.authorTag}
                    </span>
                  )}
                </div>
              )}
            </div>

            {/* 2. THEMATIC FRAME CONTAINER (9:16 Centered in Vertical Projects) */}
            <div
              style={{
                width: videoWidth,
                aspectRatio: videoAspectRatio,
                maxHeight: is916 ? '70vh' : '65vh',
                position: 'relative',
                borderRadius: qv.theme === 'social_phone' ? 44 : qv.theme === 'minimal_card' ? 24 : 22,
                overflow: 'hidden',
                background: '#000000',
                border:
                  qv.theme === 'red_alert'
                    ? '5px solid #ef4444'
                    : qv.theme === 'court_evidence'
                    ? '5px solid #f59e0b'
                    : qv.theme === 'news_broadcast'
                    ? '5px solid #f43f5e'
                    : qv.theme === 'social_phone'
                    ? '8px solid #1e293b'
                    : '4px solid rgba(255, 255, 255, 0.25)',
                boxShadow:
                  qv.theme === 'red_alert'
                    ? '0 0 50px rgba(239, 68, 68, 0.8), inset 0 0 25px rgba(239, 68, 68, 0.3)'
                    : qv.theme === 'court_evidence'
                    ? '0 0 45px rgba(245, 158, 11, 0.65), inset 0 0 20px rgba(245, 158, 11, 0.25)'
                    : '0 25px 60px rgba(0, 0, 0, 0.85)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              {/* Phone Mockup Top Speaker & Camera Notch */}
              {qv.theme === 'social_phone' && (
                <div
                  style={{
                    position: 'absolute',
                    top: 10,
                    left: '50%',
                    transform: 'translateX(-50%)',
                    width: 100,
                    height: 18,
                    background: '#090d16',
                    borderRadius: 12,
                    zIndex: 20,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: 8,
                  }}
                >
                  <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#1e293b' }} />
                  <div style={{ width: 36, height: 4, borderRadius: 2, background: '#1e293b' }} />
                </div>
              )}

              {/* Video Element (Trimmed from start to end) */}
              <div
                style={{
                  width: '100%',
                  height: '100%',
                  background: '#05070e',
                  position: 'relative',
                  overflow: 'hidden',
                }}
              >
                <Video
                  src={resolvedSrc}
                  startFrom={trimStartFrame}
                  endAt={trimEndFrame}
                  volume={clamp(finiteOr(qv.volume ?? 1.0, 1.0), 0, 1)}
                  muted={qv.muted ?? false}
                  onError={(err) => {
                    console.warn('Quote video playback warning:', err);
                  }}
                  style={{
                    width: '100%',
                    height: '100%',
                    objectFit: 'cover',
                  }}
                />

                {/* News Broadcast Bottom Banner */}
                {qv.theme === 'news_broadcast' && (
                  <div
                    style={{
                      position: 'absolute',
                      bottom: 0,
                      left: 0,
                      right: 0,
                      background: 'linear-gradient(90deg, #991b1b, #ef4444)',
                      padding: '8px 16px',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      color: '#ffffff',
                      fontWeight: 800,
                      fontSize: 13,
                      letterSpacing: '0.05em',
                      borderTop: '2px solid #ffffff',
                    }}
                  >
                    <span>{'🔴 CANLI YAYIN / İDDİA KAYDI'.toLocaleUpperCase('tr-TR')}</span>
                    <span style={{ fontFamily: 'monospace', fontSize: 11 }}>{'ARŞİV BELGESİ'.toLocaleUpperCase('tr-TR')}</span>
                  </div>
                )}

                {/* ANIMATED DEBUNK STAMP (SLAMS DOWN IN LAST SECONDS) */}
                {showStamp && (
                  <div
                    style={{
                      position: 'absolute',
                      top: '50%',
                      left: '50%',
                      transform: `translate(-50%, -50%) scale(${stampScale}) rotate(-12deg)`,
                      opacity: stampOpacity,
                      zIndex: 30,
                      pointerEvents: 'none',
                    }}
                  >
                    <div
                      style={{
                        padding: '12px 24px',
                        border: '6px solid',
                        borderColor:
                          qv.stamp === 'yalan'
                            ? '#ef4444'
                            : qv.stamp === 'iddia'
                            ? '#f59e0b'
                            : qv.stamp === 'carpitma'
                            ? '#a855f7'
                            : '#ef4444',
                        background: 'rgba(0, 0, 0, 0.85)',
                        color:
                          qv.stamp === 'yalan'
                            ? '#ef4444'
                            : qv.stamp === 'iddia'
                            ? '#f59e0b'
                            : qv.stamp === 'carpitma'
                            ? '#a855f7'
                            : '#ef4444',
                        borderRadius: 14,
                        fontSize: isVerticalAspect ? 24 : 32,
                        fontWeight: 900,
                        letterSpacing: '0.12em',
                        boxShadow: '0 0 40px rgba(0,0,0,0.9), inset 0 0 15px rgba(239, 68, 68, 0.4)',
                        textAlign: 'center',
                        whiteSpace: 'nowrap',
                      }}
                    >
                      {stampText}
                    </div>
                  </div>
                )}
              </div>

              {/* Phone Mockup Bottom Home Bar */}
              {qv.theme === 'social_phone' && (
                <div
                  style={{
                    position: 'absolute',
                    bottom: 8,
                    left: '50%',
                    transform: 'translateX(-50%)',
                    width: 110,
                    height: 4,
                    background: '#ffffff',
                    borderRadius: 2,
                    opacity: 0.7,
                    zIndex: 20,
                  }}
                />
              )}
            </div>

            {/* Bottom Trim Time Indicator Pill */}
            <div
              style={{
                marginTop: 10,
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                background: 'rgba(15, 23, 42, 0.85)',
                border: '1px solid rgba(255, 255, 255, 0.15)',
                padding: '4px 14px',
                borderRadius: 9999,
                fontSize: 11,
                fontFamily: 'monospace',
                color: '#94a3b8',
              }}
            >
              <span style={{ color: '#38bdf8', display: 'flex', alignItems: 'center', gap: 4 }}>
                <span style={{ width: 6, height: 6, borderRadius: '50%', background: '#38bdf8' }} />
                Orijinal Kesit: {trimStartSec.toFixed(1)}s - {trimEndSec.toFixed(1)}s
              </span>
              <span>·</span>
              <span>Süre: {dur.toFixed(1)}s</span>
              <span>·</span>
              <span>🔊 {qv.muted ? 'Sessiz' : 'Orijinal Ses'}</span>
            </div>
          </div>
        </div>
      );
      })}
    </div>
  );
};
