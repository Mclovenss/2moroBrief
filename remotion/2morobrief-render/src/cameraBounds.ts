// Intersect screenshot coverage with protected evidence bounds.
export function boundedCamera(scale: number, x: number, y: number, bbox: number[]) {
  const [bx, by, bw, bh] = bbox;
  const minX = Math.max(1080 - 1080 * scale, 64 - bx * scale);
  const maxX = Math.min(0, 916 - (bx + bw) * scale);
  const minY = Math.max(1920 - 1920 * scale, 180 - by * scale);
  const maxY = Math.min(0, 1250 - (by + bh) * scale);
  return { feasible: minX <= maxX && minY <= maxY,
    x: Math.max(minX, Math.min(maxX, x)), y: Math.max(minY, Math.min(maxY, y)) };
}
