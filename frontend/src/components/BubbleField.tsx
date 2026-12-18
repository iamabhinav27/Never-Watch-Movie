import React from "react";

export const NEBULA_BUBBLE_COLORS = [
  "#1b104b",
  "#4b1fd6",
  "#6f3cff",
  "#8f5bff",
  "#c04dff",
  "#ff4fd2",
  "#3d6bff",
  "#b8a4ff",
  "#7cd3ff",
  "#ff6f91",
];

type Bubble = {
  x: number;
  y: number;
  r: number;
  c: number;
  ph: number;
  amp: number;
  sp: number;
  ox: number;
  oy: number;
  s: number;
};

type Spark = {
  x: number;
  y: number;
  vx: number;
  vy: number;
  r: number;
  c: number;
  life: number;
};

function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function clamp(v: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, v));
}

function buildBubbles(
  seed: number,
  w: number,
  h: number,
  nColors: number,
  density: number,
  scale: number
): Bubble[] {
  const rnd = mulberry32(seed);
  const unit = Math.max(6, Math.min(w, h) * 0.12 * scale);
  const n = Math.round(clamp(((w * h) / (unit * unit * 1.35)) * density, 16, 900));
  const out: Bubble[] = [];
  for (let i = 0; i < n; i++) {
    const r = unit * (0.24 + 1.25 * Math.pow(rnd(), 2.2));
    out.push({
      x: rnd() * (w + r) - r / 2,
      y: rnd() * (h + r) - r / 2,
      r,
      c: 1 + Math.floor(rnd() * Math.max(1, nColors - 1)),
      ph: rnd() * Math.PI * 2,
      amp: 1 + rnd() * 3.2,
      sp: 0.25 + rnd() * 0.55,
      ox: 0,
      oy: 0,
      s: 1,
    });
  }
  return out.sort((a, b) => b.r - a.r);
}

export interface BubbleFieldProps {
  seed?: number;
  colors?: string[];
  density?: number;
  scale?: number;
  maskText?: string;
  interactive?: boolean;
  onPop?: () => void;
  className?: string;
}

