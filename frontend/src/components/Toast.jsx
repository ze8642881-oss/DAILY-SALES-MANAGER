import { useEffect } from 'react';

export default function Toast({ message, onClose, duration = 4500 }) {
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
      className="fixed bottom-5 left-1/2 -translate-x-1/2 z-50 w-[calc(100%-2rem)] max-w-md rounded-xl bg-emerald-800 text-white px-5 py-3 shadow-xl border-2 border-emerald-950 flex items-center justify-between gap-3"
    >
      <span className="text-lg font-semibold">{message}</span>
      <button
        type="button"
        onClick={onClose}
        className="min-w-[48px] min-h-[48px] flex items-center justify-center rounded-lg text-white/90 hover:text-white hover:bg-emerald-900 font-bold text-lg cursor-pointer shrink-0 focus:outline-none focus-visible:ring-4 focus-visible:ring-white"
        aria-label="Close message"
      >
        ✕
      </button>
    </div>
  );
}
