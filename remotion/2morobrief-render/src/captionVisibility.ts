type TimedCue = {startFrame: number; endFrame: number};

// Hold a phrase through a tiny acoustic gap without changing any word times.
// Real pauses and the end of narration still clear the caption.
export const cueForFrame = <T extends TimedCue>(cues: T[], frame: number, fps: number): T | undefined => {
  const active = cues.find((cue) => frame >= cue.startFrame && frame < cue.endFrame);
  if (active) return active;
  const nextIndex = cues.findIndex((cue) => cue.startFrame > frame);
  if (nextIndex <= 0) return undefined;
  const previous = cues[nextIndex - 1];
  const gap = cues[nextIndex].startFrame - previous.endFrame;
  return frame >= previous.endFrame && gap > 0 && gap <= fps * 0.25 ? previous : undefined;
};
