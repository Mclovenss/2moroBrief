import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

const ACCENT_CYAN = "#38bdf8";
const ACCENT_TEAL = "#5eead4";
const BRAND_GOLD = "#fbbf24";
const GOLD_DARK = "#d97706";

interface GlassmorphicOutroProps {
  channelName?: string;
  tagline?: string;
  subTagline?: string;
}

export const GlassmorphicOutro: React.FC<GlassmorphicOutroProps> = ({
  channelName = "2moroBrief",
  tagline = "Unexplained files. Frontier tech.",
  subTagline = "Stay ahead of tomorrow.",
}) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const landscape = width > height;
  const layoutScale = landscape ? 0.82 : 1;

  // 1. Overall Card Entrance (Spring physics from frame 0 to 18)
  // 1. Overall Card Entrance (Spring physics from frame 0 to 12)
  const cardSpring = spring({
    frame,
    fps,
    config: { damping: 14, mass: 0.8, stiffness: 120 },
  });
  const cardScale = interpolate(cardSpring, [0, 1], [0.88, 1]);
  const cardOpacity = interpolate(cardSpring, [0, 0.3], [0, 1], {
    extrapolateRight: "clamp",
  });

  // Heart CTA alignment: reference/outro_narration_alignment.json (30 fps).
  // 2. LIKE Button Interaction Timing
  // Spoken: "Like," (frames 10-15). Peak tap at frame 14.
  const likeTapProgress = interpolate(frame, [11, 14, 17], [0, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const isLiked = frame >= 14;
  const likeScale = 1 - likeTapProgress * 0.12;

  // Like click flash and particle burst
  const likeBurstFrame = Math.max(0, frame - 14);
  const likeFlashOpacity = interpolate(likeBurstFrame, [0, 3, 12], [0.8, 0.5, 0], {
    extrapolateRight: "clamp",
  });
  const likeSpring = spring({
    frame: likeBurstFrame,
    fps,
    config: { damping: 10, mass: 0.5, stiffness: 140 },
  });
  const thumbsRotation = isLiked ? interpolate(likeSpring, [0, 1], [0, -8]) : 0;
  const thumbsScale = isLiked ? interpolate(likeSpring, [0, 1], [1, 1.1]) : 1;

  // 3. SUBSCRIBE Button Interaction Timing
  // Spoken: "subscribe," (frames 18-35). Tap at frame 27 within the measured Heart word.
  const subTapProgress = interpolate(frame, [24, 27, 30], [0, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const isSubscribed = frame >= 28;
  const subScale = 1 - subTapProgress * 0.08;

  // Subscribe flash
  const subBurstFrame = Math.max(0, frame - 28);
  const subFlashOpacity = interpolate(subBurstFrame, [0, 3, 14], [0.8, 0.4, 0], {
    extrapolateRight: "clamp",
  });

  // 4. Notification Bell Animation
  // Bell pops up as subscribed completes (frame 29) and wiggles through "and stay ahead of tomorrow"
  const bellFrame = Math.max(0, frame - 29);
  const bellSpring = spring({
    frame: bellFrame,
    fps,
    config: { damping: 9, mass: 0.45, stiffness: 150 },
  });

  // Bell rotation: Chime 1 upon subscribe click (frames 29-41), Chime 2 during "and stay ahead of tomorrow" (frames 42-74)
  let bellRotation = 0;
  if (frame >= 29 && frame < 41) {
    const f = frame - 29;
    bellRotation = Math.sin(f * 1.5) * Math.exp(-f * 0.1) * 26;
  } else if (frame >= 42 && frame < 74) {
    const f = frame - 42;
    bellRotation = Math.sin(f * 1.4) * Math.exp(-f * 0.04) * 22;
  }

  // Bell acoustic soundwaves:
  // Wave 1 & 2: Subscribe tap chime (frames 30-43)
  const chime1 = Math.max(0, frame - 29);
  const bellWaveScale1 = interpolate(chime1, [2, 16], [0.7, 1.8], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const bellWaveOpacity1 = interpolate(chime1, [2, 6, 16], [0, 0.85, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  const bellWaveScale2 = interpolate(chime1, [7, 22], [0.7, 1.9], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const bellWaveOpacity2 = interpolate(chime1, [7, 12, 22], [0, 0.75, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  // Wave 3 & 4: "Stay ahead of tomorrow" narration chime (frames 42-74)
  const chime2 = Math.max(0, frame - 42);
  const bellWaveScale3 = interpolate(chime2, [1, 16], [0.7, 1.85], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const bellWaveOpacity3 = interpolate(chime2, [1, 6, 16], [0, 0.85, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  const bellWaveScale4 = interpolate(chime2, [12, 28], [0.7, 2.0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const bellWaveOpacity4 = interpolate(chime2, [12, 18, 28], [0, 0.8, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  // 5. Precise Cursor Coordinates
  // Enters early (frame 2), glides to LIKE (frame 13), taps (14), glides to SUBSCRIBE (arrives 25), taps (27), exits quickly by frame 39.
  const cursorOpacity = interpolate(
    frame,
    [2, 7, 33, 39],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  let cursorX = 720;
  let cursorY = 1350;
  let cursorClickScale = 1;

  if (frame < 13) {
    const t = interpolate(frame, [2, 13], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    cursorX = interpolate(t, [0, 1], [720, 328]);
    cursorY = interpolate(t, [0, 1], [1350, 965]);
  } else if (frame >= 13 && frame <= 18) {
    cursorX = 328;
    cursorY = 965;
    cursorClickScale = 1 - likeTapProgress * 0.28;
  } else if (frame > 18 && frame < 25) {
    const t = interpolate(frame, [18, 25], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    cursorX = interpolate(t, [0, 1], [328, 540]);
    cursorY = interpolate(t, [0, 1], [965, 1083]);
  } else if (frame >= 25 && frame <= 29) {
    cursorX = 540;
    cursorY = 1083;
    cursorClickScale = 1 - subTapProgress * 0.28;
  } else {
    const t = interpolate(frame, [29, 39], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    cursorX = interpolate(t, [0, 1], [540, 680]);
    cursorY = interpolate(t, [0, 1], [1083, 1250]);
  }

  // 6. Tagline Audio Synchronization
  // "and stay ahead of tomorrow." is spoken across frames 42 to 74
  const taglineGlowProgress = interpolate(frame, [42, 48, 74, 83], [0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // 7. Ambient Border Shimmer
  const shimmerTranslate = interpolate(frame, [0, 100], [-120, 220]);

  return (
    <AbsoluteFill
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        fontFamily: "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif",
        overflow: "hidden",
        pointerEvents: "none",
      }}
    >
      {/* Background Soft Glow Aura */}
      <div
        style={{
          position: "absolute",
          width: 860,
          height: 860,
          borderRadius: "50%",
          background: "radial-gradient(circle, rgba(56, 189, 248, 0.16) 0%, rgba(94, 234, 212, 0.08) 50%, transparent 70%)",
          filter: "blur(64px)",
          transform: `scale(${cardScale * layoutScale})`,
          opacity: cardOpacity,
        }}
      />

      {/* Main Glassmorphic Card Container */}
      <div
        style={{
          position: "relative",
          width: 920,
          borderRadius: 36,
          padding: "52px 48px 54px",
          background: "rgba(255, 255, 255, 0.03)",
          backdropFilter: "blur(3px)",
          WebkitBackdropFilter: "blur(3px)",
          border: "1.5px solid rgba(94, 234, 212, 0.35)",
          boxShadow:
            "0 16px 48px rgba(0, 0, 0, 0.3), 0 0 30px rgba(56, 189, 248, 0.2), inset 0 1px 1px rgba(255, 255, 255, 0.25)",
          transform: `scale(${cardScale * layoutScale})`,
          opacity: cardOpacity,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          textAlign: "center",
          overflow: "hidden",
        }}
      >
        {/* Top Border Accent Line */}
        <div
          style={{
            position: "absolute",
            top: 0,
            left: 36,
            right: 36,
            height: 3.5,
            background:
              "linear-gradient(90deg, transparent, #38bdf8, #5eead4, transparent)",
            opacity: 0.85,
          }}
        />

        {/* Brand Header */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 20,
            marginBottom: 24,
          }}
        >
          {/* Glowing Emblem */}
          <div
            style={{
              width: 76,
              height: 76,
              borderRadius: "50%",
              background: "linear-gradient(135deg, #0f172a, #1e293b)",
              border: `2px solid ${ACCENT_CYAN}`,
              boxShadow: `0 0 24px rgba(56, 189, 248, 0.45)`,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            {/* Minimalist Globe / Orbit SVG */}
            <svg
              width="44"
              height="44"
              viewBox="0 0 24 24"
              fill="none"
              stroke={ACCENT_TEAL}
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <circle cx="12" cy="12" r="10" stroke="#38bdf8" />
              <line x1="2" y1="12" x2="22" y2="12" stroke="#5eead4" strokeDasharray="1 1" />
              <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
            </svg>
          </div>

            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <span
                style={{
                  fontSize: 44,
                  fontWeight: 900,
                  letterSpacing: "0.5px",
                  color: "#ffffff",
                  lineHeight: 1.1,
                }}
              >
                {channelName}
              </span>
              {/* Verified Blue / Cyan Shield Badge */}
              <svg
                width="30"
                height="30"
                viewBox="0 0 24 24"
                fill={ACCENT_CYAN}
                style={{ filter: "drop-shadow(0 0 8px rgba(56, 189, 248, 0.6))" }}
              >
                <path d="M12 1L3 5v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V5l-9-4zm-2 16l-4-4 1.41-1.41L10 14.17l6.59-6.59L18 9l-8 8z" />
              </svg>
            </div>
        </div>

        {/* Channel Value Proposition / Taglines */}
        <div
          style={{
            maxWidth: 780,
            marginBottom: 44,
          }}
        >
          <div
            style={{
              fontSize: 32,
              fontWeight: 700,
              lineHeight: 1.35,
              color: "#f8fafc",
            }}
          >
            <span>{tagline} </span>
            <span
              style={{
                color: taglineGlowProgress > 0 ? "#ffffff" : ACCENT_TEAL,
                display: "inline-block",
                transform: `scale(${1 + taglineGlowProgress * 0.04})`,
                transformOrigin: "center center",
                textShadow:
                  taglineGlowProgress > 0
                    ? `0 0 16px ${ACCENT_CYAN}, 0 0 32px ${ACCENT_TEAL}`
                    : "none",
                fontWeight: taglineGlowProgress > 0 ? 800 : 700,
              }}
            >
              {subTagline}
            </span>
          </div>
        </div>

        {/* Interactive Action Row: LIKE & SHARE */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: 24,
            width: "100%",
            marginBottom: 28,
          }}
        >
          {/* LIKE BUTTON */}
          <div
            style={{
              position: "relative",
              flex: 1,
              height: 84,
              borderRadius: 42,
              background: isLiked
                ? "linear-gradient(135deg, rgba(14, 165, 233, 0.32) 0%, rgba(6, 182, 212, 0.48) 100%)"
                : "rgba(255, 255, 255, 0.08)",
              border: isLiked
                ? `2px solid ${ACCENT_CYAN}`
                : "1.5px solid rgba(255, 255, 255, 0.18)",
              boxShadow: isLiked
                ? "0 0 30px rgba(56, 189, 248, 0.4), inset 0 0 14px rgba(56, 189, 248, 0.25)"
                : "0 8px 24px rgba(0, 0, 0, 0.25)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              gap: 16,
              transform: `scale(${likeScale})`,
              overflow: "hidden",
            }}
          >
            {/* Click Soft Radial Flash */}
            {likeFlashOpacity > 0 && (
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  background:
                    "radial-gradient(circle, rgba(56, 189, 248, 0.8) 0%, transparent 75%)",
                  opacity: likeFlashOpacity,
                  pointerEvents: "none",
                }}
              />
            )}

            {/* Thumbs Up SVG */}
            <svg
              width="36"
              height="36"
              viewBox="0 0 24 24"
              fill={isLiked ? ACCENT_CYAN : "none"}
              stroke={isLiked ? ACCENT_CYAN : "#ffffff"}
              strokeWidth="2.2"
              strokeLinecap="round"
              strokeLinejoin="round"
              style={{
                filter: isLiked
                  ? "drop-shadow(0 0 10px rgba(56, 189, 248, 0.75))"
                  : "none",
                transform: `rotate(${thumbsRotation}deg) scale(${thumbsScale})`,
              }}
            >
              <path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3" />
            </svg>

            <span
              style={{
                fontSize: 26,
                fontWeight: 800,
                letterSpacing: "1.5px",
                color: isLiked ? "#ffffff" : "#f1f5f9",
                textShadow: isLiked
                  ? "0 0 14px rgba(56, 189, 248, 0.7)"
                  : "none",
              }}
            >
              {isLiked ? "LIKED!" : "LIKE"}
            </span>
          </div>

          {/* SHARE / SUPPORT PILL */}
          <div
            style={{
              flex: 1,
              height: 84,
              borderRadius: 42,
              background: "rgba(255, 255, 255, 0.08)",
              border: "1.5px solid rgba(255, 255, 255, 0.18)",
              boxShadow: "0 8px 24px rgba(0, 0, 0, 0.25)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              gap: 16,
            }}
          >
            {/* Share Arrow SVG */}
            <svg
              width="32"
              height="32"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#ffffff"
              strokeWidth="2.2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <circle cx="18" cy="5" r="3" />
              <circle cx="6" cy="12" r="3" />
              <circle cx="18" cy="19" r="3" />
              <line x1="8.59" y1="13.51" x2="15.42" y2="17.49" />
              <line x1="15.41" y1="6.51" x2="8.59" y2="10.49" />
            </svg>
            <span
              style={{
                fontSize: 26,
                fontWeight: 800,
                letterSpacing: "1.5px",
                color: "#f1f5f9",
              }}
            >
              SHARE
            </span>
          </div>
        </div>

        {/* HERO SUBSCRIBE BUTTON (Wide, High-Impact CTA) */}
        <div
          style={{
            position: "relative",
            width: "100%",
            height: 96,
            borderRadius: 48,
            background: isSubscribed
              ? "linear-gradient(135deg, rgba(30, 41, 59, 0.95) 0%, rgba(15, 23, 42, 0.98) 100%)"
              : "linear-gradient(135deg, #ef4444 0%, #dc2626 50%, #b91c1c 100%)",
            border: isSubscribed
              ? "2px solid rgba(94, 234, 212, 0.4)"
              : "2px solid rgba(255, 255, 255, 0.35)",
            boxShadow: isSubscribed
              ? "0 10px 32px rgba(0, 0, 0, 0.45), 0 0 20px rgba(94, 234, 212, 0.15)"
              : "0 14px 40px rgba(239, 68, 68, 0.55), inset 0 2px 4px rgba(255, 255, 255, 0.35)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: 20,
            transform: `scale(${subScale})`,
            overflow: "hidden",
          }}
        >
          {/* Shimmer Light Beam (Sweeps across while unsubscribed) */}
          {!isSubscribed && (
            <div
              style={{
                position: "absolute",
                top: 0,
                bottom: 0,
                left: `${shimmerTranslate}%`,
                width: "35%",
                background:
                  "linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.35), transparent)",
                transform: "skewX(-25deg)",
                pointerEvents: "none",
              }}
            />
          )}

          {/* Click Soft Radial Flash */}
          {subFlashOpacity > 0 && (
            <div
              style={{
                position: "absolute",
                inset: 0,
                background:
                  "radial-gradient(circle, rgba(255, 255, 255, 0.9) 0%, transparent 80%)",
                opacity: subFlashOpacity,
                pointerEvents: "none",
              }}
            />
          )}

          {/* Subscribed Checkmark */}
          {isSubscribed && (
            <svg
              width="36"
              height="36"
              viewBox="0 0 24 24"
              fill="none"
              stroke={ACCENT_TEAL}
              strokeWidth="3.2"
              strokeLinecap="round"
              strokeLinejoin="round"
              style={{
                filter: `drop-shadow(0 0 8px rgba(94, 234, 212, 0.75))`,
              }}
            >
              <polyline points="20 6 9 17 4 12" />
            </svg>
          )}

          {/* Main Button Text */}
          <span
            style={{
              fontSize: 32,
              fontWeight: 900,
              letterSpacing: "2.5px",
              color: "#ffffff",
              textShadow: isSubscribed
                ? "none"
                : "0 2px 8px rgba(0, 0, 0, 0.4)",
            }}
          >
            {isSubscribed ? "SUBSCRIBED" : "SUBSCRIBE"}
          </span>

          {/* Notification Bell 🔔 (Pops up and rings when subscribed) */}
          {isSubscribed && (
            <div
              style={{
                position: "relative",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                transform: `scale(${bellSpring}) rotate(${bellRotation}deg)`,
                transformOrigin: "top center",
              }}
            >
              {/* Rich Golden Bell SVG with Clapper */}
              <svg
                width="40"
                height="40"
                viewBox="0 0 24 24"
                fill="none"
                style={{
                  filter: "drop-shadow(0 0 12px rgba(251, 191, 36, 0.75))",
                }}
              >
                <defs>
                  <linearGradient id="bellGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#fef08a" />
                    <stop offset="50%" stopColor={BRAND_GOLD} />
                    <stop offset="100%" stopColor={GOLD_DARK} />
                  </linearGradient>
                </defs>
                <path
                  d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"
                  fill="url(#bellGrad)"
                  stroke="#fbbf24"
                  strokeWidth="0.8"
                />
                <circle cx="12" cy="19.5" r="2.2" fill={GOLD_DARK} stroke={BRAND_GOLD} strokeWidth="0.8" />
              </svg>

              {/* Pulsing Acoustic Waves */}
              {bellWaveOpacity1 > 0 && (
                <div
                  style={{
                    position: "absolute",
                    right: -16,
                    top: 2,
                    opacity: bellWaveOpacity1,
                    transform: `scale(${bellWaveScale1})`,
                    transformOrigin: "left center",
                  }}
                >
                  <svg width="14" height="24" viewBox="0 0 10 20" fill="none">
                    <path
                      d="M2 3C6 6.5 6 13.5 2 17"
                      stroke={BRAND_GOLD}
                      strokeWidth="2.5"
                      strokeLinecap="round"
                    />
                  </svg>
                </div>
              )}

              {bellWaveOpacity2 > 0 && (
                <div
                  style={{
                    position: "absolute",
                    right: -24,
                    top: -2,
                    opacity: bellWaveOpacity2,
                    transform: `scale(${bellWaveScale2})`,
                    transformOrigin: "left center",
                  }}
                >
                  <svg width="14" height="28" viewBox="0 0 10 24" fill="none">
                    <path
                      d="M2 2C7 6.5 7 17.5 2 22"
                      stroke={BRAND_GOLD}
                      strokeWidth="2.5"
                      strokeLinecap="round"
                    />
                  </svg>
                </div>
              )}

              {bellWaveOpacity3 > 0 && (
                <div
                  style={{
                    position: "absolute",
                    right: -16,
                    top: 2,
                    opacity: bellWaveOpacity3,
                    transform: `scale(${bellWaveScale3})`,
                    transformOrigin: "left center",
                  }}
                >
                  <svg width="14" height="24" viewBox="0 0 10 20" fill="none">
                    <path
                      d="M2 3C6 6.5 6 13.5 2 17"
                      stroke={BRAND_GOLD}
                      strokeWidth="2.5"
                      strokeLinecap="round"
                    />
                  </svg>
                </div>
              )}

              {bellWaveOpacity4 > 0 && (
                <div
                  style={{
                    position: "absolute",
                    right: -24,
                    top: -2,
                    opacity: bellWaveOpacity4,
                    transform: `scale(${bellWaveScale4})`,
                    transformOrigin: "left center",
                  }}
                >
                  <svg width="14" height="28" viewBox="0 0 10 24" fill="none">
                    <path
                      d="M2 2C7 6.5 7 17.5 2 22"
                      stroke={BRAND_GOLD}
                      strokeWidth="2.5"
                      strokeLinecap="round"
                    />
                  </svg>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Bottom Micro-Copy */}
        <div
          style={{
            marginTop: 26,
            fontSize: 18,
            fontWeight: 600,
            letterSpacing: "1px",
            color: "#94a3b8",
            display: "flex",
            alignItems: "center",
            gap: 10,
          }}
        >
          <span>Tap to subscribe</span>
          <span style={{ color: ACCENT_CYAN }}>●</span>
          <span>New briefs daily</span>
        </div>
      </div>

      {/* Simulated Interactive Tap / Cursor Pointer */}
      <div
        style={{
          position: "absolute",
          left: width / 2 + (cursorX - 540) * layoutScale,
          top: height / 2 + (cursorY - 960) * layoutScale,
          opacity: cursorOpacity,
          transform: `scale(${cursorClickScale * layoutScale})`,
          transformOrigin: "top left",
          pointerEvents: "none",
          zIndex: 50,
          filter: "drop-shadow(0 6px 16px rgba(0, 0, 0, 0.65))",
        }}
      >
        {/* Sleek Minimalist Cursor Pointer SVG */}
        <svg width="48" height="48" viewBox="0 0 24 24" fill="none">
          <path
            d="M3 3l7 18 3-7 7-3L3 3z"
            fill="#ffffff"
            stroke="#0f172a"
            strokeWidth="1.8"
            strokeLinejoin="round"
          />
        </svg>

        {/* Small Touch Pulse Dot */}
        <div
          style={{
            position: "absolute",
            top: -4,
            left: -4,
            width: 14,
            height: 14,
            borderRadius: "50%",
            background: ACCENT_CYAN,
            boxShadow: `0 0 10px ${ACCENT_CYAN}`,
            opacity: likeTapProgress > 0 || subTapProgress > 0 ? 0.95 : 0,
            transform: `scale(${1 + Math.max(likeTapProgress, subTapProgress) * 1.5})`,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
