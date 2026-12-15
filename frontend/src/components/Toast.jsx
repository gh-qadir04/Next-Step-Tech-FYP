import { useEffect, useState } from "react";

// Tiny toast system: call toast("Saved") / toast("Failed", "error") anywhere.
export function toast(message, type = "success") {
  window.dispatchEvent(new CustomEvent("nst-toast", { detail: { message, type } }));
}

export function ToastHost() {
  const [toasts, setToasts] = useState([]);
  useEffect(() => {
    const onToast = (e) => {
      const id = Date.now() + Math.random();
      setToasts((t) => [...t, { id, ...e.detail }]);
      setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 4000);
    };
    window.addEventListener("nst-toast", onToast);
    return () => window.removeEventListener("nst-toast", onToast);
  }, []);
  return (
    <div className="toast-host" aria-live="polite">
      {toasts.map((t) => (
        <div key={t.id} className={`toast ${t.type}`}>{t.message}</div>
      ))}
    </div>
  );
}
