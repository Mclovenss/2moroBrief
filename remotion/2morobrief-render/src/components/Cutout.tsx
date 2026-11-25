import {createContext} from 'react';
import {Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {cutoutMotion} from '../cutoutMotion';

export const CutoutLayoutContext = createContext(false);
export const CutoutAnchorContext = createContext<{active: boolean; slot?: string; start?: number; duration?: number}>({active: false});
export type CutoutPlan = {src: string; paperSrc?: string; artRect?: [number, number, number, number];
  subject: string; start: number; duration: number;
  placement?: {x: number; y: number; width?: number; height?: number; slot?: string}};

// Documentary collage cutout: geometric dark reticle matte behind a scissor-cut
// newsprint silhouette, dual diagonal corner masking-tape strips, stop-motion
// slap-down shadow, and bold stamped editorial figure label.
export const Cutout: React.FC<{plan: CutoutPlan}> = ({plan}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const local = frame - Math.round(plan.start * fps);
  const end = Math.round(plan.duration * fps);
  const pop = spring({frame: Math.max(0, local), fps, config: {damping: 20, stiffness: 130}});
  const direction = (plan.placement?.x ?? 56) < 302 ? -1 : 1;
  const settle = interpolate(local / fps, [0, .5], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const exit = interpolate(local, [end - 8, end], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const opacity = interpolate(local, [0, 6, end - 8, end], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const backingId = `cardboard-${plan.src.replace(/[^a-zA-Z0-9]/g, '-')}`;
  if (local < 0 || local >= end) return null;
  if (plan.paperSrc && plan.artRect) {
    const width = plan.placement?.width ?? 368;
    const height = plan.placement?.height ?? 400;
    const isLeft = plan.placement?.slot === 'left';
    const motion = cutoutMotion(local, end, fps, isLeft ? -1 : 1);
    const [x, y, w, h] = plan.artRect;
    const matteSize = Math.round(Math.min(width, height) * 0.74);
    const matteLeft = Math.round((width - matteSize) / 2);
    const matteTop = Math.round((height - matteSize) / 2);
    const tapeTop = Math.max(4, Math.round(y - 6));
    const tapeTilt = isLeft ? -7 : 6;
    const labelBottom = Math.max(6, Math.round(height - (y + h) - 20));
    const mattePop = spring({frame: Math.max(0, local), fps, config: {damping: 18, stiffness: 160}});
    return <div style={{position: 'absolute', left: plan.placement?.x ?? 56, top: plan.placement?.y ?? 72,
      width, height, overflow: 'hidden', pointerEvents: 'none', opacity: motion.opacity, zIndex: 35}}>
      {/* Geometric dark dossier matte circle + hairline reticle ring (3-tier depth) */}
      <div style={{
        position: 'absolute',
        left: matteLeft,
        top: matteTop,
        width: matteSize,
        height: matteSize,
        borderRadius: '50%',
        background: 'radial-gradient(circle, rgba(15, 23, 42, 0.72) 0%, rgba(15, 23, 42, 0.42) 68%, rgba(15, 23, 42, 0.0) 100%)',
        border: '1.5px dashed rgba(246, 241, 229, 0.24)',
        boxShadow: 'inset 0 0 0 12px rgba(56, 189, 248, 0.04)',
        transform: `scale(${0.84 + 0.16 * mattePop})`,
      }} />
      <div style={{position: 'absolute', inset: 0, transformOrigin: '50% 60%',
        transform: `translate(${motion.x}px, ${motion.y}px) rotate(${motion.rotate}deg) scale(${motion.scale})`}}>
        <Img src={staticFile(plan.paperSrc)} style={{position: 'absolute', inset: 0, width, height,
          filter: `drop-shadow(0 ${motion.shadowY}px ${motion.shadowBlur}px rgba(2,6,16,.72))`}} />
        <Img src={staticFile(plan.src)} style={{position: 'absolute', left: x, top: y, width: w, height: h}} />
        {/* Centered angled masking-tape pin sitting cleanly atop irregular cutout silhouettes */}
        <div style={{
          position: 'absolute',
          top: tapeTop,
          left: Math.round(x + w / 2 - 42),
          width: 84,
          height: 20,
          background: 'linear-gradient(90deg, rgba(240,228,194,0.82), rgba(248,240,214,0.90), rgba(235,222,186,0.80))',
          borderTop: '1px solid rgba(255,255,255,0.48)',
          borderBottom: '1px solid rgba(155,140,108,0.48)',
          boxShadow: '0 2px 5px rgba(0,0,0,0.34)',
          transform: `rotate(${tapeTilt}deg)`,
        }} />
        {/* Stamped newspaper figure caption strip */}
        {plan.subject && (
          <div style={{
            position: 'absolute',
            bottom: labelBottom,
            left: 12,
            right: 12,
            display: 'flex',
            justifyContent: 'center',
          }}>
            <div style={{
              padding: '4px 14px',
              backgroundColor: '#111827',
              color: '#f6f1e5',
              border: '2px solid #f6f1e5',
              boxShadow: '2px 4px 10px rgba(0,0,0,0.62)',
              fontFamily: "'Consolas', 'Courier New', monospace",
              fontSize: 20,
              fontWeight: 800,
              letterSpacing: 1.0,
              textTransform: 'uppercase',
              transform: `rotate(${isLeft ? 1.1 : -1.1}deg)`,
              maxWidth: width - 24,
              whiteSpace: 'nowrap',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
            }}>
              {plan.subject}
            </div>
          </div>
        )}
      </div>
    </div>;
  }
  // Existing saved single-layer renderer props keep their original treatment.
  return <div style={{position: 'absolute', left: plan.placement?.x ?? 56, top: plan.placement?.y ?? 72, width: 368, height: 400,
    display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', opacity, pointerEvents: 'none', overflow: 'hidden'}}>
    <svg width="0" height="0" style={{position: 'absolute'}} aria-hidden="true">
      <defs>
        <filter id={backingId} x="-15%" y="-15%" width="130%" height="130%" colorInterpolationFilters="sRGB">
          <feComponentTransfer in="SourceAlpha" result="solidAlpha"><feFuncA type="discrete" tableValues="0 1" /></feComponentTransfer>
          <feMorphology in="solidAlpha" operator="dilate" radius="8" result="outline" />
          <feFlood floodColor="#f6f1e5" result="paper" />
          <feComposite in="paper" in2="outline" operator="in" result="backing" />
          <feOffset in="outline" dx="1" dy="3" result="edgeMask" />
          <feFlood floodColor="#c6bba6" result="edgeColor" />
          <feComposite in="edgeColor" in2="edgeMask" operator="in" result="edge" />
          <feMerge><feMergeNode in="edge" /><feMergeNode in="backing" /><feMergeNode in="SourceGraphic" /></feMerge>
          <feDropShadow dx="0" dy="7" stdDeviation="5" floodColor="#020610" floodOpacity="0.6" />
        </filter>
      </defs>
    </svg>
    <div style={{position: 'relative', width: 368, height: 368, flexShrink: 0}}>
      <Img src={staticFile(plan.src)} style={{position: 'relative', margin: 16, width: 336, height: 336, objectFit: 'contain',
        transformOrigin: '50% 65%',
        transform: `translate(${direction * 10 * settle}px, ${8 * settle + 4 * exit}px) rotate(${direction * 3 * settle}deg) scale(${.92 + .08 * pop - .025 * exit})`,
        filter: `url(#${backingId})`}} />
    </div>
  </div>;
};
