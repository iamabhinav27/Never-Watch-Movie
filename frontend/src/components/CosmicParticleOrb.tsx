import React from "react";

function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function fibSphere(n: number, seed: number): Float32Array {
  const rnd = mulberry32(seed);
  const out = new Float32Array(n * 5);
  const golden = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < n; i++) {
    const y = 1 - ((i + 0.5) / n) * 2;
    const r = Math.sqrt(1 - y * y);
    const th = golden * i + (rnd() - 0.5) * 0.35;
    out[i * 5] = Math.cos(th) * r;
    out[i * 5 + 1] = y;
    out[i * 5 + 2] = Math.sin(th) * r;
    const j = rnd();
    out[i * 5 + 3] = 1 + j * j * j * 0.16 - 0.015;
    out[i * 5 + 4] = rnd();
  }
  return out;
}

const smooth = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

export function CosmicParticleOrb({
  size = 360,
  seed = 1977,
  className = "",
}: {
  size?: number;
  seed?: number;
  className?: string;
}) {
  const canvasRef = React.useRef<HTMLCanvasElement | null>(null);

  React.useEffect(() => {
    const cv = canvasRef.current;
    const ctx = cv?.getContext("2d");
    if (!cv || !ctx) return;

    const reduced =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    const pts = fibSphere(1400, seed);
    let yaw = 0.4;
    let pitch = 0.18;
    let vy = 0.0038;
    let dragging = false;
    let lastX = 0;
    let lastY = 0;
    let ptrX = -9999;
    let ptrY = -9999;
    let ptrOn = false;
    let ripple = 0;
    let visible = true;
    let raf = 0;

    const dpr = Math.min(2, window.devicePixelRatio || 1);
    cv.width = size * dpr;
    cv.height = size * dpr;

    const palette = [
      "rgba(124, 211, 255, 0.92)",
      "rgba(166, 136, 255, 0.90)",
      "rgba(255, 79, 210, 0.88)",
      "rgba(143, 91, 255, 0.65)",
      "rgba(200, 205, 242, 0.35)",
    ];

    const render = () => {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, size, size);

      const cx = size / 2;
      const cy = size / 2;
      const R = size * 0.41;

      const glow = ctx.createRadialGradient(cx, cy, R * 0.15, cx, cy, R * 1.18);
      glow.addColorStop(0, "rgba(123, 77, 255, 0.22)");
      glow.addColorStop(0.55, "rgba(255, 79, 210, 0.08)");
      glow.addColorStop(1, "rgba(6, 7, 24, 0)");
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, size, size);

      if (!dragging && !reduced) {
        yaw += vy;
      }
      if (ripple > 0) ripple = Math.max(0, ripple - 0.03);

      const cyaw = Math.cos(yaw);
      const syaw = Math.sin(yaw);
      const cp = Math.cos(pitch);
      const sp = Math.sin(pitch);

      for (let i = 0; i < pts.length; i += 5) {
        const x0 = pts[i];
        const y0 = pts[i + 1];
        const z0 = pts[i + 2];
        const jr = pts[i + 3];
        const thr = pts[i + 4];

        const x1 = x0 * cyaw + z0 * syaw;
        const z1 = -x0 * syaw + z0 * cyaw;
        const y2 = y0 * cp - z1 * sp;
        const z2 = y0 * sp + z1 * cp;

        if (z2 < -0.25) continue;
        const lit = x1 * 0.5 - y2 * 0.72 + z2 * 0.48;
        const density = 0.25 + 0.75 * smooth(-0.65, 0.75, lit);
        if (thr > density) continue;

        let sx = cx + x1 * R * jr;
        let sy = cy + y2 * R * jr;

        if (ptrOn) {
          const dx = sx - ptrX;
          const dy = sy - ptrY;
          const dist = Math.hypot(dx, dy) || 1;
          if (dist < 54) {
            const push = ((54 - dist) / 54) * 14;
            sx += (dx / dist) * push;
            sy += (dy / dist) * push;
          }
        }

        if (ripple > 0) {
          const wave = Math.sin(y2 * 8 + ripple * 12) * ripple * 6;
          sx += x1 * wave;
          sy += y2 * wave;
        }

        const pIdx =
          lit > 0.45 ? 2 : lit > 0.15 ? 0 : lit > -0.15 ? 1 : lit > -0.4 ? 3 : 4;
        ctx.fillStyle = palette[pIdx];
        const dotR = z2 > 0.3 ? 1.85 : 1.25;
        ctx.beginPath();
        ctx.arc(sx, sy, dotR, 0, Math.PI * 2);
        ctx.fill();
      }
    };

    const loop = () => {
      render();
      if (!reduced && visible) raf = requestAnimationFrame(loop);
    };

    const onDown = (e: PointerEvent) => {
      dragging = true;
      lastX = e.clientX;
      lastY = e.clientY;
      ripple = 1;
    };
    const onMove = (e: PointerEvent) => {
      const rect = cv.getBoundingClientRect();
      ptrX = e.clientX - rect.left;
      ptrY = e.clientY - rect.top;
      ptrOn = true;
      if (dragging) {
        yaw += (e.clientX - lastX) * 0.01;
        pitch += (e.clientY - lastY) * 0.01;
        lastX = e.clientX;
        lastY = e.clientY;
      }
    };
    const onUp = () => {
      dragging = false;
    };
    const onLeave = () => {
      dragging = false;
      ptrOn = false;
    };

    cv.addEventListener("pointerdown", onDown);
    cv.addEventListener("pointermove", onMove, { passive: true });
    window.addEventListener("pointerup", onUp);
    cv.addEventListener("pointerleave", onLeave);

    const io =
      typeof IntersectionObserver === "function"
        ? new IntersectionObserver((entries) => {
            visible = entries.some((e) => e.isIntersecting);
            if (visible && !reduced) {
              cancelAnimationFrame(raf);
              raf = requestAnimationFrame(loop);
            } else {
              cancelAnimationFrame(raf);
            }
          })
        : null;
    io?.observe(cv);

    render();
    if (!reduced) raf = requestAnimationFrame(loop);

    return () => {
      cancelAnimationFrame(raf);
      io?.disconnect();
      cv.removeEventListener("pointerdown", onDown);
      cv.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      cv.removeEventListener("pointerleave", onLeave);
    };
  }, [size, seed]);

  return (
    <canvas
      ref={canvasRef}
      style={{ width: size, height: size, maxWidth: "100%", cursor: "grab" }}
      className={className}
      aria-label="Interactive cosmic movie universe particle sphere"
    />
  );
}
