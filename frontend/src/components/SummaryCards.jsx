import { formatPaise } from '../utils/money';

export default function SummaryCards({ summary }) {
  const safe = summary || { total: 0, cash: 0, gpay: 0, count: 0 };

  const cards = [
    {
      label: 'Total Sales',
      value: formatPaise(safe.total),
      accent: 'border-slate-300 bg-white',
      valueClass: 'text-slate-900',
    },
    {
      label: 'Cash',
      value: formatPaise(safe.cash),
      accent: 'border-emerald-300 bg-emerald-50',
      valueClass: 'text-emerald-950',
    },
    {
      label: 'GPay',
      value: formatPaise(safe.gpay),
      accent: 'border-blue-300 bg-blue-50',
      valueClass: 'text-blue-950',
    },
    {
      label: 'Entries',
      value: String(safe.count),
      accent: 'border-slate-300 bg-white',
      valueClass: 'text-slate-900',
    },
  ];

  return (
    <section
      aria-label="Daily sales summary"
      className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4"
    >
      {cards.map((card) => (
        <div
          key={card.label}
          className={`rounded-2xl border-2 p-4 shadow-sm ${card.accent}`}
        >
          <p className="text-base font-semibold text-slate-700">{card.label}</p>
          <p className={`text-2xl font-bold mt-1 tabular-nums ${card.valueClass}`}>
            {card.value}
          </p>
        </div>
      ))}
    </section>
  );
}
