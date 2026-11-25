import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { createContext, useContext } from "react";

export type CameraPlan = { move?: CameraMove; start?: number; end?: number; amount?: number };
export const CameraContext = createContext<CameraPlan>({});

// One motion language for every slide: same curves, same entrance feel, same
// slow "camera" drift. Slides compose these instead of inventing their own so
// the whole video reads as one continuous piece, not five unrelated animations.

export const EASE_OUT = Easing.out(Easing.cubic);
export const EASE_IN_OUT = Easing.inOut(Easing.cubic);

export const ACCENT = "#5eead4";

// Stagger step between elements entering on the same slide (card -> highlight
// -> label). Small enough to read as one gesture, large enough to feel alive.
export const STAGGER = 7;

/** 0..1 across the current shot (Sequence-local), eased. */
export function useShotProgress(easing: (t: number) => number = EASE_IN_OUT): number {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const { fps } = useVideoConfig();
  const plan = useContext(CameraContext);
  // Establish, move once, hold. Explicit times are local seconds for narration cues.
  const start = (plan.start ?? Math.min(0.6, (durationInFrames - 1) / fps * 0.4)) * fps;
  const end = Math.max(start + 1, Math.min((plan.end ?? (durationInFrames / fps - 0.8)) * fps, durationInFrames - 1));
  return plan.move === "static" ? 0 : interpolate(frame, [start, end], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing,
  });
}

/** Smooth spring entrance 0..1 after `delay` frames (no overshoot). */
export function useEnter(delay = 0, durationInFrames = 18): number {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: Math.max(0, frame - delay), fps, durationInFrames, config: { damping: 200 } });
}

/** Springy "pop" entrance 0..1 with a little overshoot, after `delay` frames. */
export function usePop(delay = 0, durationInFrames = 24): number {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: Math.max(0, frame - delay), fps, durationInFrames, config: { damping: 12, stiffness: 120 } });
}

export type CameraMove = "push-in" | "pull-out" | "pan-left" | "pan-right" | "drift-up" | "static";

export const MOVE_CYCLE: CameraMove[] = ["push-in", "pan-left", "pull-out", "pan-right", "drift-up"];

/** Deterministic variety: consecutive shots cycle through different moves. */
export const moveForIndex = (i: number): CameraMove =>
  MOVE_CYCLE[((i % MOVE_CYCLE.length) + MOVE_CYCLE.length) % MOVE_CYCLE.length];

/** The background counters the foreground for a parallax feel. */
export const oppositeMove = (m: CameraMove): CameraMove =>
  ({ "push-in": "pull-out", "pull-out": "push-in", "pan-left": "pan-right", "pan-right": "pan-left", "drift-up": "push-in", static: "static" } as const)[m];

/**
 * Slow continuous Ken-Burns transform for an element `width` x `height` px.
 * The element is always scaled by at least (1 + amount) so pans never expose an
 * edge: a pan travels at most 85% of the margin that scale creates.
 */
export function cameraTransform(move: CameraMove, t: number, width: number, height: number, amount = 0.06): string {
  const s = 1 + amount;
  const marginX = (amount / 2) * width;
  const marginY = (amount / 2) * height;
  const swing = 0.85 * (1 - 2 * t); // +1 at start -> -1 at end
  switch (move) {
    case "static": return "none";
    case "push-in":
      return `scale(${1 + amount * t})`;
    case "pull-out":
      return `scale(${1 + amount * (1 - t)})`;
    case "pan-left":
      return `translateX(${marginX * swing}px) scale(${s})`;
    case "pan-right":
      return `translateX(${-marginX * swing}px) scale(${s})`;
    case "drift-up":
      return `translateY(${marginY * swing}px) scale(${s})`;
  }
}

export function useCameraMove(move: CameraMove, width: number, height: number, amount = 0.06): string {
  const t = useShotProgress();
  return cameraTransform(move, t, width, height, amount);
}

/** Crisp Edison-style rack-focus blur (px) snapping from soft to razor sharp over the first frames. */
export function useRackFocus(durationFrames = 8, maxBlur = 7.5): number {
  const frame = useCurrentFrame();
  if (frame >= durationFrames) return 0;
  return interpolate(frame, [0, durationFrames], [maxBlur, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
}

/** Restrained 2.5D documentary perspective tilt (degrees) synced to shot progress. */
export function useCardTilt(t: number, move: CameraMove): { rotateX: number; rotateY: number } {
  if (move === "static") return { rotateX: 0, rotateY: 0 };
  const s = 1 - 2 * t; // +1 at start -> -1 at end
  switch (move) {
    case "pan-left":
      return { rotateX: 0.7 * s, rotateY: 2.1 * s };
    case "pan-right":
      return { rotateX: 0.7 * s, rotateY: -2.1 * s };
    case "drift-up":
      return { rotateX: 1.8 * s, rotateY: -0.6 * s };
    case "pull-out":
      return { rotateX: -1.1 * s, rotateY: 1.1 * s };
    case "push-in":
    default:
      return { rotateX: 1.3 * s, rotateY: -1.0 * s };
  }
}
