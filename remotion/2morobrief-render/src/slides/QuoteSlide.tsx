import {useContext} from "react";
import {AbsoluteFill, useVideoConfig} from "remotion";
import {CutoutLayoutContext} from "../components/Cutout";
import {Backdrop} from "../components/Backdrop";
import {CameraMove, oppositeMove, useCardTilt, useEnter, useRackFocus, useShotProgress} from "../motion";

type QuoteSlideProps = {
  quote: string;
  attribution?: string;
  backgroundCaptureId?: string;
  backgroundBbox?: [number, number, number, number];
  move?: CameraMove;
};

// Broadsheet Editorial Pull-Quote Clipping with rack-focus reveal, 2.5D tilt, and dual corner tape.
export const QuoteSlide: React.FC<QuoteSlideProps> = ({
  quote, attribution, backgroundCaptureId, move = "drift-up",
}) => {
  const {width, height} = useVideoConfig();
  const landscape = width > height;
  const hasCutout = useContext(CutoutLayoutContext);
  const enter = useEnter(0);
  const rackBlur = useRackFocus(8, 7.0);
  const t = useShotProgress();
  const tilt = useCardTilt(t, move);
  const baseFont = quote.length < 100 ? (hasCutout ? 50 : 60) : quote.length < 180 ? (hasCutout ? 42 : 50) : quote.length < 280 ? 38 : 34;
  const fontSize = landscape ? Math.min(48, baseFont) : baseFont;
  return <AbsoluteFill style={{overflow: "hidden"}}>
    <Backdrop captureId={backgroundCaptureId} move={oppositeMove(move)} />
    <div style={{position: "absolute",
      top: landscape ? 92 : (hasCutout ? 496 : 250),
      bottom: landscape ? 204 : (hasCutout ? 604 : 640),
      left: landscape ? (hasCutout ? 72 : 140) : 52,
      width: landscape ? (hasCutout ? 1300 : width - 280) : (width - 104),
      display: "flex", alignItems: "center", perspective: 1400}}>
      <div style={{
        position: "relative",
        width: "100%",
        padding: "38px 46px 40px",
        background: "#f6f1e5",
        backgroundImage: "repeating-linear-gradient(0deg, rgba(120,105,80,0.04) 0px, rgba(120,105,80,0.04) 1px, transparent 1px, transparent 3px)",
        borderLeft: "8px solid #0f172a",
        borderTop: "1px solid #d6cbb5",
        borderRight: "1px solid #cbbfa8",
        borderBottom: "3px solid #1e293b",
        boxShadow: "0 30px 65px rgba(0,0,0,0.82), 4px 5px 0px #cfc5b0",
        transform: `translateY(${14 * (1-enter)}px) rotateX(${tilt.rotateX.toFixed(2)}deg) rotateY(${tilt.rotateY.toFixed(2)}deg) rotate(0.35deg)`,
        filter: rackBlur > 0.1 ? `blur(${rackBlur.toFixed(2)}px)` : undefined,
      }}>
        <div style={{
          position: "absolute", top: -16, left: 26, width: 102, height: 23,
          background: "linear-gradient(90deg, rgba(238,225,188,0.84), rgba(247,238,208,0.90), rgba(234,220,182,0.82))",
          boxShadow: "0 3px 6px rgba(0,0,0,0.3)", transform: "rotate(-12deg)",
        }} />
        <div style={{
          position: "absolute", top: -16, right: 26, width: 102, height: 23,
          background: "linear-gradient(90deg, rgba(238,225,188,0.84), rgba(247,238,208,0.90), rgba(234,220,182,0.82))",
          boxShadow: "0 3px 6px rgba(0,0,0,0.3)", transform: "rotate(11deg)",
        }} />
        <div style={{
          display: "flex", alignItems: "center", justifyContent: "space-between",
          paddingBottom: 14, marginBottom: 22, borderBottom: "3px double #1e293b",
        }}>
          <span style={{
            padding: "4px 12px", background: "#0f172a", color: "#f6f1e5",
            fontFamily: "'Consolas', 'Courier New', monospace", fontSize: 20, fontWeight: 800, letterSpacing: 2,
          }}>
            ON THE RECORD
          </span>
          <span style={{fontFamily: "Georgia, serif", fontSize: 88, lineHeight: .65, color: "#b91c1c"}}>“</span>
        </div>
        <div style={{
          fontSize, lineHeight: 1.24, fontFamily: "Georgia, 'Times New Roman', serif",
          fontWeight: 700, fontStyle: "italic", color: "#0f172a", overflowWrap: "anywhere",
        }}>
          “{quote}”
        </div>
        {attribution && <div style={{
          marginTop: 28, borderTop: "1.5px solid #cbbfa8", paddingTop: 18,
          fontFamily: "'Consolas', 'Courier New', monospace", fontSize: 22, fontWeight: 800,
          letterSpacing: 0.8, color: "#1e293b", textTransform: "uppercase",
        }}>
          — {attribution}
        </div>}
      </div>
    </div>
  </AbsoluteFill>;
};
