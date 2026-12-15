import React from "react";

export default class ErrorBoundary extends React.Component {
  constructor(props) { super(props); this.state = { error: null }; }
  static getDerivedStateFromError(error) { return { error }; }
  componentDidCatch(error, info) { console.error(error, info); }
  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className="container form-narrow">
        <div className="card">
          <h1 className="page-title">Something went wrong</h1>
          <p className="muted">The page could not be displayed. Your data is safe.</p>
          <div className="toolbar">
            <button className="btn" onClick={() => window.location.reload()}>Reload page</button>
            <a className="btn secondary" href="/">Go to home</a>
          </div>
        </div>
      </div>
    );
  }
}
