import { useCurrentFrame, useVideoConfig } from "remotion";
import { ACCENT } from "../motion";

// Sleek story progress bar along the top edge (avoids collision with YouTube Shorts native scrub bar at the bottom).
// Must be rendered at the composition root (outside any Sequence) so the frame
// and duration it reads are the whole video's, not one shot's.
export const ProgressBar: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames, width } = useVideoConfig();
  const progress = Math.min(1, frame / Math.max(1, durationInFrames - 1));
  return (
    <div style={{ position: "absolute", left: 0, top: 0, width, height: 6, backgroundColor: "rgba(255,255,255,0.14)", zIndex: 60 }}>
      <div
        style={{
          width: width * progress,
          height: "100%",
          backgroundColor: ACCENT,
          boxShadow: `0 0 14px ${ACCENT}, 0 0 6px ${ACCENT}`,
        }}
      />
    </div>
  );
};
