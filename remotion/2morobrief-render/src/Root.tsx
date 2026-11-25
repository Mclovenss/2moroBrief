import "./index.css";
import {Backdrop, SharedBackdropContext} from "./components/Backdrop";
import { AbsoluteFill, Composition, Series } from "remotion";
import { MainComposition } from "./Composition";
import { Captions } from "./components/Captions";
import { EvidenceCardSlide } from "./slides/EvidenceCardSlide";
import { SplitSlide } from "./slides/SplitSlide";
import { FullBleedSlide } from "./slides/FullBleedSlide";

import { StatCalloutSlide } from "./slides/StatCalloutSlide";
import { QuoteSlide } from "./slides/QuoteSlide";
import { OutroSlide } from "./slides/OutroSlide";
import {CutoutLayoutContext} from "./components/Cutout";

// Silent design fixture only. Never stage or publish it as a news production.
const GraphicsPreview: React.FC = () => <AbsoluteFill>
  <Backdrop />
  <SharedBackdropContext.Provider value={true}>
    <Series>
      <Series.Sequence durationInFrames={120}>
        <CutoutLayoutContext.Provider value={true}>
          <EvidenceCardSlide captureId="alibaba_moonshot" bbox={[170, 1476, 520, 90.625]}
            sourceLabel="CNBC · archived source" headline={"Evidence that stays\nreadable."} tightCrop />
        </CutoutLayoutContext.Provider>
      </Series.Sequence>
      <Series.Sequence durationInFrames={120}>
        <StatCalloutSlide value={12.375} suffix="%" label="Sample value. Every sourced decimal stays intact."
          sourceLabel="Synthetic design sample" />
      </Series.Sequence>
      <Series.Sequence durationInFrames={120}>
        <QuoteSlide quote="A clear statement, with its source visible from the start."
          attribution="Synthetic design sample" />
      </Series.Sequence>
    </Series>
  </SharedBackdropContext.Provider>
  <Captions captions={[
    {text: "One idea. Clear evidence.", startFrame: 0, endFrame: 120},
    {text: "The number. The unit. The context.", startFrame: 120, endFrame: 240},
    {text: "Give each quote time to read.", startFrame: 240, endFrame: 360},
  ]} />
  <div style={{position: "absolute", bottom: 130, left: 64, right: 64, textAlign: "center",
    fontFamily: "Segoe UI", fontSize: 24, color: "#b3c4d6", letterSpacing: 2}}>
    SILENT DESIGN PREVIEW · SAMPLE / ARCHIVED CONTENT
  </div>
</AbsoluteFill>;

// Runnable checks for each slide type against real captures that live
// permanently in public/captures/ -- open "EvidenceCardTest" etc. in Remotion
// Studio, or `npx remotion still EvidenceCardTest --frame=60 out/x.png`.
// Hardcoded on purpose: src/brief.json is re-staged by pipeline.py for every
// video, so looking capture ids up there breaks as soon as a different video
// is staged.
const EvidenceCardTest: React.FC = () => (
  <Series>
    <Series.Sequence durationInFrames={90}>
      <EvidenceCardSlide captureId="alibaba_moonshot" bbox={[170, 1476, 520, 90.625]} sourceLabel="CNBC" />
    </Series.Sequence>
    <Series.Sequence durationInFrames={90}>
      <EvidenceCardSlide captureId="anthropic_report_title" bbox={[100, 164, 880, 192]} sourceLabel="Anthropic" />
    </Series.Sequence>
  </Series>
);

// Same idea for the two slide types not used by the current brief.
const SplitTest: React.FC = () => (
  <SplitSlide
    topCaptureId="cnbc_headline"
    topBbox={[62, 290, 718, 126]}
    topLabel="CNBC"
    bottomCaptureId="claude_photo"
    bottomBbox={[60, 1053, 630, 354.5]}
    bottomLabel="Anthropic"
  />
);

const FullBleedTest: React.FC = () => (
  <FullBleedSlide captureId="claude_photo" crop={[8.5, 578.8, 732.9, 1302.9]} bbox={[60, 1053, 630, 354.5]} move="pan-left" />
);

const StatTest: React.FC = () => (
  <StatCalloutSlide
    value={151}
    suffix="million"
    label="exchanges with Claude in three months"
    sourceLabel="Anthropic"
    backgroundCaptureId="claude_photo"
  />
);

const QuoteTest: React.FC = () => (
  <QuoteSlide
    quote="Synthetic layout sample: clear typography keeps the evidence readable on a small screen."
    attribution="Synthetic QA fixture — not a real quotation"
    backgroundCaptureId="claude_photo"
  />
);

const OutroTest: React.FC = () => (
  <OutroSlide
    channelName="2moroBrief"
    tagline="Verified news. Real accountability."
    subTagline="Stay ahead of tomorrow."
  />
);

const CaptionTest: React.FC = () => (
  <AbsoluteFill style={{background: "linear-gradient(150deg, #102538, #070b15)", color: "white"}}>
    <div style={{position: "absolute", top: 220, left: 64, fontSize: 44, fontFamily: "Segoe UI"}}>SYNTHETIC CAPTION QA</div>
    <div style={{position: "absolute", top: 340, left: 64, right: 164, fontSize: 30, color: "#a2b8c9"}}>Word emphasis / phrase fallback / exclusive cue boundaries</div>
    <Captions captions={[
      {text: "Build with verified evidence.", startFrame: 0, endFrame: 90, timing: "aligned", words: [
        {text: "Build", startFrame: 0, endFrame: 20},
        {text: "with", startFrame: 20, endFrame: 35},
        {text: "verified", startFrame: 35, endFrame: 60},
        {text: "evidence.", startFrame: 60, endFrame: 90},
      ]},
      {text: "Phrase captions remain readable without word timing.", startFrame: 90, endFrame: 180},
    ]} />
  </AbsoluteFill>
);

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <MainComposition />
      <Composition id="GraphicsPreview" component={GraphicsPreview} durationInFrames={360} fps={30} width={1080} height={1920} />
      <Composition id="OrbitBackgroundMaster" component={Backdrop} durationInFrames={1950} fps={30} width={1080} height={1920} />
      <Composition id="OrbitBackgroundPreview" component={Backdrop} durationInFrames={360} fps={30} width={1080} height={1920} />
      <Composition id="OrbitLayoutPreview" component={() => <><Backdrop /><SharedBackdropContext.Provider value={true}><Series><Series.Sequence durationInFrames={180}><QuoteTest /></Series.Sequence><Series.Sequence durationInFrames={180}><QuoteTest /></Series.Sequence></Series></SharedBackdropContext.Provider></>} durationInFrames={360} fps={30} width={1080} height={1920} />
      <Composition id="CaptionTest" component={CaptionTest} durationInFrames={180} fps={30} width={1080} height={1920} />
      <Composition
        id="EvidenceCardTest"
        component={EvidenceCardTest}
        durationInFrames={180}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition id="SplitTest" component={SplitTest} durationInFrames={150} fps={30} width={1080} height={1920} />
      <Composition
        id="FullBleedTest"
        component={FullBleedTest}
        durationInFrames={150}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="StatTest"
        component={StatTest}
        durationInFrames={150}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="QuoteTest"
        component={QuoteTest}
        durationInFrames={150}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="OutroTest"
        component={OutroTest}
        durationInFrames={105}
        fps={30}
        width={1080}
        height={1920}
      />
    </>
  );
};

