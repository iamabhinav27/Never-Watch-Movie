import { useEffect, useRef } from "react";
import "../styles/cosmic-background.css";

const galaxyUrl = new URL("../assets/nvm-galaxy.webp", import.meta.url).href;
type Mode = "galaxy" | "page" | "graph" | "chat";

type Star = {
  x: number; y: number; vx: number; vy: number;
  depth: number; phase: number; rate: number; turn: number; color: string;
};
type Comet = {
  x: number; y: number; vx: number; vy: number;
  start: number; life: number; length: number; color: string;
};
type Dust = {
  u: number; spread: number; radius: number; phase: number;
  alpha: number; speed: number;
};

const COLORS = ["#b58aff", "#dcb6ff", "#9a6dff", "#83b9ff", "#efc5ff", "#ffffff"];
const TAU = Math.PI * 2;
const wrap = (n: number, max: number) => ((n % max) + max) % max;

/** Decorative only. Canvas coordinates use CSS pixels, independent of the DPR. */
function ParticleCanvas({ mode }: { mode: Mode }) {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    // Preserve the original layout even if Canvas is disabled/unavailable.
    if (!canvas || typeof CanvasRenderingContext2D === "undefined") return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    let width = 0, height = 0, frameId = 0, last = 0, time = 0;
    let seed = mode === "galaxy" ? 1273 : mode === "graph" ? 4483 : mode === "chat" ? 1592 : 7189;
    const random = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };
    const color = () => COLORS[Math.floor(random() * COLORS.length)];
    let stars: Star[] = [], comets: Comet[] = [], dust: Dust[] = [];

    function makeComet(start: number): Comet {
      const angle = random() * TAU;
      const speed = 38 + random() * 42;
      return {
        x: (0.07 + random() * 0.86) * width,
        y: (0.07 + random() * 0.86) * height,
        vx: Math.cos(angle) * speed,
        vy: Math.sin(angle) * speed,
        start, life: 2.8 + random() * 2,
        length: 24 + random() * 36, color: color(),
      };
    }

    function resize() {
      const rect = canvas!.getBoundingClientRect();
      const w = Math.round(rect.width), h = Math.round(rect.height);
      if (!w || !h) return;
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      if (width === w && height === h && canvas!.width === Math.round(w * dpr) && canvas!.height === Math.round(h * dpr)) return;
      width = w; height = h;
      canvas!.width = Math.round(width * dpr);
      canvas!.height = Math.round(height * dpr);
      ctx!.setTransform(canvas!.width / width, 0, 0, canvas!.height / height, 0, 0);

      // Bound particle counts even on very large or high-resolution displays.
      const area = width * height;
      if (mode === "galaxy") {
        dust = Array.from({ length: Math.min(780, Math.max(120, Math.round(area / 1500))) }, () => ({
          u: random(), spread: (random() + random() + random() - 1.5) * 0.27,
          radius: 0.3 + random() * 0.85, phase: random() * TAU,
          alpha: 0.06 + random() * 0.39, speed: 0.006 + random() * 0.014,
        }));
      } else {
        const count = Math.min(mode === "graph" ? 220 : mode === "chat" ? 145 : 230,
          Math.max(35, Math.round(area / (mode === "chat" ? 8500 : 6200))));
        stars = Array.from({ length: count }, () => {
          const depth = random(), angle = random() * TAU, speed = 4 + depth * 19;
          return {
            x: random() * width, y: random() * height,
            vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed,
            depth, phase: random() * TAU, rate: 0.5 + random() * 0.8,
            turn: (random() - 0.5) * 0.10, color: color(),
          };
        });
        const cometCount = Math.min(mode === "graph" ? 5 : mode === "chat" ? 3 : 6,
          Math.max(1, Math.round(area / 280000)));
        comets = Array.from({ length: cometCount }, (_, i) => makeComet(time + i * 1.6));
      }
      draw(0);
    }

    function glow(x: number, y: number, radius: number, tint: string, opacity: number) {
      const gradient = ctx!.createRadialGradient(x, y, 0, x, y, radius);
      gradient.addColorStop(0, tint);
      gradient.addColorStop(1, "transparent");
      ctx!.globalAlpha = opacity;
      ctx!.fillStyle = gradient;
      ctx!.fillRect(x - radius, y - radius, radius * 2, radius * 2);
    }

    function draw(dt: number) {
      if (!width || !height) return;
      ctx!.clearRect(0, 0, width, height);
      if (mode === "galaxy") {
        // Gently evolving particle dust along the supplied image's diagonal.
        for (const p of dust) {
          const u = wrap(p.u + time * p.speed, 1);
          const x = width * (0.18 + 0.69 * u + 0.035 * Math.sin(7 * u + time * 0.24 + p.phase));
          const y = height * (1.18 - 1.37 * u + p.spread + 0.055 * Math.sin(u * 8 + p.phase + time * 0.22));
          ctx!.globalAlpha = p.alpha * (0.77 + 0.23 * Math.sin(time * 0.7 + p.phase)) * Math.sin(Math.PI * u);
          ctx!.fillStyle = p.radius > 0.85 ? "#e6a8ff" : "#a938e8";
          ctx!.beginPath();
          ctx!.arc(x, y, p.radius, 0, TAU);
          ctx!.fill();
        }
      } else {
        const dim = mode === "chat" ? 0.62 : mode === "graph" ? 0.86 : 0.78;
        for (const p of stars) {
          const angle = p.turn * dt, vx = p.vx;
          p.vx = vx * Math.cos(angle) - p.vy * Math.sin(angle);
          p.vy = vx * Math.sin(angle) + p.vy * Math.cos(angle);
          p.x = wrap(p.x + p.vx * dt, width);
          p.y = wrap(p.y + p.vy * dt, height);
          const alpha = dim * (0.2 + p.depth * 0.48) * (0.68 + 0.32 * Math.sin(p.phase + time * p.rate));
          if (p.depth > 0.82) glow(p.x, p.y, 5 + p.depth * 2, p.color, alpha * 0.27);
          ctx!.globalAlpha = alpha;
          ctx!.fillStyle = p.color;
          ctx!.beginPath();
          ctx!.arc(p.x, p.y, 0.45 + p.depth * 1.08, 0, TAU);
          ctx!.fill();
          if (p.depth > 0.96) {
            ctx!.globalAlpha = alpha * 0.55;
            ctx!.strokeStyle = p.color;
            ctx!.lineWidth = 0.6;
            ctx!.beginPath();
            ctx!.moveTo(p.x - 3, p.y); ctx!.lineTo(p.x + 3, p.y);
            ctx!.moveTo(p.x, p.y - 3); ctx!.lineTo(p.x, p.y + 3);
            ctx!.stroke();
          }
        }
        if (!motion.matches) for (const c of comets) {
          const age = time - c.start;
          if (age < 0) continue;
          if (age > c.life || c.x < -80 || c.x > width + 80 || c.y < -80 || c.y > height + 80) {
            Object.assign(c, makeComet(time + 1.2 + random() * 6));
            continue;
          }
          c.x += c.vx * dt; c.y += c.vy * dt;
          const speed = Math.hypot(c.vx, c.vy);
          const tx = c.x - c.vx / speed * c.length, ty = c.y - c.vy / speed * c.length;
          const alpha = dim * 0.68 * Math.sin(Math.PI * age / c.life);
          glow(c.x, c.y, 7, c.color, alpha * 0.25);
          const trail = ctx!.createLinearGradient(tx, ty, c.x, c.y);
          trail.addColorStop(0, "transparent");
          trail.addColorStop(0.7, c.color + "70");
          trail.addColorStop(1, c.color);
          ctx!.globalAlpha = alpha;
          ctx!.strokeStyle = trail;
          ctx!.lineWidth = 1.25;
          ctx!.lineCap = "round";
          ctx!.beginPath(); ctx!.moveTo(tx, ty); ctx!.lineTo(c.x, c.y); ctx!.stroke();
          ctx!.fillStyle = "#f7eaff";
          ctx!.beginPath(); ctx!.arc(c.x, c.y, 1.45, 0, TAU); ctx!.fill();
        }
      }
      ctx!.globalAlpha = 1;
    }

    function frame(now: number) {
      frameId = 0;
      if (document.hidden || motion.matches) return;
      // Animate at approximately 30fps; never replay elapsed background-tab time.
      if (!last || now - last >= 1000 / 30 - 2) {
        const dt = last ? Math.min((now - last) / 1000, 0.06) : 0;
        last = now; time += dt;
        draw(dt);
      }
      frameId = window.requestAnimationFrame(frame);
    }

    function syncMotion() {
      if (frameId) window.cancelAnimationFrame(frameId);
      frameId = 0; last = 0;
      draw(0);
      if (!document.hidden && !motion.matches) frameId = window.requestAnimationFrame(frame);
    }

    const observer = typeof ResizeObserver !== "undefined" ? new ResizeObserver(resize) : null;
    observer?.observe(canvas);
    window.addEventListener("resize", resize);
    document.addEventListener("visibilitychange", syncMotion);
    motion.addEventListener("change", syncMotion);
    resize();
    syncMotion();

    return () => {
      if (frameId) window.cancelAnimationFrame(frameId);
      observer?.disconnect();
      window.removeEventListener("resize", resize);
      document.removeEventListener("visibilitychange", syncMotion);
      motion.removeEventListener("change", syncMotion);
    };
  }, [mode]);

  return <canvas ref={ref} className="nvm-cosmic-particles" aria-hidden="true" />;
}

export function GalaxyBackground() {
  return (
    <div className="nvm-cosmic-galaxy" aria-hidden="true">
      <img className="nvm-cosmic-galaxy-image" src={galaxyUrl} alt="" draggable={false} decoding="async" />
      <ParticleCanvas mode="galaxy" />
      <div className="nvm-cosmic-galaxy-shade" />
    </div>
  );
}

export function StarfieldBackground({ mode = "page" }: { mode?: "page" | "graph" | "chat" }) {
  return (
    <div className={`nvm-cosmic-stars nvm-cosmic-stars--${mode}`} aria-hidden="true">
      <ParticleCanvas mode={mode} />
    </div>
  );
}
