import {useContext} from "react";
import {CutoutAnchorContext, CutoutLayoutContext} from "../components/Cutout";
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Backdrop } from "../components/Backdrop";
import { CameraContext, CameraMove, oppositeMove, useCardTilt, usePop, useRackFocus, useShotProgress } from "../motion";
import {evidenceGeometry, evidenceCamera, markerProgress} from "../evidenceGeometry";
import {headlineFontSize} from "../graphicText";

// Native screenshot size (Playwright viewport in pipeline.py: 1080x1920)
const SRC_W = 1080;
const SRC_H = 1920;

const TORN_TOP_POLY = "polygon(0% 100%, 0% 42%, 3% 8%, 7% 58%, 12% 14%, 17% 62%, 23% 10%, 29% 54%, 35% 12%, 41% 64%, 47% 8%, 53% 56%, 59% 16%, 65% 60%, 71% 10%, 77% 55%, 83% 14%, 89% 62%, 94% 12%, 98% 52%, 100% 18%, 100% 100%)";
const TORN_BOT_POLY = "polygon(0% 0%, 100% 0%, 100% 58%, 96% 92%, 91% 44%, 86% 88%, 80% 38%, 74% 94%, 68% 46%, 62% 90%, 56% 36%, 50% 92%, 44% 42%, 38% 88%, 32% 40%, 26% 94%, 20% 44%, 14% 86%, 8% 38%, 3% 90%, 0% 52%)";

type EvidenceCardSlideProps = {
  captureId: string;
  bbox: [number, number, number, number];
  highlights?: [number, number, number, number][];
  highlightTheme?: "light" | "dark";
  sourceLabel?: string;
  headline?: string;
  tightCrop?: boolean;
  padding?: number;
  move?: CameraMove;
};

