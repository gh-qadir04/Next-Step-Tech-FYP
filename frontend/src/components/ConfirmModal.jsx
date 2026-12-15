import { useCallback, useEffect, useRef, useState } from "react";

// Confirmation modal (v3.1): replaces browser confirm() for destructive actions.
// Usage: const [confirm, confirmDialog] = useConfirm();
//        if (!(await confirm({ title, message, confirmLabel }))) return;
//        render {confirmDialog} once in the page.
export function useConfirm() {
  const [state, setState] = useState(null);
  const resolver = useRef(null);
  const confirm = useCallback((opts) => new Promise((resolve) => {
    resolver.current = resolve;
    setState({ title: "Are you sure?", message: "", confirmLabel: "Confirm", danger: true, ...opts });
  }), []);
  const close = (value) => { setState(null); resolver.current?.(value); resolver.current = null; };
  useEffect(() => {
    if (!state) return;
    const onKey = (e) => { if (e.key === "Escape") close(false); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [state]);
  const dialog = state ? (
    <div className="modal-backdrop" onClick={() => close(false)}>
      <div className="modal" role="alertdialog" aria-modal="true" aria-label={state.title}
        onClick={(e) => e.stopPropagation()}>
        <h3>{state.title}</h3>
        {state.message && <p className="muted">{state.message}</p>}
        <div className="toolbar modal-actions">
          <button type="button" className="btn secondary" autoFocus onClick={() => close(false)}>Cancel</button>
          <button type="button" className={`btn ${state.danger ? "danger" : ""}`}
            onClick={() => close(true)}>{state.confirmLabel}</button>
        </div>
      </div>
    </div>
  ) : null;
  return [confirm, dialog];
}
