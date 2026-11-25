import { AbsoluteFill, Img, staticFile, useVideoConfig } from "remotion";
import { CameraMove, useShotProgress } from "../motion";
import { boundedCamera } from "../cameraBounds";
import { EvidenceCardSlide } from "./EvidenceCardSlide";

// Native screenshot size (Playwright viewport in pipeline.py: 1080x1920)
const SRC_W = 1080;
const SRC_H = 1920;

type FullBleedSlideProps = {
  captureId: string;
  crop: [number, number, number, number]; // pre-computed exact 9:16 aspect rect, in source px
  zoomEnd?: number; // push-in/pull-out end scale (kept for older briefs)
  move?: CameraMove;
  bbox: [number, number, number, number];
  sourceLabel?: string;
};

// Scale held during pans/drifts: >= 5% margin each side, so a 3% travel never
// exposes an edge.
const PAN_SCALE = 1.04;
const PAN_TRAVEL = 0.015;

// Fills the whole canvas with a pre-cropped (exact 9:16) screenshot and a slow
// camera move. For naturally-vertical content (product screenshots, mobile UI) --
// forcing text-heavy or landscape content into this crop is what EvidenceCardSlide
// exists to avoid.
export const FullBleedSlide: React.FC<FullBleedSlideProps> = ({ captureId, crop, bbox, sourceLabel, zoomEnd = 1.06, move = "push-in" }) => {
  const { width: CANVAS_W, height: CANVAS_H } = useVideoConfig();
  const [crx, cry, crw, crh] = crop;

  const t = useShotProgress();
  const swing = 1 - 2 * t; // +1 at start -> -1 at end (same convention as motion.ts)

  let scale = PAN_SCALE;
  let dx = 0; // crop-center offset in source px
  let dy = 0;
  switch (move) {
    case "static": scale = 1; break;
    case "push-in":
      scale = 1 + (zoomEnd - 1) * t;
      break;
    case "pull-out":
      scale = 1 + (zoomEnd - 1) * (1 - t);
      break;
    case "pan-left":
      dx = -PAN_TRAVEL * crw * swing;
      break;
    case "pan-right":
      dx = PAN_TRAVEL * crw * swing;
      break;
    case "drift-up":
      dy = -PAN_TRAVEL * crh * swing;
      break;
  }

  // The crop rect already matches the canvas aspect ratio exactly (computed upstream
  // by the smart-aspect logic in pipeline.py), so the base scale is a straight
  // canvas-width / crop-width ratio -- no fit-vs-cover ambiguity, no gaps, no
  // content clipped. The camera `scale` above rides on top of this base.
  const baseScale = CANVAS_W / crw;
  const totalScale = baseScale * scale;

  // Crop center in source px
  const ccx = crx + crw / 2 + dx;
  const ccy = cry + crh / 2 + dy;

  // Translate so crop center lands at canvas center (transform-origin: top-left)
  const translateX = CANVAS_W / 2 - ccx * totalScale;
  const translateY = CANVAS_H / 2 - ccy * totalScale;
  const start = boundedCamera(baseScale, 0, 0, bbox);
  const end = boundedCamera(baseScale * Math.max(PAN_SCALE, zoomEnd), 0, 0, bbox);
  const camera = boundedCamera(totalScale, translateX, translateY, bbox);
  // Evaluate both endpoints so the layout never switches halfway through a shot.
  if (!start.feasible || !end.feasible) {
    return <EvidenceCardSlide captureId={captureId} bbox={bbox} sourceLabel={sourceLabel} move={move} />;
  }

  return (
    <AbsoluteFill style={{ backgroundColor: "#111", overflow: "hidden" }}>
      <Img
        src={staticFile(`captures/${captureId}.png`)}
        style={{
          position: "absolute",
          width: SRC_W,
          height: SRC_H,
          transform: `translate(${camera.x}px, ${camera.y}px) scale(${totalScale})`,
          transformOrigin: "top left",
        }}
      />
      <AbsoluteFill
        style={{
          background: `
            linear-gradient(to top, rgba(8, 10, 15, 0.88) 0%, rgba(8, 10, 15, 0.45) 380px, transparent 650px),
            radial-gradient(ellipse at center, rgba(0, 0, 0, 0) 50%, rgba(0, 0, 0, 0.38) 100%)
          `,
        }}
      />
    </AbsoluteFill>
  );
};