// Documentary Newspaper Broadsheet Clipping framing authentic, unaltered primary-source pixels
// with rack-focus reveal, 2.5D perspective camera tilt, dual corner tape, selection brackets,
// and an animated hand-drawn curved ink arrow connecting active cutouts to the evidence card.
export const EvidenceCardSlide: React.FC<EvidenceCardSlideProps> = ({
  captureId,
  bbox,
  highlights,
  highlightTheme = "light",
  sourceLabel,
  headline,
  tightCrop = false,
  padding = 32,
  move = "push-in",
}) => {
  const frame = useCurrentFrame();
  const { width: CANVAS_W, height: CANVAS_H, durationInFrames, fps } = useVideoConfig();
  const landscape = CANVAS_W > CANVAS_H;
  const camera = useContext(CameraContext);

  const hasCutout = useContext(CutoutLayoutContext);
  const cutoutAnchor = useContext(CutoutAnchorContext);
  const geometry = evidenceGeometry(bbox, highlights, hasCutout, Boolean(headline), tightCrop, padding, CANVAS_W, CANVAS_H);
  const {marks, bx, by, bw, bh, fx, fy, fitScale, fade: edgeFade,
    safeTop: SAFE_TOP, safeHeight: SAFE_HEIGHT, headerHeight: HEADER_H,
    stageLeft: STAGE_LEFT, stageWidth: STAGE_W,
    cardWidth: cardW, contentHeight: contentH} = geometry;
  const totalCardH = contentH + HEADER_H;

  const pop = usePop(0);
  const rackBlur = useRackFocus(8, 7.0);
  const cardScale = 0.97 + 0.03 * pop;
  const cardRise = 16 * (1 - Math.min(1, pop));

  const t = useShotProgress();
  const tilt = useCardTilt(t, move);
  const {zoom, x: cameraX, y: cameraY} = evidenceCamera(geometry, move, t, camera.amount);
  const originX = (bx + bw / 2) * fitScale;
  const originY = (by + bh / 2) * fitScale;

  const outline = !(highlights && highlights.length);
  const dark = highlightTheme === "dark";
  const strokes = marks.map((m, i) => ({
    left: m[0] * fitScale - 3,
    top: m[1] * fitScale - 2,
    width: m[2] * fitScale + 6,
    height: m[3] * fitScale + 4,
    progress: markerProgress(frame, i, marks.length, durationInFrames, fps),
  }));

  // Animated hand-drawn curved ink arrow strictly synced to the cutout's active window
  const cutoutStartFrame = Math.round((cutoutAnchor.start ?? 0) * fps);
  const cutoutEndFrame = Math.round(((cutoutAnchor.start ?? 0) + (cutoutAnchor.duration ?? durationInFrames / fps)) * fps);
  const arrowDraw = interpolate(frame, [cutoutStartFrame + 5, cutoutStartFrame + 16], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const arrowFadeOut = interpolate(frame, [cutoutEndFrame - 8, cutoutEndFrame], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const arrowInWindow = frame >= cutoutStartFrame + 4 && frame < cutoutEndFrame;
  const cardTopY = Math.round(SAFE_TOP + (SAFE_HEIGHT - totalCardH) / 2);
  const slot = cutoutAnchor.slot ?? "center";
  const arrowStartX = landscape
    ? 1350
    : slot === "left" ? 270 : slot === "right" ? 770 : 540;
  const arrowStartY = landscape ? Math.max(240, cardTopY + 40) : 458;
  const arrowEndX = landscape ? STAGE_LEFT + cardW + 14 : (slot === "left" ? 390 : slot === "right" ? 650 : 540);
  const arrowEndY = landscape ? Math.max(280, cardTopY + 110) : Math.max(486, cardTopY - 14);
  const showArrow = hasCutout && arrowInWindow && (!landscape ? arrowEndY - arrowStartY > 28 : true);

  // Animated crimson underline under headline banner
  const headlineRule = interpolate(frame, [5, 18], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  // Selection bracket pulse
  const bracketOpacity = interpolate(frame, [4, 14], [0, 0.92], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ backgroundColor: "transparent", overflow: "hidden" }}>
      <Backdrop captureId={captureId} move={oppositeMove(move)} />

      {/* Animated Hand-Drawn Curved Ink Arrow (Edison / Lamarr documentary annotation) */}
      {showArrow && (
        <svg
          width={CANVAS_W}
          height={CANVAS_H}
          style={{ position: "absolute", inset: 0, zIndex: 28, pointerEvents: "none", opacity: 0.88 * arrowFadeOut }}
        >
          <path
            d={
              landscape
                ? `M ${arrowStartX} ${arrowStartY} Q ${arrowStartX - 36} ${arrowStartY + 56} ${arrowEndX} ${arrowEndY}`
                : `M ${arrowStartX} ${arrowStartY} Q ${arrowStartX + (slot === "right" ? -56 : 56)} ${(arrowStartY + arrowEndY) / 2} ${arrowEndX} ${arrowEndY}`
            }
            fill="none"
            stroke="#f6f1e5"
            strokeWidth={3.5}
            strokeLinecap="round"
            strokeDasharray="340"
            strokeDashoffset={340 * (1 - arrowDraw)}
            filter="drop-shadow(0 3px 6px rgba(0,0,0,0.65))"
          />
          {arrowDraw > 0.78 && (
            <path
              d={
                landscape
                  ? `M ${arrowEndX + 14} ${arrowEndY - 10} L ${arrowEndX} ${arrowEndY} L ${arrowEndX + 16} ${arrowEndY + 9}`
                  : `M ${arrowEndX - 11} ${arrowEndY - 13} L ${arrowEndX} ${arrowEndY} L ${arrowEndX + 12} ${arrowEndY - 12}`
              }
              fill="none"
              stroke="#fde047"
              strokeWidth={3.5}
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          )}
        </svg>
      )}

      {/* Broadsheet Cut-Paper Headline Banner with Munch-style animated crimson bar */}
      {headline && <div style={{position: "absolute",
        top: landscape ? 72 : (hasCutout ? 484 : 196),
        left: landscape ? (hasCutout ? 72 : 96) : 48,
        right: landscape ? (hasCutout ? 540 : 120) : 72,
        zIndex: 25,
        filter: rackBlur > 0.1 ? `blur(${rackBlur.toFixed(2)}px)` : undefined}}>
        <div style={{
          display: "inline-block",
          background: "#f6f1e5",
          color: "#0f172a",
          padding: landscape ? "10px 22px 14px" : "14px 24px 18px",
          borderLeft: "7px solid #b91c1c",
          borderTop: "1px solid #d6cbb5",
          borderRight: "1px solid #d6cbb5",
          borderBottom: "3px solid #1e293b",
          boxShadow: "0 18px 38px rgba(0, 0, 0, 0.72), 4px 5px 0px #cfc5b0",
          transform: `translateY(${10 * (1 - Math.min(1, pop))}px) rotate(-0.6deg)`,
          fontFamily: "Georgia, 'Times New Roman', serif",
          fontSize: landscape ? Math.min(44, headlineFontSize(headline)) : Math.min(62, headlineFontSize(headline)),
          fontWeight: 900,
          lineHeight: 1.06,
          letterSpacing: -0.8,
          whiteSpace: "pre-line",
          position: "relative",
        }}>
          {headline}
          <div style={{
            marginTop: 8,
            height: 4,
            width: `${Math.round(100 * headlineRule)}%`,
            background: "#b91c1c",
          }} />
        </div>
      </div>}

      {/* Hero Newspaper Clipping Stage with 2.5D perspective tilt & rack-focus entrance */}
      <div
        style={{
          position: "absolute",
          top: SAFE_TOP,
          left: STAGE_LEFT,
          width: STAGE_W,
          height: SAFE_HEIGHT,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
          perspective: 1400,
        }}
      >
        <div
          style={{
            transform: `translateY(${cardRise}px) scale(${cardScale}) rotateX(${tilt.rotateX.toFixed(2)}deg) rotateY(${tilt.rotateY.toFixed(2)}deg) rotate(-0.35deg)`,
            width: cardW,
            height: totalCardH,
            position: "relative",
            filter: rackBlur > 0.1
              ? `blur(${rackBlur.toFixed(2)}px) drop-shadow(0 30px 48px rgba(0, 0, 0, 0.82))`
              : "drop-shadow(0 30px 48px rgba(0, 0, 0, 0.82))",
            display: "flex",
            flexDirection: "column",
          }}
        >
          {/* Decorative Torn Deckle Top Edge & Dual Diagonal Corner Masking Tape */}
          <div style={{
            position: "absolute", top: -9, left: 0, width: cardW, height: 10,
            backgroundColor: "#f5efe2", clipPath: TORN_TOP_POLY, pointerEvents: "none",
          }} />
          <div style={{
            position: "absolute", top: -17, left: 26, width: 104, height: 24,
            background: "linear-gradient(90deg, rgba(238,225,188,0.84), rgba(248,240,214,0.90), rgba(234,220,182,0.82))",
            borderTop: "1px solid rgba(255,255,255,0.45)",
            borderBottom: "1px solid rgba(155,140,108,0.45)",
            boxShadow: "0 3px 7px rgba(0,0,0,0.34)",
            transform: "rotate(-12deg)",
            zIndex: 25,
            pointerEvents: "none",
          }} />
          <div style={{
            position: "absolute", top: -17, right: 26, width: 104, height: 24,
            background: "linear-gradient(90deg, rgba(238,225,188,0.84), rgba(248,240,214,0.90), rgba(234,220,182,0.82))",
            borderTop: "1px solid rgba(255,255,255,0.45)",
            borderBottom: "1px solid rgba(155,140,108,0.45)",
            boxShadow: "0 3px 7px rgba(0,0,0,0.34)",
            transform: "rotate(11deg)",
            zIndex: 25,
            pointerEvents: "none",
          }} />

          {/* Selection-Box Corner Registration Brackets (Lamarr patent-dossier cue) */}
          <div style={{position: "absolute", top: -16, left: -12, width: 22, height: 22, borderTop: "3px solid #38bdf8", borderLeft: "3px solid #38bdf8", opacity: bracketOpacity, pointerEvents: "none"}} />
          <div style={{position: "absolute", bottom: -16, right: -12, width: 22, height: 22, borderBottom: "3px solid #38bdf8", borderRight: "3px solid #38bdf8", opacity: bracketOpacity, pointerEvents: "none"}} />

          {/* Broadsheet Masthead Header Bar */}
          <div
            style={{
              height: HEADER_H,
              backgroundColor: "#f5efe2",
              backgroundImage: "repeating-linear-gradient(0deg, rgba(120,105,80,0.04) 0px, rgba(120,105,80,0.04) 1px, transparent 1px, transparent 3px)",
              borderBottom: "3px double #1e293b",
              borderLeft: "4px solid #0f172a",
              borderRight: "1px solid #cbbfa8",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              padding: "0 20px",
              zIndex: 10,
              flexShrink: 0,
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 12, minWidth: 0 }}>
              <span style={{
                padding: "4px 12px",
                backgroundColor: "#0f172a",
                color: "#f6f1e5",
                fontFamily: "'Consolas', 'Courier New', monospace",
                fontSize: landscape ? 18 : 20,
                fontWeight: 800,
                letterSpacing: 1.4,
                textTransform: "uppercase",
                flexShrink: 0,
              }}>
                CLIPPING
              </span>
              <span style={{
                fontFamily: "Georgia, 'Times New Roman', serif",
                fontSize: landscape ? 27 : 30,
                fontWeight: 800,
                color: "#0f172a",
                letterSpacing: -0.2,
                whiteSpace: "nowrap",
                overflow: "hidden",
                textOverflow: "ellipsis",
              }}>
                {sourceLabel || "Primary Source Record"}
              </span>
            </div>
            <span style={{
              padding: "3px 11px",
              border: "2px solid #991b1b",
              color: "#991b1b",
              fontFamily: "'Consolas', 'Courier New', monospace",
              fontSize: landscape ? 16 : 18,
              fontWeight: 800,
              letterSpacing: 1.2,
              textTransform: "uppercase",
              transform: "rotate(1.6deg)",
              flexShrink: 0,
            }}>
              PRIMARY RECORD
            </span>
          </div>

          {/* Authentic Unaltered Screenshot Content Area */}
          <div
            style={{
              width: cardW,
              height: contentH,
              overflow: "hidden",
              position: "relative",
              backgroundColor: dark ? "#0b0f19" : "#faf7f0",
              borderLeft: "4px solid #0f172a",
              borderRight: "1px solid #cbbfa8",
              borderBottom: "2px solid #b8ab92",
              maskImage: `linear-gradient(to bottom, transparent 0px, black ${edgeFade}px, black calc(100% - ${edgeFade}px), transparent 100%)`,
              WebkitMaskImage: `linear-gradient(to bottom, transparent 0px, black ${edgeFade}px, black calc(100% - ${edgeFade}px), transparent 100%)`,
            }}
          >
            <div
              style={{
                position: "absolute",
                left: -fx * fitScale,
                top: -fy * fitScale,
                width: SRC_W * fitScale,
                height: SRC_H * fitScale,
                transform: `translate(${cameraX}px, ${cameraY}px) scale(${zoom})`,
                transformOrigin: `${originX}px ${originY}px`,
              }}
            >
              <Img
                src={staticFile(`captures/${captureId}.png`)}
                style={{ position: "absolute", left: 0, top: 0, width: SRC_W * fitScale, height: SRC_H * fitScale }}
              />
              {strokes.map((s, i) => s.progress > 0 && (
                <div
                  key={i}
                  style={{
                    position: "absolute",
                    left: s.left,
                    top: s.top,
                    width: s.width * s.progress,
                    height: s.height,
                    backgroundColor: outline ? "transparent" : dark ? "rgba(250, 204, 21, 0.34)" : "rgba(250, 204, 21, 0.58)",
                    borderRadius: outline ? 6 : 2,
                    transform: outline ? undefined : "skewX(-6deg)",
                    boxShadow: outline ? "0 0 0 3px rgba(185, 28, 28, 0.88)" : dark ? "inset 4px 0 0 rgba(253, 224, 71, 0.95)" : "inset 4px 0 0 rgba(202, 138, 4, 0.95)",
                    pointerEvents: "none",
                    mixBlendMode: outline ? "normal" : dark ? "screen" : "multiply",
                  }}
                />
              ))}
            </div>
          </div>

          {/* Decorative Torn Deckle Bottom Edge */}
          <div style={{
            position: "absolute", bottom: -9, left: 0, width: cardW, height: 10,
            backgroundColor: "#e8dfc9", clipPath: TORN_BOT_POLY, pointerEvents: "none",
          }} />
        </div>
      </div>
    </AbsoluteFill>
  );
};
