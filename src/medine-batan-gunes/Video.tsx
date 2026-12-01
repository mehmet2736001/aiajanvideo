import React from 'react';
import { Composition } from 'remotion';
import { MedineBatanGunesCanvas, TOTAL_FRAMES, FPS } from '../canvas-story-demo/MedineBatanGunesCanvas';

export const MedineBatanGunesVideo: React.FC = () => {
  return (
    <Composition
      id="MedineBatanGunesCanvas"
      component={MedineBatanGunesCanvas}
      durationInFrames={TOTAL_FRAMES}
      fps={FPS}
      width={1080}
      height={1920}
    />
  );
};
