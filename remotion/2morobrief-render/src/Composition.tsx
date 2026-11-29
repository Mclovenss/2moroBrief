import React from "react";
import { Audio, AbsoluteFill, Sequence, staticFile } from "remotion";
import { CalculateMetadataFunction, Composition } from "remotion";
import { TransitionPresentation, TransitionSeries, linearTiming } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { slide } from "@remotion/transitions/slide";
import { wipe } from "@remotion/transitions/wipe";
import { Easing } from "remotion";
import brief from "./brief.json";
import { ProgressBar } from "./components/ProgressBar";
import { CameraContext, CameraPlan, moveForIndex } from "./motion";
import {Backdrop, SharedBackdropContext} from "./components/Backdrop";
import { EvidenceCardSlide } from "./slides/EvidenceCardSlide";
import { StatCalloutSlide } from "./slides/StatCalloutSlide";
import { QuoteSlide } from "./slides/QuoteSlide";
import { SplitSlide } from "./slides/SplitSlide";
import { Captions, CaptionCue } from "./components/Captions";
import { MusicBed } from "./components/MusicBed";
import { OutroSlide } from "./slides/OutroSlide";

import {Cutout, CutoutAnchorContext, CutoutLayoutContext, CutoutPlan} from "./components/Cutout";

const FPS = 30;
const CANVAS_W = 1080;
const CANVAS_H = 1920;

// Must match TRANSITION_FRAMES in pipeline.py's apply_transition_padding()
// exactly -- that's what pads each shot's frame count so the crossfade overlap
// (TransitionSeries renders adjacent sequences OVERLAPPING by this many frames,
// which shortens the total by transitionFrames * (numShots - 1) versus a hard
// cut) still lands on the narration's actual length.
const TRANSITION_FRAMES = 12;

type SlideType = "full_bleed" | "evidence" | "stat" | "quote" | "split" | "outro";

type Shot = {
  cutout?: CutoutPlan;
  cutouts?: CutoutPlan[];
  camera?: CameraPlan;
  capture_id: string;
  bbox: [number, number, number, number]; // original text/element bbox
  highlights?: [number, number, number, number][]; // evidence: line boxes of the exact target_text (harvester-measured)
  highlightTheme?: "light" | "dark"; // page tone under the lines: multiply marker on light pages, screen marker on dark
  crop?: [number, number, number, number]; // x, y, w, h -- pre-computed exact 9:16 aspect rect (full_bleed only)
  duration: number; // seconds (informational; frames is authoritative)
  frames: number; // authoritative frame count, computed from CUMULATIVE audio time
  // upstream in pipeline.py's compute_frame_boundaries() -- prevents the
  // gap/overlap drift that independent per-shot Math.round() caused.
  label?: string; // internal editorial label, not rendered
  chapter?: string; // optional broadcast chapter title for widescreen long-form
  type?: SlideType; // which slide component renders this shot; defaults to full_bleed
  sourceLabel?: string; // evidence/stat: e.g. "CNBC", "Anthropic"
  headline?: string; // optional editorial summary, separate from authentic source pixels
  tightCrop?: boolean; // tightly frame a measured passage without adjacent content
  statValue?: number; // stat only
  statSuffix?: string; // stat only, e.g. "million"
  statCaption?: string; // stat only, supporting text under the number
  quoteText?: string; // quote only
  quoteAttribution?: string; // quote only
  quoteBgBbox?: [number, number, number, number]; // quote only, optional -- defaults to full frame
  splitBottomCaptureId?: string; // split only -- top half uses capture_id/bbox
  splitBottomBbox?: [number, number, number, number]; // split only
  splitTopLabel?: string; // split only
  splitBottomLabel?: string; // split only
};

export type Brief = {
  format?: "short" | "longform";
  script: string;
  captures: { id: string; url: string }[];
  shots: Shot[];
  music?: string; // filename under public/music/, picked from the 3-track library by pipeline.py
  captions?: CaptionCue[];
  musicVolume?: number; // maximum bed gain, clamped to 0.12
  mixedAudio?: string; // prepared mastered mix, replaces narration and music
  narration?: string; // filename under public/, defaults to the pipeline's staged narration.wav
};

const typedBrief = brief as unknown as Brief;

