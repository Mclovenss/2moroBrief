import { AbsoluteFill, Img, staticFile, useVideoConfig } from "remotion";
import { Backdrop } from "../components/Backdrop";
import { SourcePill } from "../components/SourcePill";
import { CameraMove, STAGGER, oppositeMove, useCameraMove, useEnter } from "../motion";

// Native screenshot size (Playwright viewport in pipeline.py: 1080x1920)
const SRC_W = 1080;
const SRC_H = 1920;

type SplitSlideProps = {
  topCaptureId: string;
  topBbox: [number, number, number, number];
  topLabel?: string;
  bottomCaptureId: string;
  bottomBbox: [number, number, number, number];
  bottomLabel?: string;
  padding?: number;
  move?: CameraMove;
};

type BandProps = {
  captureId: string;
  bbox: [number, number, number, number];
  label?: string;
  labelDelay: number;
  labelPos: React.CSSProperties;
  padding: number;
  bandH: number;
  bandMaxW: number;
  move: CameraMove;
};

const Band: React.FC<BandProps> = ({ captureId, bbox, label, labelDelay, labelPos, padding, bandH, bandMaxW, move }) => {
  let [bx, by, bw, bh] = bbox;
  if (!bw || !bh || bw < 40 || bh < 40 || bx < 0 || by < 0) {
    bx = 0;
    by = 0;
    bw = SRC_W;
    bh = Math.round(SRC_W * (bandH / bandMaxW));
  }
  const minTargetH = 260;
  const targetH = Math.max(bh, minTargetH);
  const targetY = bh < minTargetH ? Math.max(0, by - (minTargetH - bh) / 2) : by;

  const fx = Math.max(0, bx - padding);
  const fy = Math.max(0, targetY - padding);
  const fw = Math.min(SRC_W, bx + bw + padding) - fx;
  const fh = Math.min(SRC_H, targetY + targetH + padding) - fy;

  const fitScale = Math.min((bandMaxW * 0.92) / fw, (bandH * 0.80) / fh);
  const boxW = fw * fitScale;
  const boxH = fh * fitScale;

  const cardTransform = useCameraMove(move, boxW, boxH, 0.06);

  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", overflow: "hidden" }}>
      <Backdrop captureId={captureId} move={oppositeMove(move)} dim={0.45} />
      <div
        style={{
          width: boxW,
          height: boxH,
          overflow: "hidden",
          position: "relative",
          borderRadius: 22,
          boxShadow: "0 20px 60px rgba(0,0,0,0.65), 0 0 1px 1px rgba(255,255,255,0.14)",
          border: "2px solid rgba(255,255,255,0.16)",
          backgroundColor: "rgba(20, 24, 32, 0.9)",
          zIndex: 2,
        }}
      >
        <Img
          src={staticFile(`captures/${captureId}.png`)}
          style={{
            position: "absolute",
            left: -fx * fitScale,
            top: -fy * fitScale,
            width: SRC_W * fitScale,
            height: SRC_H * fitScale,
            transformOrigin: `${fx * fitScale + boxW / 2}px ${fy * fitScale + boxH / 2}px`,
            transform: cardTransform,
          }}
        />
      </div>
      {label && <SourcePill label={label} delay={labelDelay} style={{ position: "absolute", zIndex: 3, ...labelPos }} />}
    </AbsoluteFill>
  );
};

