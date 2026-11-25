import {createContext, useContext} from "react";
import {AbsoluteFill} from "remotion";
import {CameraMove} from "../motion";
import {OrbitGlobe} from "./OrbitGlobe";

export const SharedBackdropContext = createContext(false);

// Production mounts one backdrop outside transitions, so orbital time never resets.
// Preserves the rotating wireframe planet while layering dossier atmosphere:
// faint engineering micro-grid, overhead spotlight cone, microfilm scanlines, and cinema vignette.
export const Backdrop: React.FC<{captureId?: string; move?: CameraMove; dim?: number}> = ({dim = 0.54}) => {
  const shared = useContext(SharedBackdropContext);
  if (shared) return null;
  return (
    <AbsoluteFill style={{background: "linear-gradient(145deg, #103545 0%, #122749 48%, #211944 100%)", overflow: "hidden"}}>
      <OrbitGlobe />
      {/* Faint archival engineering hairline grid */}
      <AbsoluteFill style={{
        backgroundImage:
          "linear-gradient(to right, rgba(246, 241, 229, 0.036) 1px, transparent 1px), " +
          "linear-gradient(to bottom, rgba(246, 241, 229, 0.036) 1px, transparent 1px)",
        backgroundSize: "54px 54px",
        pointerEvents: "none",
      }} />
      {/* Subtle press dot grain */}
      <AbsoluteFill style={{
        backgroundImage: "radial-gradient(rgba(246, 241, 229, 0.05) 1px, transparent 1px)",
        backgroundSize: "16px 16px",
        pointerEvents: "none",
      }} />
      {/* Overhead documentary spotlight cone illuminating the focal desk area */}
      <AbsoluteFill style={{
        background:
          "radial-gradient(ellipse 68% 52% at 50% 16%, rgba(125, 211, 252, 0.14) 0%, rgba(246, 241, 229, 0.05) 38%, transparent 72%)",
        pointerEvents: "none",
      }} />
      {/* Ultra-subtle microfilm / CRT scanlines */}
      <AbsoluteFill style={{
        backgroundImage:
          "repeating-linear-gradient(0deg, rgba(255, 255, 255, 0.022) 0px, rgba(255, 255, 255, 0.022) 1px, transparent 1px, transparent 4px)",
        pointerEvents: "none",
      }} />
      {/* Dramatic cinema edge vignette */}
      <AbsoluteFill style={{
        background: `radial-gradient(ellipse at 50% 42%, transparent 26%, rgba(4, 7, 18, ${dim}) 100%)`,
        pointerEvents: "none",
      }} />
    </AbsoluteFill>
  );
};
