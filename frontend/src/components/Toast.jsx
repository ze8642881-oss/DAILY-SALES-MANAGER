import { useEffect } from 'react';

export default function Toast({ message, onClose, duration = 3500 }) {
  useEffect(() => {
    if (!message) return undefined;
    const timer = setTimeout(() => {
      onClose?.();
    }, duration);
    return () => clearTimeout(timer);
  }, [message, duration, onClose]);

  if (!message) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed bottom-5 left-1/2 -translate-x-1/2 z-50 w-[calc(100%-2rem)] max-w-md rounded-xl bg-emerald-800 text-white px-5 py-4 shadow-xl border-2 border-emerald-950 flex items-center justify-between gap-4"
    >
      <span className="text-lg font-semibold">{message}</span>
      <button
        type="button"
        onClick={onClose}
        className="text-white/90 hover:text-white font-bold text-lg px-2 py-1 cursor-pointer"
        aria-label="Close message"
      >
        ✕
      </button>
    </div>
  );
}
