import { formatPaise } from '../utils/money';
import BigButton from './BigButton';

function formatPaymentLabel(method) {
  return method === 'GPAY' ? 'GPay' : 'Cash';
}

function PaymentBadge({ method }) {
  const isGpay = method === 'GPAY';
  return (
    <span
      className={`inline-block px-3 py-1 rounded-full text-sm font-bold ${
        isGpay
          ? 'bg-blue-100 text-blue-950 border border-blue-300'
          : 'bg-emerald-100 text-emerald-950 border border-emerald-300'
      }`}
    >
      {formatPaymentLabel(method)}
    </span>
  );
}

export default function PurchaseTable({
  purchases,
  canDelete = false,
  onRequestDelete,
}) {
  if (!purchases || purchases.length === 0) {
    return (
      <p className="text-lg text-slate-700 py-4">
        No purchases recorded yet for this day.
      </p>
    );
  }

  return (
    <>
      {/* Desktop table */}
      <div className="hidden sm:block overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b-2 border-slate-300 text-slate-700">
              <th className="py-3 px-2 font-bold">Product</th>
              <th className="py-3 px-2 font-bold text-right">Price</th>
              <th className="py-3 px-2 font-bold text-right">Qty</th>
              <th className="py-3 px-2 font-bold">Payment</th>
              <th className="py-3 px-2 font-bold text-right">Amount</th>
              {canDelete && (
                <th className="py-3 px-2 font-bold text-right">Action</th>
              )}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {purchases.map((item) => (
              <tr key={item.id}>
                <td className="py-3 px-2 font-semibold text-slate-900">
                  {item.product_name_snapshot}
                </td>
                <td className="py-3 px-2 text-slate-800 text-right tabular-nums">
                  {formatPaise(item.unit_price_snapshot_paise)}
                </td>
                <td className="py-3 px-2 text-slate-900 font-semibold text-right tabular-nums">
                  {item.quantity}
                </td>
                <td className="py-3 px-2">
                  <PaymentBadge method={item.payment_method} />
                </td>
                <td className="py-3 px-2 font-bold text-slate-900 text-right tabular-nums">
                  {formatPaise(item.total_paise)}
                </td>
                {canDelete && (
                  <td className="py-3 px-2 text-right">
                    <BigButton
                      variant="danger"
                      onClick={() => onRequestDelete(item)}
                      className="inline-flex ml-auto"
                    >
                      Delete
                    </BigButton>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Mobile card list */}
      <div className="sm:hidden space-y-3">
        {purchases.map((item) => (
          <div
            key={item.id}
            className="rounded-xl border-2 border-slate-200 p-4 space-y-3 bg-slate-50"
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="font-bold text-lg text-slate-900">
                  {item.product_name_snapshot}
                </p>
                <p className="text-base text-slate-700 tabular-nums">
                  {formatPaise(item.unit_price_snapshot_paise)} × {item.quantity}
                </p>
              </div>
              <span className="font-bold text-xl text-slate-900 tabular-nums shrink-0">
                {formatPaise(item.total_paise)}
              </span>
            </div>

            <div className="flex items-center justify-between gap-3">
              <PaymentBadge method={item.payment_method} />
            </div>

            {canDelete && (
              <BigButton
                variant="danger"
                onClick={() => onRequestDelete(item)}
                className="w-full"
              >
                Delete
              </BigButton>
            )}
          </div>
        ))}
      </div>
    </>
  );
}
