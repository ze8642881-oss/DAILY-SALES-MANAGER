export default function QuantityStepper({
  value,
  onChange,
  disabled = false,
  min = 1,
  max = 9999,
}) {
  const numeric = Number.parseInt(value, 10);
  const safeNum = Number.isFinite(numeric) ? numeric : min;

  function handleDecrement() {
    const next = Math.max(min, safeNum - 1);
    onChange(String(next));
  }

  function handleIncrement() {
    const next = Math.min(max, safeNum + 1);
    onChange(String(next));
  }

  function handleInputChange(e) {
    const raw = e.target.value;
    if (raw === '') {
      onChange('');
      return;
    }
    if (/^\d+$/.test(raw)) {
      onChange(raw);
    }
  }

  function handleBlur() {
    const parsed = Number.parseInt(value, 10);
    if (!Number.isFinite(parsed) || parsed < min) {
      onChange(String(min));
    } else if (parsed > max) {
      onChange(String(max));
    } else {
      onChange(String(parsed));
    }
  }

  return (
    <div className="flex items-center gap-2">
      <button
        type="button"
        onClick={handleDecrement}
        disabled={disabled || safeNum <= min}
        aria-label="Decrease quantity"
        className="min-w-[56px] min-h-[56px] rounded-xl border-2 border-slate-400 bg-white hover:bg-slate-100 text-2xl font-bold text-slate-900 cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
      >
        −
      </button>

      <input
        id="purchase-quantity"
        type="text"
        inputMode="numeric"
        aria-label="Quantity"
        value={value}
        onChange={handleInputChange}
        onBlur={handleBlur}
        disabled={disabled}
        className="w-24 min-h-[56px] px-3 py-2 rounded-xl border-2 border-slate-400 bg-white text-center text-xl font-bold text-slate-900 tabular-nums focus:outline-none focus:border-blue-700"
      />

      <button
        type="button"
        onClick={handleIncrement}
        disabled={disabled || safeNum >= max}
        aria-label="Increase quantity"
        className="min-w-[56px] min-h-[56px] rounded-xl border-2 border-slate-400 bg-white hover:bg-slate-100 text-2xl font-bold text-slate-900 cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
      >
        +
      </button>
    </div>
  );
}