export const SplitSlide: React.FC<SplitSlideProps> = ({
  topCaptureId,
  topBbox,
  topLabel,
  bottomCaptureId,
  bottomBbox,
  bottomLabel,
  padding = 60,
  move = "pan-left",
}) => {
  const { width: CANVAS_W, height: CANVAS_H } = useVideoConfig();
  const landscape = CANVAS_W > CANVAS_H;

  const topEnter = useEnter(0);
  const bottomEnter = useEnter(STAGGER);

  if (landscape) {
    const SAFE_TOP = 92;
    const SAFE_HEIGHT = 780;
    const panelW = 876;
    return (
      <AbsoluteFill style={{ backgroundColor: "transparent", overflow: "hidden" }}>
        <Backdrop captureId={bottomCaptureId || topCaptureId} move={oppositeMove(move)} dim={0.4} />
        <div style={{ position: "absolute", top: SAFE_TOP, left: 60, width: CANVAS_W - 120, height: SAFE_HEIGHT }}>
          <div style={{
            opacity: topEnter, transform: `translateY(${24 * (1 - topEnter)}px)`,
            position: "absolute", top: 0, left: 0, width: panelW, height: SAFE_HEIGHT,
            overflow: "hidden", borderRadius: 24,
          }}>
            <Band captureId={topCaptureId} bbox={topBbox} label={topLabel} labelDelay={STAGGER * 2}
              labelPos={{ top: 18, right: 24 }} padding={padding} bandH={SAFE_HEIGHT} bandMaxW={panelW} move={move} />
          </div>
          <div style={{
            opacity: bottomEnter, transform: `translateY(${24 * (1 - bottomEnter)}px)`,
            position: "absolute", top: 0, right: 0, width: panelW, height: SAFE_HEIGHT,
            overflow: "hidden", borderRadius: 24,
          }}>
            <Band captureId={bottomCaptureId} bbox={bottomBbox} label={bottomLabel} labelDelay={STAGGER * 3}
              labelPos={{ top: 18, right: 24 }} padding={padding} bandH={SAFE_HEIGHT} bandMaxW={panelW} move={oppositeMove(move)} />
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  const SAFE_TOP = 170;
  const SAFE_HEIGHT = 1140;
  const dividerH = 28;
  const bandH = Math.floor((SAFE_HEIGHT - dividerH) / 2);
  const bandMaxW = CANVAS_W;

  return (
    <AbsoluteFill style={{ backgroundColor: "transparent", overflow: "hidden" }}>
      <Backdrop captureId={bottomCaptureId || topCaptureId} move={oppositeMove(move)} dim={0.4} />
      <div
        style={{
          position: "absolute",
          top: SAFE_TOP,
          left: 0,
          width: bandMaxW,
          height: SAFE_HEIGHT,
        }}
      >
        <div
          style={{
            opacity: topEnter,
            transform: `translateX(${-50 * (1 - topEnter)}px)`,
            position: "absolute",
            top: 0,
            left: 0,
            width: bandMaxW,
            height: bandH,
            overflow: "hidden",
            borderRadius: "20px 20px 0 0",
          }}
        >
          <Band
            captureId={topCaptureId}
            bbox={topBbox}
            label={topLabel}
            labelDelay={STAGGER * 2}
            labelPos={{ top: 18, right: 24 }}
            padding={padding}
            bandH={bandH}
            bandMaxW={bandMaxW}
            move={move}
          />
        </div>

        <div
          style={{
            transform: `scaleX(${bottomEnter})`,
            transformOrigin: "center",
            position: "absolute",
            top: bandH,
            left: 0,
            width: bandMaxW,
            height: dividerH,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 10,
          }}
        >
          <div
            style={{
              position: "absolute",
              left: 30,
              right: 30,
              height: 1,
              backgroundColor: "rgba(255, 255, 255, 0.16)",
              boxShadow: "0 0 10px rgba(94, 234, 212, 0.3)",
            }}
          />
          <div
            style={{
              zIndex: 11,
              padding: "2px 16px",
              borderRadius: 999,
              backgroundColor: "rgba(16, 22, 34, 0.95)",
              border: "1px solid rgba(94, 234, 212, 0.3)",
              color: "rgba(255, 255, 255, 0.75)",
              fontSize: 14,
              fontWeight: 700,
              letterSpacing: 2,
              fontFamily: "monospace",
            }}
          >
            DUAL SOURCE COMPARISON
          </div>
        </div>

        <div
          style={{
            opacity: bottomEnter,
            transform: `translateX(${50 * (1 - bottomEnter)}px)`,
            position: "absolute",
            top: bandH + dividerH,
            left: 0,
            width: bandMaxW,
            height: bandH,
            overflow: "hidden",
            borderRadius: "0 0 20px 20px",
          }}
        >
          <Band
            captureId={bottomCaptureId}
            bbox={bottomBbox}
            label={bottomLabel}
            labelDelay={STAGGER * 3}
            labelPos={{ top: 18, right: 24 }}
            padding={padding}
            bandH={bandH}
            bandMaxW={bandMaxW}
            move={oppositeMove(move)}
          />
        </div>
      </div>
    </AbsoluteFill>
  );
};
