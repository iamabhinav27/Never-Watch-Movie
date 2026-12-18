import { AlertTriangle, Film, RefreshCw } from "lucide-react";

export function MovieGridSkeleton({ count = 5 }: { count?: number }) {
  return (
    <div className="nvm-movie-grid" aria-busy="true" aria-label="Loading movies">
      {Array.from({ length: count }).map((_, i) => (
        <div
          key={i}
          style={{
            borderRadius: 20,
            overflow: "hidden",
            border: "1px solid var(--nvm-line)",
            background: "var(--nvm-surface)",
          }}
        >
          <div className="nvm-skeleton" style={{ aspectRatio: "2 / 3", width: "100%" }} />
          <div style={{ padding: 14, display: "grid", gap: 8 }}>
            <div className="nvm-skeleton" style={{ height: 18, borderRadius: 6, width: "78%" }} />
            <div className="nvm-skeleton" style={{ height: 12, borderRadius: 6, width: "45%" }} />
          </div>
        </div>
      ))}
    </div>
  );
}

export function ErrorState({
  title = "Unable to load data",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      className="nvm-glass"
      role="alert"
      style={{
        padding: 28,
        display: "flex",
        flexWrap: "wrap",
        alignItems: "center",
        justifyContent: "space-between",
        gap: 18,
        borderColor: "rgba(248, 113, 113, 0.35)",
      }}
    >
      <div style={{ display: "flex", alignItems: "flex-start", gap: 14 }}>
        <div
          style={{
            width: 42,
            height: 42,
            borderRadius: 12,
            display: "grid",
            placeItems: "center",
            background: "rgba(248, 113, 113, 0.14)",
            color: "#fca5a5",
            flexShrink: 0,
          }}
        >
          <AlertTriangle size={20} />
        </div>
        <div>
          <h3 className="nvm-h3" style={{ fontSize: 18 }}>
            {title}
          </h3>
          <p style={{ color: "var(--nvm-soft)", fontSize: 14, marginTop: 4 }}>{message}</p>
        </div>
      </div>
      {onRetry && (
        <button type="button" className="nvm-btn nvm-btn-outline" onClick={onRetry}>
          <RefreshCw size={14} aria-hidden="true" />
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div
      className="nvm-glass"
      style={{
        padding: "42px 24px",
        textAlign: "center",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        gap: 12,
      }}
    >
      <div
        style={{
          width: 52,
          height: 52,
          borderRadius: 16,
          display: "grid",
          placeItems: "center",
          background: "rgba(123, 77, 255, 0.16)",
          border: "1px solid var(--nvm-line-strong)",
          color: "var(--nvm-accent-bright)",
        }}
      >
        <Film size={24} />
      </div>
      <h3 className="nvm-h3">{title}</h3>
      <p style={{ color: "var(--nvm-muted)", maxWidth: "48ch", margin: 0 }}>{description}</p>
      {action && <div style={{ marginTop: 6 }}>{action}</div>}
    </div>
  );
}
