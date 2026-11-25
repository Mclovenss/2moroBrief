import React, { useMemo } from "react";
import { Audio, staticFile, useVideoConfig } from "remotion";
import { CaptionCue, validWords } from "./Captions";

export const musicGain = (frame: number, duration: number, fps: number, intervals: {startFrame: number; endFrame: number}[], maxVolume = 0.06) => {
  const cap = Number.isFinite(maxVolume) ? Math.max(0, Math.min(0.12, maxVolume)) : 0.06;
  const fade = Math.max(1, Math.min(fps, duration / 2));
  const envelope = Math.max(0, Math.min(1, frame / fade, (duration - frame) / fade));
  // Anticipatory attack and 350ms release avoid abrupt gain jumps between words.
  const activity = intervals.length ? intervals.reduce((peak, cue) => {
    const attack = (frame - (cue.startFrame - fps * 0.1)) / Math.max(1, fps * 0.1);
    const release = (cue.endFrame + fps * 0.35 - frame) / Math.max(1, fps * 0.35);
    return Math.max(peak, Math.max(0, Math.min(1, attack, release)));
  }, 0) : 1; // Unknown timing: keep music ducked beneath the voice throughout.
  return cap * envelope * (1 - activity * 0.5);
};

export const MusicBed: React.FC<{src: string; captions?: CaptionCue[]; maxVolume?: number}> = ({src, captions, maxVolume}) => {
  const {durationInFrames, fps} = useVideoConfig();
  const intervals = useMemo(() => (captions ?? []).flatMap((cue) => {
    const words = validWords(cue);
    return words.length ? words : [cue];
  }), [captions]);
  return <Audio src={staticFile(`music/${src}`)} loop loopVolumeCurveBehavior="extend" volume={(f) => musicGain(f, durationInFrames, fps, intervals, maxVolume)} />;
};