// Each shot gets a different slow camera move (push-in, pan-left, pull-out, ...)
// so the video never repeats the same motion twice in a row.
const ShotSlide: React.FC<{ shot: Shot; index: number }> = ({ shot, index }) => {
  const move = shot.camera?.move ?? moveForIndex(index);
  switch (shot.type) {
    case "evidence":
      return <EvidenceCardSlide captureId={shot.capture_id} bbox={shot.bbox} highlights={shot.highlights} highlightTheme={shot.highlightTheme} sourceLabel={shot.sourceLabel} headline={shot.headline} tightCrop={shot.tightCrop} move={move} />;
    case "stat":
      return (
        <StatCalloutSlide
          value={shot.statValue ?? 0}
          suffix={shot.statSuffix}
          label={shot.statCaption ?? ""}
          sourceLabel={shot.sourceLabel}
          backgroundCaptureId={shot.capture_id}
          backgroundBbox={shot.bbox}
          move={move}
        />
      );
    case "quote":
      // NOT shot.bbox -- that's the foreground text region evidence/stat crop
      // toward; a quote's background is atmospheric texture, so it defaults to
      // the full frame (cover-fit) unless quoteBgBbox says otherwise.
      return (
        <QuoteSlide
          quote={shot.quoteText ?? ""}
          attribution={shot.quoteAttribution}
          backgroundCaptureId={shot.capture_id}
          backgroundBbox={shot.quoteBgBbox}
          move={move}
        />
      );
    case "split":
      return (
        <SplitSlide
          topCaptureId={shot.capture_id}
          topBbox={shot.bbox}
          topLabel={shot.splitTopLabel}
          bottomCaptureId={shot.splitBottomCaptureId ?? shot.capture_id}
          bottomBbox={shot.splitBottomBbox ?? shot.bbox}
          bottomLabel={shot.splitBottomLabel}
          move={move}
        />
      );
    case "outro":
      return (
        <OutroSlide
          channelName={shot.sourceLabel ?? "2moroBrief"}
          tagline={shot.headline ?? "Unexplained files. Frontier tech."}
          subTagline={shot.quoteText ?? "Stay ahead of tomorrow."}
          playAudio={(shot.duration ?? 3.5) >= 2.0}
        />
      );
    case "full_bleed":
    default:
      // Keep orbital background visible around source material in every shot.
      return <EvidenceCardSlide captureId={shot.capture_id} bbox={shot.bbox} highlights={shot.highlights} highlightTheme={shot.highlightTheme} sourceLabel={shot.sourceLabel} headline={shot.headline} tightCrop={shot.tightCrop} move={move} />;
  }
};

const isBeat = (s: Shot | undefined) => s?.type === "stat" || s?.type === "quote";

// Documentary motion-graphics transitions: vertical card-stack slides, matte wipes,
// and sideways page turns, each locked to TRANSITION_FRAMES so audio timing stays exact.
type AnyTransition = TransitionPresentation<Record<string, unknown>>;
const transitionFor = (prev: Shot, next: Shot, index: number): AnyTransition => {
  if (next.type === "outro") return fade() as unknown as AnyTransition;
  if (isBeat(next)) return slide({ direction: "from-bottom" }) as unknown as AnyTransition;
  if (isBeat(prev)) return wipe({ direction: "from-left" }) as unknown as AnyTransition;
  const cycle: AnyTransition[] = [
    slide({ direction: "from-bottom" }) as unknown as AnyTransition,
    wipe({ direction: "from-left" }) as unknown as AnyTransition,
    slide({ direction: "from-right" }) as unknown as AnyTransition,
  ];
  return cycle[index % cycle.length];
};
const transitionTiming = linearTiming({
  durationInFrames: TRANSITION_FRAMES,
  easing: Easing.bezier(0.76, 0, 0.24, 1),
});

