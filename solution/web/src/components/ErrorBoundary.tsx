import { Component, type ErrorInfo, type ReactNode } from "react";
import { card, pressable } from "./styles";

interface Props {
  children: ReactNode;
}

interface State {
  error: Error | null;
}

/** Top-level fallback so a corrupt pack or canvas error offers recovery instead of a blank screen. */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("Unhandled UI error:", error, info.componentStack);
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className="grid min-h-dvh place-items-center bg-page p-6 text-ink">
        <div className={`${card} max-w-md space-y-3 p-6 text-sm`}>
          <h1 className="text-xl leading-tight">Wystąpił błąd aplikacji</h1>
          <p className="text-ink-muted">{this.state.error.message || String(this.state.error)}</p>
          <button
            type="button"
            className={pressable(true)}
            onClick={() => {
              this.setState({ error: null });
              window.location.reload();
            }}
          >
            Odśwież aplikację
          </button>
        </div>
      </div>
    );
  }
}