export function BubbleField({
  seed = 2077,
  colors = NEBULA_BUBBLE_COLORS,
  density = 1.6,
  scale = 0.42,
  maskText,
  interactive = true,
  onPop,
  className = "",
}: BubbleFieldProps) {
  const canvasRef = React.useRef<HTMLCanvasElement | null>(null);
  const liveRef = React.useRef({ colors, maskText, onPop });
  liveRef.current = { colors, maskText, onPop };

  React.useEffect(() => {
    const cv = canvasRef.current;
    const ctx = cv?.getContext("2d");
    if (!cv || !ctx) return;

    const reduced =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const rand = mulberry32(seed ^ 0x5bd1e995);

    let w = 0;
    let h = 0;
    let dpr = 1;
    let list: Bubble[] = [];
    let sparks: Spark[] = [];
    let raf = 0;
    let running = false;
    let visible = true;
    let textSize = 0;
    let textKey = "";
    const ptr = { x: -1e4, y: -1e4, on: false, dx: 0, dy: 0 };

    const draw = (t: number) => {
      const { colors: cols, maskText: text } = liveRef.current;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.globalCompositeOperation = "source-over";
      ctx.clearRect(0, 0, w, h);
      ctx.fillStyle = cols[0] ?? "#1b104b";
      ctx.fillRect(0, 0, w, h);

      const ts = t / 1000;
      const reachRadius = Math.max(70, Math.min(h, w) * 0.36);

      for (const b of list) {
        let tx = 0;
        let ty = 0;
        if (ptr.on) {
          const dx = b.x + b.ox - ptr.x;
          const dy = b.y + b.oy - ptr.y;
          const d = Math.hypot(dx, dy) || 1;
          const reach = reachRadius + b.r;
          if (d < reach) {
            const f = 1 - d / reach;
            const push = f * f * reachRadius * 0.55;
            tx = (dx / d) * push + ptr.dx * f * 0.5;
            ty = (dy / d) * push + ptr.dy * f * 0.5;
          }
        }
        if (reduced) {
          b.ox = tx;
          b.oy = ty;
          b.s = 1;
        } else {
          b.ox += (tx - b.ox) * 0.09;
          b.oy += (ty - b.oy) * 0.09;
          b.s += (1 - b.s) * 0.07;
        }
        const wx = reduced ? 0 : Math.sin(ts * b.sp + b.ph) * b.amp;
        const wy = reduced ? 0 : Math.cos(ts * b.sp * 0.8 + b.ph) * b.amp;
        ctx.fillStyle = cols[b.c % cols.length];
        ctx.beginPath();
        ctx.arc(b.x + b.ox + wx, b.y + b.oy + wy, Math.max(0.2, b.r * b.s), 0, Math.PI * 2);
        ctx.fill();
      }

      ptr.dx *= 0.85;
      ptr.dy *= 0.85;

      if (sparks.length) {
        for (const s of sparks) {
          s.x += s.vx;
          s.y += s.vy;
          s.vx *= 0.94;
          s.vy = s.vy * 0.94 - 0.04;
          s.life -= 0.025;
          if (s.life <= 0) continue;
          ctx.fillStyle = cols[s.c % cols.length];
          ctx.beginPath();
          ctx.arc(s.x, s.y, s.r * s.life, 0, Math.PI * 2);
          ctx.fill();
        }
        sparks = sparks.filter((s) => s.life > 0);
      }

      if (text) {
        const fontFamily = '"Poppins", ui-sans-serif, system-ui, sans-serif';
        const key = `${text}|${w}|${h}`;
        if (key !== textKey) {
          ctx.font = `800 100px ${fontFamily}`;
          const mw = ctx.measureText(text).width || 1;
          textSize = Math.min((100 * w * 0.94) / mw, h * 0.92);
          textKey = key;
        }
        ctx.globalCompositeOperation = "destination-in";
        ctx.fillStyle = "#000";
        ctx.font = `800 ${textSize.toFixed(1)}px ${fontFamily}`;
        ctx.textBaseline = "middle";
        ctx.textAlign = "center";
        ctx.fillText(text, w * 0.5, h * 0.54);
      }
    };

    const loop = (t: number) => {
      draw(t);
      raf = requestAnimationFrame(loop);
    };

    const start = () => {
      if (running || reduced || !visible || !w) return;
      running = true;
      raf = requestAnimationFrame(loop);
    };

    const stop = () => {
      running = false;
      cancelAnimationFrame(raf);
    };

    const resize = () => {
      if (!cv.clientWidth || !cv.clientHeight) return;
      w = cv.clientWidth;
      h = cv.clientHeight;
      dpr = Math.min(2, window.devicePixelRatio || 1);
      cv.width = Math.round(w * dpr);
      cv.height = Math.round(h * dpr);
      list = buildBubbles(seed, w, h, liveRef.current.colors.length, density, scale);
      textKey = "";
      draw(performance.now());
      start();
    };

    const local = (e: PointerEvent) => {
      const r = cv.getBoundingClientRect();
      return [e.clientX - r.left, e.clientY - r.top] as const;
    };

    const onMove = (e: PointerEvent) => {
      const [x, y] = local(e);
      if (ptr.on) {
        ptr.dx = clamp(x - ptr.x, -40, 40);
        ptr.dy = clamp(y - ptr.y, -40, 40);
      }
      ptr.x = x;
      ptr.y = y;
      ptr.on = x >= -40 && y >= -40 && x <= w + 40 && y <= h + 40;
      if (!running) draw(performance.now());
    };

    const onLeave = () => {
      ptr.on = false;
      if (!running) draw(performance.now());
    };

    const onDown = (e: PointerEvent) => {
      if (!interactive) return;
      const [x, y] = local(e);
      if (x < 0 || y < 0 || x > w || y > h) return;
      try {
        const px = ctx.getImageData(Math.round(x * dpr), Math.round(y * dpr), 1, 1).data;
        if (px[3] < 10) return;
      } catch {
        // ignore if canvas pixel read unavailable
      }
      for (let i = list.length - 1; i >= 0; i--) {
        const b = list[i];
        if (Math.hypot(b.x + b.ox - x, b.y + b.oy - y) > b.r * b.s + 4) continue;
        const n = liveRef.current.colors.length;
        const old = b.c;
        b.c = 1 + ((b.c + Math.floor(rand() * (n - 2))) % Math.max(1, n - 1));
        b.s = reduced ? 1 : 0;
        if (!reduced) {
          for (let k = 0; k < 8; k++) {
            const a = (k / 8) * Math.PI * 2 + rand() * 0.5;
            const sp = 2 + rand() * 3.8;
            sparks.push({
              x: b.x + b.ox,
              y: b.y + b.oy,
              vx: Math.cos(a) * sp,
              vy: Math.sin(a) * sp,
              r: b.r * (0.2 + rand() * 0.2),
              c: old,
              life: 1,
            });
          }
        }
        liveRef.current.onPop?.();
        if (!running) draw(performance.now());
        break;
      }
    };

    resize();
    const ro = typeof ResizeObserver === "function" ? new ResizeObserver(resize) : null;
    ro?.observe(cv);

    const io =
      typeof IntersectionObserver === "function"
        ? new IntersectionObserver((entries) => {
            visible = entries.some((e) => e.isIntersecting);
            if (visible) start();
            else stop();
          })
        : null;
    io?.observe(cv);

    if (interactive) {
      cv.addEventListener("pointermove", onMove, { passive: true });
      cv.addEventListener("pointerleave", onLeave, { passive: true });
      cv.addEventListener("pointerdown", onDown);
    }

    return () => {
      stop();
      ro?.disconnect();
      io?.disconnect();
      if (interactive) {
        cv.removeEventListener("pointermove", onMove);
        cv.removeEventListener("pointerleave", onLeave);
        cv.removeEventListener("pointerdown", onDown);
      }
    };
  }, [seed, density, scale, interactive]);

  return (
    <canvas
      ref={canvasRef}
      className={`nvm-bubble-canvas ${className}`}
      aria-hidden="true"
    />
  );
}
