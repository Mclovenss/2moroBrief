// Screenshot pixels and measured targets stay intact. Only the viewing window moves.
export type Rect = [number, number, number, number];
type Move = "push-in" | "pull-out" | "pan-left" | "pan-right" | "drift-up" | "static";

const clamp = (n: number, low: number, high: number) => Math.max(low, Math.min(high, n));

export function evidenceGeometry(bbox: Rect, highlights: Rect[] | undefined,
  hasCutout: boolean, headline: boolean, tightCrop = false, padding = 32, canvasWidth = 1080, canvasHeight = 1920) {
  const marks = highlights?.length ? highlights : [bbox];
  const by = Math.min(...marks.map(m => m[1]));
  const bh = Math.max(...marks.map(m => m[1] + m[3])) - by;
  const markMinX = Math.min(...marks.map(m => m[0]));
  const markMaxX = Math.max(...marks.map(m => m[0] + m[2]));
  // Keep paragraph width normally; on tightCrop trim excess horizontal wrapper padding around highlighted lines.
  const bx = tightCrop && highlights?.length ? Math.max(bbox[0], markMinX) : bbox[0];
  const bw = tightCrop && highlights?.length
    ? Math.max(40, Math.min(bbox[0] + bbox[2], markMaxX) - bx)
    : bbox[2];
  const landscape = canvasWidth > canvasHeight;
  const safeTop = landscape
    ? (headline ? 212 : 84)
    : (headline ? (hasCutout ? 752 : 472) : (hasCutout ? 480 : 180));
  const safeBottom = landscape ? 876 : 1330;
  const safeHeight = safeBottom - safeTop;
  const stageLeft = landscape ? (hasCutout ? 72 : 96) : 24;
  const stageWidth = landscape ? (hasCutout ? 1300 : canvasWidth - 192) : (canvasWidth - 48);
  const headerHeight = landscape ? 72 : 80;
  const heights = marks.map(m => m[3]).sort((a, b) => a - b);
  const lineHeight = heights[Math.floor(heights.length / 2)];
  // Short passages get a little surrounding context instead of a 400px page chunk.
  // Charts retain their complete measured bounds. Explicit tightCrop is unchanged.
  const contextHeight = highlights?.length ? clamp(lineHeight * 5, 120, 240) : 400;
  const targetHeight = Math.max(bh, tightCrop ? bh : contextHeight);
  const cropPadding = tightCrop ? 16 : padding;
  const fh = Math.min(1920, targetHeight + cropPadding * 2);
  const fy = clamp(by + bh / 2 - fh / 2, 0, 1920 - fh);
  const fx = Math.max(0, bx - cropPadding);
  const fw = Math.min(1080, bx + bw + cropPadding) - fx;
  const fitScale = Math.min(stageWidth / fw, (safeHeight - headerHeight - 24) / fh);
  // Fade only context, never the first or last proving line near a page edge.
  const fade = Math.max(0, Math.min(22, (by - fy) * fitScale - 6,
    (fy + fh - by - bh) * fitScale - 6));
  return {marks, bx, by, bw, bh, fx, fy, fw, fh, fitScale, fade, safeTop, safeHeight, headerHeight,
    stageLeft, stageWidth,
    cardWidth: Math.round(fw * fitScale), contentHeight: Math.round(fh * fitScale)};
}

export function evidenceCamera(g: ReturnType<typeof evidenceGeometry>, move: Move, progress: number, amount = .045) {
  const {bx, by, bw, bh, fx, fy, fw, fh, fitScale} = g;
  const cx = bx + bw / 2, cy = by + bh / 2;
  const inset = g.fade / fitScale;
  const safeZoom = Math.max(1, Math.min(1 + clamp(amount, 0, .08),
    2 * Math.min(cx - fx, fx + fw - cx) / bw,
    2 * Math.min(cy - fy - inset, fy + fh - cy - inset) / bh));
  const t = clamp(progress, 0, 1);
  const zoom = move === "static" ? 1 : move === "push-in" ? 1 + (safeZoom - 1) * t
    : move === "pull-out" ? 1 + (safeZoom - 1) * (1 - t) : safeZoom;
  // Intersect full screenshot coverage with complete evidence visibility.
  const lowX = Math.max(fx + fw - cx - (1080 - cx) * zoom, fx - cx - (bx - cx) * zoom);
  const highX = Math.min(fx - cx * (1 - zoom), fx + fw - cx - (bx + bw - cx) * zoom);
  const lowY = Math.max(fy + fh - cy - (1920 - cy) * zoom, fy + inset - cy - (by - cy) * zoom);
  const highY = Math.min(fy - cy * (1 - zoom), fy + fh - inset - cy - (by + bh - cy) * zoom);
  const swing = 1 - 2 * t;
  const dx = move === "pan-left" ? swing * fw * (zoom - 1) / 3
    : move === "pan-right" ? -swing * fw * (zoom - 1) / 3 : 0;
  const dy = move === "drift-up" ? swing * fh * (zoom - 1) / 3 : 0;
  return {zoom, x: clamp(dx, lowX, highX) * fitScale, y: clamp(dy, lowY, highY) * fitScale};
}

export function markerProgress(frame: number, line: number, count: number, duration: number, fps: number) {
  // Finish the full marker within the first third (at most 1.2s), then hold it.
  const end = Math.min(fps * 1.2, Math.max(1, (duration - 1) * .32));
  const start = Math.min(fps * .18, end * .2);
  const stroke = (end - start) / Math.max(1, count);
  return clamp((frame - start - line * stroke) / stroke, 0, 1);
}
