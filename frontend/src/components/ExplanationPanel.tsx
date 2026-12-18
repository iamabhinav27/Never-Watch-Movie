import type { EdgeExplanation } from "../types/movie";
import { SIMILARITY_COMPONENT_META } from "../utils/graphHelpers";

function arcPath(
  cx: number,
  cy: number,
  r0: number,
  r1: number,
  a0: number,
  a1: number
): string {
  const f = (n: number) => Math.round(n * 100) / 100;
  const large = a1 - a0 > Math.PI ? 1 : 0;
  const p = (r: number, a: number) =>
    `${f(cx + r * Math.cos(a))} ${f(cy + r * Math.sin(a))}`;
  return `M${p(r1, a0)} A${r1} ${r1} 0 ${large} 1 ${p(r1, a1)} L${p(r0, a1)} A${r0} ${r0} 0 ${large} 0 ${p(r0, a0)} Z`;
}

export function ScoreRing({
  explanation,
  size = 152,
}: {
  explanation: EdgeExplanation;
  size?: number;
}) {
  const cx = 80;
  const cy = 80;
  const r0 = 46;
  const r1 = 68;
  const entries = SIMILARITY_COMPONENT_META.map((meta) => ({
    ...meta,
    value: explanation.components[meta.key]?.contribution ?? 0,
  })).filter((e) => e.value > 0.0001);

  const total = entries.reduce((s, e) => s + e.value, 0) || 1;
  const gap = entries.length > 1 ? 0.07 : 0;
  const sweep = Math.PI * 2 - gap * entries.length;
  let angle = -Math.PI / 2;

  return (
    <div style={{ position: "relative", width: size, height: size, flexShrink: 0 }}>
      <svg width={size} height={size} viewBox="0 0 160 160" aria-hidden="true">
        <circle
          cx={cx}
          cy={cy}
          r={(r0 + r1) / 2}
          fill="none"
          stroke="rgba(166, 136, 255, 0.14)"
          strokeWidth={r1 - r0}
        />
        {entries.map((e) => {
          const span = (e.value / total) * sweep;
          const a0 = angle + gap / 2;
          const a1 = a0 + Math.max(0.04, span);
          angle += span + gap;
          return <path key={e.key} d={arcPath(cx, cy, r0, r1, a0, a1)} fill={e.color} />;
        })}
      </svg>
      <div
        style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          textAlign: "center",
        }}
      >
        <span className="nvm-mono" style={{ fontSize: 9.5, color: "var(--nvm-muted)" }}>
          Score
        </span>
        <strong
          style={{
            fontFamily: "var(--nvm-display)",
            fontSize: 22,
            fontWeight: 800,
            color: "var(--nvm-ink)",
            lineHeight: 1.1,
          }}
        >
          {(explanation.score * 100).toFixed(1)}%
        </strong>
      </div>
    </div>
  );
}

export function ExplanationPanel({
  sourceTitle,
  targetTitle,
  explanation,
  loading = false,
}: {
  sourceTitle: string;
  targetTitle: string;
  explanation: EdgeExplanation | null;
  loading?: boolean;
}) {
  if (loading) {
    return (
      <div style={{ display: "grid", gap: 10 }}>
        <div className="nvm-skeleton" style={{ height: 22, borderRadius: 8, width: "70%" }} />
        <div className="nvm-skeleton" style={{ height: 120, borderRadius: 14 }} />
      </div>
    );
  }

  if (!explanation) return null;

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 16 }}>
        <ScoreRing explanation={explanation} size={130} />
        <div style={{ minWidth: 0, flex: 1 }}>
          <span className="nvm-mono" style={{ color: "var(--nvm-cyan)", fontSize: 10 }}>
            Connection Explanation
          </span>
          <h4
            style={{
              fontFamily: "var(--nvm-display)",
              fontWeight: 700,
              fontSize: 15.5,
              marginTop: 4,
              lineHeight: 1.25,
            }}
          >
            {sourceTitle} ↔ {targetTitle}
          </h4>
          <p style={{ fontSize: 12.5, color: "var(--nvm-muted)", marginTop: 6 }}>
            Exact backend score:{" "}
            <strong style={{ color: "var(--nvm-ink)" }}>
              {explanation.score.toFixed(4)}
            </strong>
          </p>
        </div>
      </div>

      <div style={{ display: "grid", gap: 10 }}>
        {SIMILARITY_COMPONENT_META.map((meta) => {
          const comp = explanation.components[meta.key];
          if (!comp) return null;
          const pct = Math.min(100, Math.max(0, comp.similarity * 100));
          return (
            <div
              key={meta.key}
              style={{
                padding: "10px 12px",
                borderRadius: 12,
                background: "rgba(255,255,255,0.04)",
                border: "1px solid rgba(166,136,255,0.14)",
              }}
            >
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  fontSize: 12.5,
                  marginBottom: 6,
                }}
              >
                <span style={{ display: "inline-flex", alignItems: "center", gap: 7, fontWeight: 600 }}>
                  <i
                    style={{
                      width: 8,
                      height: 8,
                      borderRadius: 3,
                      background: meta.color,
                      display: "inline-block",
                    }}
                  />
                  {meta.label}
                </span>
                <span className="nvm-mono" style={{ fontSize: 10.5, color: "var(--nvm-soft)" }}>
                  contrib {comp.contribution.toFixed(4)}
                </span>
              </div>
              <div
                style={{
                  height: 6,
                  borderRadius: 99,
                  background: "rgba(255,255,255,0.07)",
                  overflow: "hidden",
                }}
              >
                <div
                  style={{
                    width: `${pct}%`,
                    height: "100%",
                    borderRadius: 99,
                    background: meta.color,
                    transition: "width 0.4s ease",
                  }}
                />
              </div>
              <div
                className="nvm-mono"
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  fontSize: 10,
                  color: "var(--nvm-muted)",
                  marginTop: 5,
                }}
              >
                <span>sim: {(comp.similarity * 100).toFixed(1)}%</span>
                <span>eff. weight: {(comp.effective_weight * 100).toFixed(1)}%</span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
