// Static SVG fallback rendered when WebGL is unavailable or reduced-motion is on.
// Amber + emerald color scheme to match the 3D scene.

const pts: Array<[number, number]> = [
  [50,8],[34,12],[65,14],[22,22],[48,22],[77,25],[12,36],[32,34],[55,33],
  [88,39],[20,48],[43,45],[69,46],[8,57],[31,58],[54,58],[80,60],[20,72],
  [43,72],[64,71],[88,74],[33,86],[52,87],[71,84],[41,28],[60,20],[28,43],
  [73,35],[18,62],[61,65],[38,52],[82,52],[50,96],[5,44],[94,49],
];

const edges = pts.flatMap(([x1, y1], i) =>
  pts.slice(i + 1)
    .filter(([x2, y2]) => Math.hypot(x2 - x1, y2 - y1) < 27)
    .map(([x2, y2], j) => (
      <line
        key={`${i}-${j}`}
        x1={`${x1}%`} y1={`${y1}%`}
        x2={`${x2}%`} y2={`${y2}%`}
        stroke="#10b981"
        strokeOpacity={0.35}
        strokeWidth={0.4}
      />
    )),
);

export function HeroFallback(): React.JSX.Element {
  return (
    <div className="hero-orb" aria-hidden="true">
      <svg viewBox="0 0 100 100" preserveAspectRatio="none">
        {edges}
        {pts.map(([x, y], i) => (
          <circle key={i} cx={`${x}%`} cy={`${y}%`} r="0.9" fill="#f59e0b" />
        ))}
      </svg>
      <div className="orb-core" />
    </div>
  );
}
