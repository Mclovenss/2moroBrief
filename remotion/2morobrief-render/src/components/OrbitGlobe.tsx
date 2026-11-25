import {useCurrentFrame, useVideoConfig} from 'remotion';
import land from '../data/land.json';

// Natural Earth 1:110m land, public domain. Decorative orbits, not live tracking.
type Point = [number, number, number];
const rad = Math.PI / 180;
const sphere = (lon: number, lat: number): Point => [Math.cos(lat * rad) * Math.sin(lon * rad), -Math.sin(lat * rad), Math.cos(lat * rad) * Math.cos(lon * rad)];
const coasts = land.features.flatMap(f => f.geometry.coordinates).map(ring => ring.map(p => sphere(p[0], p[1])));
const grid: Point[][] = [];
for (let lat = -60; lat <= 60; lat += 20) grid.push(Array.from({length: 181}, (_, i) => sphere(i * 2, lat)));
for (let lon = 0; lon < 360; lon += 20) grid.push(Array.from({length: 91}, (_, i) => sphere(lon, i * 2 - 90)));
const rotate = ([x, y, z]: Point, a: number): Point => {
  const xx = x * Math.cos(a) + z * Math.sin(a);
  const zz = z * Math.cos(a) - x * Math.sin(a);
  const tilt = 12 * rad;
  return [xx * Math.cos(tilt) - y * Math.sin(tilt), xx * Math.sin(tilt) + y * Math.cos(tilt), zz];
};
const path = (points: Point[], front: boolean) => points.map((p, i) => {
  if ((p[2] >= 0) !== front) return '';
  return `${i === 0 || (points[i - 1][2] >= 0) !== front ? 'M' : 'L'}${p[0].toFixed(4)},${p[1].toFixed(4)}`;
}).join(' ');
const orbitPoint = (angle: number, tilt: number): Point => {
  const x = 1.19 * Math.cos(angle), y = .36 * Math.sin(angle);
  return [x * Math.cos(tilt) - y * Math.sin(tilt), x * Math.sin(tilt) + y * Math.cos(tilt), Math.sin(angle)];
};

export const OrbitGlobe: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const landscape = width > height;
  const seconds = frame / fps;
  const angle = 35 * rad + seconds * Math.PI * 2 / 90;
  const coastPoints = coasts.map(ring => ring.map(p => rotate(p, angle)));
  const gridPoints = grid.map(ring => ring.map(p => rotate(p, angle)));
  const drift = Math.sin(seconds * Math.PI * 2 / 48) * 12;
  return <svg viewBox={landscape ? "0 0 1920 1080" : "0 0 1080 1920"} width="100%" height="100%" style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
    <defs>
      <linearGradient id="globe-ink" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#5eead4"/><stop offset=".55" stopColor="#38bdf8"/><stop offset="1" stopColor="#a78bfa"/></linearGradient>
      <radialGradient id="globe-halo"><stop stopColor="#38bdf8" stopOpacity=".06"/><stop offset=".8" stopColor="#38bdf8" stopOpacity=".07"/><stop offset="1" stopColor="#38bdf8" stopOpacity="0"/></radialGradient>
    </defs>
    <g transform={landscape ? `translate(960 ${540 + drift}) scale(430)` : `translate(540 ${730 + drift}) scale(420)`} fill="none" stroke="url(#globe-ink)" strokeWidth=".0025">
      <circle r="1.16" fill="url(#globe-halo)" stroke="none"/>
      {[false, true].map(front => <g key={String(front)}>
        <path d={gridPoints.map(p => path(p, front)).join(' ')} opacity={front ? .28 : .075}/>
        <path d={coastPoints.map(p => path(p, front)).join(' ')} opacity={front ? .72 : .12} strokeWidth=".0032"/>
      </g>)}
      <circle r="1" opacity=".48" strokeWidth=".003"/>
      {Array.from({length: 9}, (_, i) => -.8 + i * .36).map((tilt, i) => {
        const points = Array.from({length: 181}, (_, n) => orbitPoint(n * Math.PI / 90, tilt));
        const direction = i % 3 === 0 ? -1 : 1;
        const a = direction * seconds * Math.PI * 2 / (12 + i * 1.7) + i * 2.1;
        const trailLength = .55 + (i % 3) * .18;
        return <g key={tilt}>
          <path d={path(points, false)} opacity=".035"/><path d={path(points, true)} opacity=".12"/>
          {/* Only tapered light trails: no satellite body, icon, or head marker. */}
          {Array.from({length: 16}, (_, segment) => {
            const trail = Array.from({length: 5}, (_, n) => orbitPoint(a - direction * trailLength * (1 - (segment + n / 4) / 16), tilt));
            const strength = (segment + 1) / 16;
            return <g key={segment} stroke={i % 3 === 2 ? '#a7a3ed' : '#79e1ed'} strokeWidth={.002 + strength * .003} strokeLinecap="round">
              <path d={path(trail, false)} opacity={strength * .15}/>
              <path d={path(trail, true)} opacity={strength * .72}/>
            </g>;
          })}
        </g>;
      })}
    </g>
  </svg>;
};
