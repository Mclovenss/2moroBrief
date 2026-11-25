const clamp = (n: number) => Math.max(0, Math.min(1, n));
const easeOut = (n: number) => 1 - (1 - clamp(n)) ** 3;

// Stop-motion editorial collage slap-down: stepped on crisp twos during the 0.4s
// entrance, tightening the cast shadow as the paper presses flat, then holding
// rock-steady for reading. Preserves all bounded geometry invariants.
export function cutoutMotion(local: number, duration: number, fps: number, direction: number) {
  const entranceFrames = fps * .4;
  const steppedLocal = local < entranceFrames && local >= 0 ? Math.min(entranceFrames, Math.floor(local / 2) * 2) : local;
  const enter = local >= entranceFrames ? 1 : easeOut(steppedLocal / entranceFrames);
  const exit = clamp((local - (duration - 8)) / 8);
  const departing = exit * exit;
  const lift = 1 - enter;
  return {
    visible: local >= 0 && local < duration,
    opacity: clamp(local / 3) * (1 - exit),
    x: direction * 6 * lift,
    y: 9 * lift + 4 * departing,
    rotate: direction * 2 * lift,
    scale: .93 + .07 * enter - .018 * departing,
    shadowY: Math.round(5 + 11 * lift),
    shadowBlur: Math.round(5 + 12 * lift),
  };
}