const MainVideo: React.FC<Brief> = (props) => {
  const activeBrief = props?.shots && props.shots.length > 0 ? props : typedBrief;
  const isLongform = activeBrief.format === "longform";
  return (
    <AbsoluteFill style={{ backgroundColor: "black" }}>
      <Audio src={staticFile(activeBrief.mixedAudio ?? activeBrief.narration ?? "narration.wav")} />
      {!activeBrief.mixedAudio && activeBrief.music && <MusicBed src={activeBrief.music} captions={activeBrief.captions} maxVolume={activeBrief.musicVolume} />}
      <Backdrop />
      <SharedBackdropContext.Provider value={true}>
      <TransitionSeries>
        {activeBrief.shots.map((shot, i) => {
          const frames = shot.frames || Math.round((shot.duration || 1) * FPS);
          const shotCutouts = shot.cutouts ?? (shot.cutout ? [shot.cutout] : []);
          const firstCutout = shotCutouts[0];
          return (
            <React.Fragment key={`shot-${i}`}>
              <TransitionSeries.Sequence durationInFrames={frames}>
                <CameraContext.Provider value={shot.camera ?? {}}>
                  <CutoutLayoutContext.Provider value={shotCutouts.length > 0}>
                    <CutoutAnchorContext.Provider value={{
                      active: shotCutouts.length > 0,
                      slot: firstCutout?.placement?.slot,
                      start: firstCutout?.start,
                      duration: firstCutout?.duration,
                    }}>
                    <ShotSlide shot={shot} index={i} />
                    {i === 0 && shot.type !== "outro" && (
                      <Sequence durationInFrames={14}>
                        <Audio src={staticFile("sfx/hook_thud.wav")} volume={0.28} />
                      </Sequence>
                    )}
                    {i > 0 && shot.type !== "outro" && (
                      <Sequence durationInFrames={14}>
                        <Audio src={staticFile("sfx/paper_whoosh.wav")} volume={0.22} />
                      </Sequence>
                    )}
                    {(shot.type === "stat" || shot.type === "quote" || shot.type === "split") && (
                      <Sequence from={2} durationInFrames={16}>
                        <Audio src={staticFile("sfx/stat_chime.wav")} volume={0.18} />
                      </Sequence>
                    )}
                    {i < activeBrief.shots.length - 1 &&
                      (activeBrief.shots[i + 1].type === "stat" ||
                        activeBrief.shots[i + 1].type === "quote" ||
                        activeBrief.shots[i + 1].type === "split") &&
                      frames > 24 && (
                      <Sequence from={frames - 20} durationInFrames={20}>
                        <Audio src={staticFile("sfx/tension_riser.wav")} volume={0.15} />
                      </Sequence>
                    )}
                    {shotCutouts.map((plan) => (
                      <React.Fragment key={plan.src}>
                        <Cutout plan={plan} />
                        <Sequence from={Math.max(0, Math.round(plan.start * FPS))} durationInFrames={8}>
                          <Audio src={staticFile("sfx/cutout_slap.wav")} volume={0.26} />
                        </Sequence>
                      </React.Fragment>
                    ))}
                    {isLongform && shot.chapter && shot.type !== "outro" && (
                      <div style={{
                        position: "absolute", top: 20, left: 72, zIndex: 45, pointerEvents: "none",
                        display: "inline-flex", alignItems: "center", gap: 10,
                        padding: "6px 16px",
                        background: "#f6f1e5",
                        border: "2px solid #0f172a",
                        boxShadow: "0 8px 20px rgba(0, 0, 0, 0.55), 2px 3px 0px #0f172a",
                        transform: "rotate(-0.5deg)",
                        fontFamily: "Georgia, 'Times New Roman', serif", fontSize: 17, fontWeight: 800,
                        letterSpacing: 0.8, textTransform: "uppercase", color: "#0f172a",
                      }}>
                        <span style={{padding: "1px 7px", background: "#b91c1c", color: "#f6f1e5", fontFamily: "'Consolas', monospace", fontSize: 14, letterSpacing: 1.2}}>THE 2MORO BRIEF</span>
                        <span>{shot.chapter}</span>
                      </div>
                    )}
                    </CutoutAnchorContext.Provider>
                  </CutoutLayoutContext.Provider>
                </CameraContext.Provider>
              </TransitionSeries.Sequence>
              {i < activeBrief.shots.length - 1 && (
                <TransitionSeries.Transition
                  key={`transition-${i}`}
                  presentation={transitionFor(shot, activeBrief.shots[i + 1], i)}
                  timing={transitionTiming}
                />
              )}
            </React.Fragment>
          );
        })}
      </TransitionSeries>
      </SharedBackdropContext.Provider>
      <ProgressBar />
      <Captions captions={activeBrief.captions} />
    </AbsoluteFill>
  );
};

const calculateMetadata: CalculateMetadataFunction<Brief> = ({ props }) => {
  const activeBrief = props?.shots && props.shots.length > 0 ? props : typedBrief;
  const rawTotal = activeBrief.shots.reduce((sum, s) => sum + (s.frames || Math.round((s.duration || 1) * FPS)), 0);
  // TransitionSeries overlaps each cut by TRANSITION_FRAMES, so the rendered
  // duration is shorter than the sum of sequence lengths by one transition per
  // gap between shots -- pipeline.py's apply_transition_padding() pre-inflated
  // shot.frames so this nets back out to the narration's actual length.
  const overlapFrames = TRANSITION_FRAMES * Math.max(activeBrief.shots.length - 1, 0);
  const isLongform = activeBrief.format === "longform";
  return {
    durationInFrames: Math.max(1, rawTotal - overlapFrames),
    width: isLongform ? 1920 : CANVAS_W,
    height: isLongform ? 1080 : CANVAS_H,
  };
};

export const MainComposition = () => {
  return (
    <Composition
      id="2moroBrief"
      component={MainVideo}
      durationInFrames={300}
      fps={FPS}
      width={CANVAS_W}
      height={CANVAS_H}
      defaultProps={typedBrief}
      calculateMetadata={calculateMetadata}
    />
  );
};

