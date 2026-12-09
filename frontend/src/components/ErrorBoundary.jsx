import { Component } from "react";

// Catches rendering errors so one broken screen shows a message instead of a blank page.
export default class ErrorBoundary extends Component {
  state = { error: null };

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error, info) {
    console.error("Code Riddler crashed:", error, info.componentStack);
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <main className="crash">
        <h1>Something went wrong</h1>
        <p className="muted">{String(this.state.error.message || this.state.error)}</p>
        <button onClick={() => window.location.assign("/")}>Back to home</button>
      </main>
    );
  }
}
