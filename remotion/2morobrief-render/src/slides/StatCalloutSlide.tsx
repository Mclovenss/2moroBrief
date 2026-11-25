import {useContext} from "react";
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from "remotion";
import {CutoutLayoutContext} from "../components/Cutout";
import {Backdrop} from "../components/Backdrop";
import {CameraMove, oppositeMove, useCardTilt, useEnter, useRackFocus, useShotProgress} from "../motion";
import {formatSourceNumber} from "../graphicText";

const TORN_TOP = "polygon(0% 100%, 0% 42%, 4% 10%, 9% 58%, 15% 12%, 21% 60%, 28% 10%, 35% 56%, 42% 12%, 49% 62%, 56% 10%, 63% 58%, 70% 14%, 77% 60%, 84% 10%, 91% 56%, 96% 14%, 100% 48%, 100% 100%)";
const TORN_BOT = "polygon(0% 0%, 100% 0%, 100% 56%, 95% 92%, 89% 42%, 83% 88%, 76% 40%, 69% 92%, 62% 44%, 55% 90%, 48% 38%, 41% 92%, 34% 44%, 27% 88%, 20% 40%, 13% 92%, 6% 42%, 0% 84%)";

type StatCalloutSlideProps = {
  value: number;
  suffix?: string;
  label: string;
  sourceLabel?: string;
  backgroundCaptureId?: string;
  backgroundBbox?: [number, number, number, number];
  move?: CameraMove;
};

