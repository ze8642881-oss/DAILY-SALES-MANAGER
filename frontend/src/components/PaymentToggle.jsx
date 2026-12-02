export default function PaymentToggle({ value, onChange, disabled = false }) {
  return (
    <div className="grid grid-cols-2 gap-3" role="group" aria-label="Payment method">
      <button
        type="button"
        disabled={disabled}
        aria-pressed={value === 'CASH'}
        onClick={() => onChange('CASH')}
        className={`min-h-[64px] px-4 py-3 rounded-xl border-2 font-bold text-lg flex items-center justify-center gap-2 transition-all cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed focus:outline-none focus-visible:ring-4 focus-visible:ring-emerald-400 ${
          value === 'CASH'
            ? 'bg-emerald-700 text-white border-emerald-900 shadow-md ring-2 ring-emerald-300'
            : 'bg-emerald-50 text-emerald-950 border-emerald-400 hover:bg-emerald-100'
        }`}
      >
        <svg
          aria-hidden="true"
          viewBox="0 0 24 24"
          className="w-6 h-6 shrink-0"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
        >
          <rect x="2" y="6" width="20" height="12" rx="2" />
          <circle cx="12" cy="12" r="2.5" />
          <path d="M6 12h.01M18 12h.01" />
        </svg>
        <span>Cash</span>
      </button>

      <button
        type="button"
        disabled={disabled}
        aria-pressed={value === 'GPAY'}
        onClick={() => onChange('GPAY')}
        className={`min-h-[64px] px-4 py-3 rounded-xl border-2 font-bold text-lg flex items-center justify-center gap-2 transition-all cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed focus:outline-none focus-visible:ring-4 focus-visible:ring-blue-400 ${
          value === 'GPAY'
            ? 'bg-blue-700 text-white border-blue-900 shadow-md ring-2 ring-blue-300'
            : 'bg-blue-50 text-blue-950 border-blue-400 hover:bg-blue-100'
        }`}
      >
        <svg
          aria-hidden="true"
          viewBox="0 0 24 24"
          className="w-6 h-6 shrink-0"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
        >
          <rect x="6" y="2" width="12" height="20" rx="2" />
          <path d="M12 18h.01" />
        </svg>
        <span>GPay</span>
      </button>
    </div>
  );
}
