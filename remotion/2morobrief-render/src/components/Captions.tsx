import React from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import {cueForFrame} from "../captionVisibility";

export type CaptionWord = { text: string; startFrame: number; endFrame: number };
export type CaptionCue = CaptionWord & { words?: CaptionWord[]; timing?: "estimated" | "aligned" };

const CONNECTOR_WORDS = new Set([
  "a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "with", "and",
  "or", "as", "is", "are", "was", "were", "be", "from", "that", "this", "it",
  "its", "into", "over", "still", "now", "through",
]);

// Word times are absolute composition frames supplied by the timing pipeline.
export const validWords = (cue: CaptionCue): CaptionWord[] => {
  const words = cue.words;
  if (!words?.length || words.some((w, i) => !w.text.trim() ||
    !Number.isFinite(w.startFrame) || !Number.isFinite(w.endFrame) ||
    w.endFrame <= w.startFrame || w.startFrame < cue.startFrame ||
    w.endFrame > cue.endFrame || (i > 0 && w.startFrame < words[i - 1].endFrame))) return [];
  return words;
};

// Mixed-Weight Kinetic Cut-Paper Captions (Edison / Munch style):
// light italic connectors contrasted with heavy bold power words, yellow chisel pop, and crimson underline.
export const Captions: React.FC<{ captions?: CaptionCue[]; hide?: boolean }> = ({ captions, hide = false }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const landscape = width > height;
  const cue = cueForFrame(captions ?? [], frame, fps);
  if (hide || !cue) return null;
  const words = validWords(cue);
  const entrance = spring({frame: frame - cue.startFrame, fps, config: {damping: 22, stiffness: 260, mass: 0.6}});
  return (
    <div style={{position: "absolute",
      left: landscape ? 160 : 48,
      right: landscape ? 160 : 128,
      bottom: landscape ? 36 : 416,
      display: "flex", justifyContent: "center", pointerEvents: "none", zIndex: 50}}>
      <div style={{
        transform: `translateY(${10 * (1 - entrance)}px) scale(${0.97 + 0.03 * entrance}) rotate(-0.35deg)`,
        background: "#f6f1e5",
        backgroundImage: "repeating-linear-gradient(0deg, rgba(120,105,80,0.035) 0px, rgba(120,105,80,0.035) 1px, transparent 1px, transparent 3px)",
        padding: landscape ? "12px 26px 15px" : "16px 26px 19px",
        borderRadius: 3,
        border: "2.5px solid #0f172a",
        boxShadow: "0 18px 36px rgba(0,0,0,0.8), 3px 4px 0px #0f172a",
        position: "relative",
        overflow: "hidden",
        maxWidth: "100%",
        textAlign: "center",
        fontFamily: "Georgia, 'Times New Roman', serif",
        fontSize: landscape ? (cue.text.length > 90 ? 33 : 40) : (cue.text.length > 80 ? 39 : 46),
        lineHeight: 1.28,
        color: "#0f172a",
        overflowWrap: "anywhere",
      }}>
        {words.length ? words.map((word, i) => {
          const active = frame >= word.startFrame && frame < word.endFrame;
          const spoken = frame >= word.endFrame;
          const clean = word.text.replace(/[^a-zA-Z0-9]/g, "").toLowerCase();
          const isConnector = CONNECTOR_WORDS.has(clean);
          const pop = active ? spring({frame: frame - word.startFrame, fps, config: {damping: 20, stiffness: 300}}) : 1;
          return <React.Fragment key={`${word.startFrame}-${i}`}><span style={{
            display: "inline-block",
            padding: "0 6px",
            borderRadius: 2,
            fontWeight: active ? 900 : isConnector ? 400 : 900,
            fontStyle: isConnector && !active ? "italic" : "normal",
            fontSize: isConnector && !active ? "0.88em" : "1.03em",
            letterSpacing: isConnector ? 0 : -0.4,
            color: active ? "#0f172a" : spoken ? "#1e293b" : "#475569",
            backgroundColor: active ? "#fde047" : "transparent",
            boxShadow: active ? "inset 0 -3.5px 0 #b91c1c" : undefined,
            transform: active ? `translateY(${-2.5 * pop}px) scale(${1 + 0.045 * pop})` : undefined,
          }}>{word.text}</span>{i < words.length - 1 ? " " : ""}</React.Fragment>;
        }) : cue.text}
        <div style={{
          position: "absolute", left: 0, bottom: 0, height: 4, background: "#b91c1c",
          width: `${100 * Math.min(1, Math.max(0, (frame - cue.startFrame) / (cue.endFrame - cue.startFrame)))}%`,
          opacity: 0.9,
        }} />
      </div>
    </div>
  );
};