// Broadsheet Front-Page "By The Numbers" Clipping with rack-focus reveal,
// 2.5D tilt, dual corner tape, and an animated hand-drawn crimson ink oval around the hero figure.
export const StatCalloutSlide: React.FC<StatCalloutSlideProps> = ({
  value, suffix, label, sourceLabel, backgroundCaptureId, move = "push-in",
}) => {
  const frame = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const landscape = width > height;
  const hasCutout = useContext(CutoutLayoutContext);
  const enter = useEnter(0);
  const rackBlur = useRackFocus(8, 7.0);
  const t = useShotProgress();
  const tilt = useCardTilt(t, move);
  const ovalDraw = interpolate(frame, [6, 22], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const number = formatSourceNumber(value);
  const symbol = suffix && /^[%°]/.test(suffix) ? suffix : "";
  const display = number + symbol;
  const fontSize = Math.min(landscape ? 140 : 182, Math.max(64, 1100 / Math.max(1, display.length)));

  return <AbsoluteFill style={{overflow: "hidden"}}>
    <Backdrop captureId={backgroundCaptureId} move={oppositeMove(move)} />
    <div style={{position: "absolute",
      top: landscape ? 92 : (hasCutout ? 496 : 280),
      bottom: landscape ? 204 : 604,
      left: landscape ? (hasCutout ? 72 : 140) : 52,
      width: landscape ? (hasCutout ? 1300 : width - 280) : (width - 104),
      display: "flex", alignItems: "center", perspective: 1400}}>
      <div style={{
        position: "relative",
        width: "100%",
        padding: landscape ? "30px 46px 34px" : "40px 48px 44px",
        background: "#f6f1e5",
        backgroundImage: "repeating-linear-gradient(0deg, rgba(120,105,80,0.04) 0px, rgba(120,105,80,0.04) 1px, transparent 1px, transparent 3px)",
        borderLeft: "6px solid #0f172a",
        borderRight: "1px solid #cbbfa8",
        boxShadow: "0 30px 65px rgba(0,0,0,0.82), 4px 5px 0px #cfc5b0",
        transform: `translateY(${14 * (1-enter)}px) rotateX(${tilt.rotateX.toFixed(2)}deg) rotateY(${tilt.rotateY.toFixed(2)}deg) rotate(-0.45deg)`,
        filter: rackBlur > 0.1 ? `blur(${rackBlur.toFixed(2)}px)` : undefined,
        color: "#0f172a",
      }}>
        {/* Torn top & bottom broadsheet edges + dual diagonal corner tape */}
        <div style={{position: "absolute", top: -9, left: -6, right: 0, height: 10, background: "#f6f1e5", clipPath: TORN_TOP}} />
        <div style={{position: "absolute", bottom: -9, left: -6, right: 0, height: 10, background: "#e5dcc6", clipPath: TORN_BOT}} />
        <div style={{
          position: "absolute", top: -17, left: 26, width: 102, height: 23,
          background: "linear-gradient(90deg, rgba(238,225,188,0.84), rgba(247,238,208,0.90), rgba(234,220,182,0.82))",
          boxShadow: "0 3px 6px rgba(0,0,0,0.32)", transform: "rotate(-12deg)",
        }} />
        <div style={{
          position: "absolute", top: -17, right: 26, width: 102, height: 23,
          background: "linear-gradient(90deg, rgba(238,225,188,0.84), rgba(247,238,208,0.90), rgba(234,220,182,0.82))",
          boxShadow: "0 3px 6px rgba(0,0,0,0.32)", transform: "rotate(11deg)",
        }} />

        <div style={{
          display: "flex", alignItems: "center", justifyContent: "space-between",
          paddingBottom: 14, marginBottom: landscape ? 18 : 26,
          borderBottom: "3px double #1e293b",
        }}>
          <span style={{
            padding: "4px 12px", background: "#0f172a", color: "#f6f1e5",
            fontFamily: "'Consolas', 'Courier New', monospace", fontSize: 20, fontWeight: 800, letterSpacing: 2,
          }}>
            BY THE NUMBERS
          </span>
          <span style={{
            padding: "3px 11px", border: "2px solid #991b1b", color: "#991b1b",
            fontFamily: "'Consolas', 'Courier New', monospace", fontSize: 18, fontWeight: 800, letterSpacing: 1.4,
            transform: "rotate(-1.5deg)",
          }}>
            VERIFIED STAT
          </span>
        </div>

        <div style={{position: "relative", display: "inline-block", padding: "4px 18px 6px 6px"}}>
          <div style={{
            fontSize, fontWeight: 900, lineHeight: 1.02, letterSpacing: -3,
            fontFamily: "Georgia, 'Times New Roman', serif",
            fontVariantNumeric: "tabular-nums", color: "#0f172a", overflowWrap: "anywhere",
          }}>
            {display}
          </div>
          {/* Hand-drawn crimson ink oval sketching around the hero stat (Edison 0:10 cue) */}
          <svg
            viewBox="0 0 320 140"
            preserveAspectRatio="none"
            style={{position: "absolute", inset: "-10px -16px -8px -14px", width: "calc(100% + 30px)", height: "calc(100% + 18px)", pointerEvents: "none"}}
          >
            <path
              d="M 28 32 C 95 4, 245 4, 298 34 C 322 52, 316 104, 268 122 C 202 142, 74 138, 24 108 C -4 88, 4 46, 46 26"
              fill="none"
              stroke="#b91c1c"
              strokeWidth="4.5"
              strokeLinecap="round"
              strokeDasharray="780"
              strokeDashoffset={780 * (1 - ovalDraw)}
              opacity="0.88"
            />
          </svg>
        </div>
        {suffix && !symbol && <div style={{
          display: "inline-block", marginTop: 10, padding: "2px 12px",
          background: "rgba(250, 204, 21, 0.65)", borderLeft: "4px solid #b45309",
          fontFamily: "Georgia, 'Times New Roman', serif",
          fontSize: suffix.length > 22 ? 32 : 42, fontWeight: 800, lineHeight: 1.15, color: "#0f172a",
        }}>{suffix}</div>}
        <div style={{height: 3.5, width: 96 + enter * 84, background: "#b91c1c", margin: landscape ? "18px 0" : "26px 0"}} />
        <div style={{
          fontFamily: "Georgia, 'Times New Roman', serif",
          fontSize: label.length > 110 ? 31 : 38, lineHeight: 1.28, fontWeight: 700,
          color: "#1e293b", maxWidth: landscape ? 1120 : 820, overflowWrap: "anywhere",
        }}>{label}</div>
        {sourceLabel && <div style={{
          borderTop: "1.5px solid #cbbfa8", paddingTop: landscape ? 14 : 20, marginTop: landscape ? 18 : 26,
          fontFamily: "'Consolas', 'Courier New', monospace", fontSize: 20, fontWeight: 800,
          letterSpacing: 1, color: "#334155", textTransform: "uppercase",
        }}>
          SOURCE RECORD: {sourceLabel}
        </div>}
      </div>
    </div>
  </AbsoluteFill>;
};
