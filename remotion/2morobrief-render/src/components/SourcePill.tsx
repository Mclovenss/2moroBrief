import { useEnter, ACCENT } from "../motion";

type SourcePillProps = {
  label: string;
  delay?: number; // frames before it enters, for staggering after the main element
  style?: React.CSSProperties;
};

// Attribution, not a verification badge. Long names wrap rather than clipping.
export const SourcePill: React.FC<SourcePillProps> = ({ label, delay = 0, style }) => {
  const enter = useEnter(delay);
  return (
    <div
      style={{
        opacity: 1,
        transform: `translateY(${14 * (1 - enter)}px)`,
        display: "inline-flex",
        alignItems: "center",
        gap: 10,
        padding: "8px 22px",
        borderRadius: 999,
        backgroundColor: "rgba(16, 24, 38, 0.85)",
        backdropFilter: "blur(12px)",
        border: "1px solid rgba(94, 234, 212, 0.28)",
        boxShadow: "0 6px 20px rgba(0,0,0,0.4), 0 0 14px rgba(94, 234, 212, 0.12)",
        color: "rgba(255, 255, 255, 0.95)",
        fontSize: 26,
        fontWeight: 700,
        fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, sans-serif",
        letterSpacing: 0.5,
        lineHeight: 1.2,
        maxWidth: "100%",
        minWidth: 0,
        whiteSpace: "normal",
        overflowWrap: "anywhere",
        ...style,
      }}
    >
      <span
        style={{
          width: 8,
          height: 8,
          borderRadius: "50%",
          backgroundColor: ACCENT,
          boxShadow: `0 0 10px ${ACCENT}`,
          flexShrink: 0,
        }}
      />
      <span>{label}</span>
    </div>
  );
};
