import React from "react";
import { RefreshCw } from "lucide-react";

interface State {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  State
> {
  state: State = { hasError: false, message: "" };

  static getDerivedStateFromError(error: Error): State {
    return {
      hasError: true,
      message: error?.message || "An unexpected error occurred in the interface.",
    };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="nvm-shell" style={{ justifyContent: "center", alignItems: "center", padding: 24 }}>
          <div className="nvm-glass" style={{ maxWidth: 520, padding: 32, textAlign: "center" }}>
            <span className="nvm-kicker" style={{ marginBottom: 12 }}>
              <span className="nvm-kicker-dot" />
              Application Recovery
            </span>
            <h1 className="nvm-h2" style={{ fontSize: 28 }}>
              Something drifted off course
            </h1>
            <p style={{ color: "var(--nvm-soft)", marginTop: 10 }}>{this.state.message}</p>
            <button
              type="button"
              className="nvm-btn nvm-btn-primary"
              style={{ marginTop: 18 }}
              onClick={() => {
                this.setState({ hasError: false, message: "" });
                window.location.href = "/";
              }}
            >
              <RefreshCw size={14} /> Reload Home
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
