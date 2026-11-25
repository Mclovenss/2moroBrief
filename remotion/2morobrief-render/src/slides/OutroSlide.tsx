import React from "react";
import { AbsoluteFill, Audio, staticFile } from "remotion";
import { Backdrop } from "../components/Backdrop";
import { GlassmorphicOutro } from "../components/GlassmorphicOutro";

interface OutroSlideProps {
  channelName?: string;
  tagline?: string;
  subTagline?: string;
  playAudio?: boolean;
}

export const OutroSlide: React.FC<OutroSlideProps> = ({
  channelName,
  tagline,
  subTagline,
  playAudio = true,
}) => {
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      {playAudio && <Audio src={staticFile("outro_narration.wav")} />}
      <Backdrop dim={0.4} />
      <GlassmorphicOutro
        channelName={channelName}
        tagline={tagline}
        subTagline={subTagline}
      />
    </AbsoluteFill>
  );
};
