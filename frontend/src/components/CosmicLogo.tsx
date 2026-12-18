import React from "react";

function unwrapAngle(prev: number, next: number): number {
  let d = (next - prev) % 360;
  if (d > 180) d -= 360;
  if (d < -180) d += 360;
  return prev + d;
}

export function CosmicLogo({
  size = 34,
  follow = true,
  className = "",
}: {
  size?: number;
  follow?: boolean;
  className?: string;
}) {
  const svgRef = React.useRef<SVGSVGElement | null>(null);
  const arrowRef = React.useRef<SVGGElement | null>(null);

  React.useEffect(() => {
    if (!follow) return;
    const reduced =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) return;

    let raf = 0;
    let deg = -45;
    let px = 0;
    let py = 0;

    const apply = () => {
      raf = 0;
      const el = svgRef.current;
      const g = arrowRef.current;
      if (!el || !g) return;
      const r = el.getBoundingClientRect();
      const cx = r.left + r.width / 2;
      const cy = r.top + r.height / 2;
      if (Math.hypot(px - cx, py - cy) < r.width * 0.3) return;
      deg = unwrapAngle(deg, (Math.atan2(py - cy, px - cx) * 180) / Math.PI);
      g.style.transform = `rotate(${deg.toFixed(1)}deg)`;
    };

    const move = (e: PointerEvent) => {
      px = e.clientX;
      py = e.clientY;
      if (!raf) raf = requestAnimationFrame(apply);
    };

    window.addEventListener("pointermove", move, { passive: true });
    return () => {
      window.removeEventListener("pointermove", move);
      cancelAnimationFrame(raf);
    };
  }, [follow]);

  return (
    <svg
      ref={svgRef}
      width={size}
      height={size}
      viewBox="0 0 100 100"
      fill="none"
      className={className}
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="nvm-logo-grad" x1="0" y1="0" x2="100" y2="100" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#a688ff" />
          <stop offset="100%" stopColor="#ff4fd2" />
        </linearGradient>
      </defs>
      <circle cx="50" cy="50" r="36" stroke="url(#nvm-logo-grad)" strokeWidth="7.5" />
      <circle cx="50" cy="50" r="19" stroke="currentColor" strokeOpacity="0.45" strokeWidth="3.5" strokeDasharray="6 6" />
      <circle cx="50" cy="50" r="6" fill="#ff4fd2" />
      <g
        ref={arrowRef}
        style={{
          transformOrigin: "50px 50px",
          transform: "rotate(-45deg)",
          transition: "transform 0.45s cubic-bezier(0.2, 0.8, 0.2, 1)",
        }}
      >
        <path d="M58 50H94" stroke="#7cd3ff" strokeWidth="6.5" strokeLinecap="round" />
        <path d="M82 39L95 50L82 61" stroke="#7cd3ff" strokeWidth="6.5" strokeLinecap="round" strokeLinejoin="round" />
      </g>
    </svg>
  );
}
