import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import AppHeader from '../components/AppHeader';
import Banner from '../components/Banner';
import BigButton from '../components/BigButton';
import PaymentToggle from '../components/PaymentToggle';
import QuantityStepper from '../components/QuantityStepper';
import Toast from '../components/Toast';
import { useAuth } from '../hooks/useAuth';
import { useDay } from '../hooks/useDay';
import { useProducts } from '../hooks/useProducts';
import { formatDateDDMMYYYY, formatPaise } from '../utils/money';

function createRequestId() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  return `req-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export default function AddPurchase() {
  const navigate = useNavigate();
  const { slowLoading } = useAuth();
  const { dayData, loading: dayLoading, addPurchase } = useDay();
  const { products, loading: productsLoading, error: productsError } = useProducts();

  const [search, setSearch] = useState('');
  const [selectedProductId, setSelectedProductId] = useState('');
  const [quantity, setQuantity] = useState('1');
  const [paymentMethod, setPaymentMethod] = useState('');
  const [clientRequestId, setClientRequestId] = useState(() => createRequestId());

  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState('');

  const filteredProducts = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return products;
    return products.filter((p) => p.name.toLowerCase().includes(q));
  }, [products, search]);

  const selectedProduct = useMemo(
    () => products.find((p) => p.id === selectedProductId) || null,
    [products, selectedProductId]
  );

  const parsedQty = Number.parseInt(quantity, 10);
  const validQty = Number.isFinite(parsedQty) && parsedQty >= 1 && parsedQty <= 9999 ? parsedQty : 0;
  const liveTotalPaise = selectedProduct && validQty > 0 ? selectedProduct.price_paise * validQty : 0;

  const dayState = dayData?.state;
  const addingBlocked =
    Boolean(dayData) && dayState !== 'OPEN';

  async function handleSubmit(e) {
    e.preventDefault();
    setFormError('');

    if (!selectedProductId || !selectedProduct) {
      setFormError('Please select a product.');
      return;
    }

    if (!/^\d+$/.test(quantity.trim()) || validQty < 1 || validQty > 9999) {
      setFormError('Please enter a whole number quantity from 1 to 9999.');
      return;
    }

    if (paymentMethod !== 'CASH' && paymentMethod !== 'GPAY') {
      setFormError('Please choose Cash or GPay.');
      return;
    }

    setSaving(true);
    try {
      await addPurchase({
        productId: selectedProductId,
        quantity: validQty,
        paymentMethod,
        clientRequestId,
      });

      setToast('Purchase saved.');
      setSelectedProductId('');
      setSearch('');
      setQuantity('1');
      setPaymentMethod('');
      setClientRequestId(createRequestId());
    } catch (err) {
      if (err.code === 'NETWORK_ERROR' || err.status === 0) {
        setFormError('Could not save. Please check your internet and try again.');
      } else {
        setFormError(err.message || 'Could not save. Please try again.');
      }
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 pb-12">
      <AppHeader
        dateText={dayData ? formatDateDDMMYYYY(dayData.business_date) : undefined}
        showBack
      />

      <main className="max-w-3xl mx-auto px-4 py-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <h2 className="text-2xl font-bold text-slate-900">Add Purchase</h2>
          <BigButton
            variant="secondary"
            onClick={() => navigate('/')}
            className="w-full sm:w-auto"
          >
            Back to Dashboard
          </BigButton>
        </div>

        {slowLoading && (
          <Banner variant="info" message="Starting up, please wait a moment…" />
        )}

        {addingBlocked && (
          <Banner
            variant="warning"
            title={
              dayState === 'UNFINISHED_PREVIOUS_DAY'
                ? 'Previous Day Not Submitted'
                : 'Day Locked'
            }
            message={
              dayState === 'UNFINISHED_PREVIOUS_DAY'
                ? "Your previous day's sales have not been submitted yet.\n\nPlease complete the previous day's sales and generate its bill before starting today's records."
                : 'Sales for this day have already been submitted and cannot be modified.'
            }
          />
        )}

        {productsError && <Banner variant="error" message={productsError} />}
        {formError && <Banner variant="error" message={formError} />}

        {dayLoading || productsLoading ? (
          <section className="bg-white rounded-2xl border-2 border-slate-300 p-6">
            <p className="text-lg text-slate-700">Loading…</p>
          </section>
        ) : products.length === 0 ? (
          <section className="bg-white rounded-2xl border-2 border-slate-300 p-6 space-y-4">
            <p className="text-lg text-slate-800">
              No products are registered yet. Please add your products first.
            </p>
            <BigButton
              variant="primary"
              onClick={() => navigate('/products')}
              className="w-full sm:w-auto"
            >
              Manage Products
            </BigButton>
          </section>
        ) : (
          <section className="bg-white rounded-2xl border-2 border-slate-300 p-5 sm:p-6 shadow-sm">
            <form onSubmit={handleSubmit} className="space-y-6" noValidate>
              {/* Product Search & Picker */}
              <div className="space-y-3">
                <label
                  htmlFor="product-search"
                  className="block text-base font-semibold text-slate-900"
                >
                  Search Product (optional)
                </label>
                <input
                  id="product-search"
                  type="text"
                  placeholder="Type to filter products…"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  disabled={saving || addingBlocked}
                  className="w-full min-h-[56px] px-4 py-3 rounded-xl border-2 border-slate-300 bg-white text-slate-900 text-lg focus:outline-none focus:border-blue-700"
                />

                <label
                  htmlFor="purchase-product"
                  className="block text-base font-semibold text-slate-900 pt-1"
                >
                  Select Product
                </label>
                <select
                  id="purchase-product"
                  value={selectedProductId}
                  onChange={(e) => setSelectedProductId(e.target.value)}
                  disabled={saving || addingBlocked}
                  className="w-full min-h-[56px] px-4 py-3 rounded-xl border-2 border-slate-400 bg-white text-slate-900 text-lg font-medium focus:outline-none focus:border-blue-700"
                >
                  <option value="">-- Choose a product --</option>
                  {filteredProducts.map((product) => (
                    <option key={product.id} value={product.id}>
                      {product.name} — {formatPaise(product.price_paise)}
                    </option>
                  ))}
                </select>
                {search.trim() && filteredProducts.length === 0 && (
                  <p className="text-base text-amber-800">
                    No products match "{search.trim()}".
                  </p>
                )}
              </div>

              {/* Price (read-only) */}
              {selectedProduct && (
                <div className="rounded-xl border-2 border-slate-200 bg-slate-50 p-4 flex items-center justify-between gap-4">
                  <div>
                    <p className="text-sm font-semibold text-slate-600 uppercase tracking-wide">
                      Unit Price
                    </p>
                    <p className="text-2xl font-bold text-slate-900 tabular-nums">
                      {formatPaise(selectedProduct.price_paise)}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-semibold text-slate-600 uppercase tracking-wide">
                      Total Amount
                    </p>
                    <p className="text-2xl font-bold text-blue-900 tabular-nums">
                      {validQty > 0
                        ? `${formatPaise(selectedProduct.price_paise)} × ${validQty} = ${formatPaise(liveTotalPaise)}`
                        : '—'}
                    </p>
                  </div>
                </div>
              )}

              {/* Quantity */}
              <div>
                <label
                  htmlFor="purchase-quantity"
                  className="block text-base font-semibold text-slate-900 mb-2"
                >
                  Quantity
                </label>
                <QuantityStepper
                  value={quantity}
                  onChange={setQuantity}
                  disabled={saving || addingBlocked}
                />
              </div>

              {/* Payment method */}
              <div>
                <p className="text-base font-semibold text-slate-900 mb-2">
                  Payment Method
                </p>
                <PaymentToggle
                  value={paymentMethod}
                  onChange={setPaymentMethod}
                  disabled={saving || addingBlocked}
                />
              </div>

              {/* Submit */}
              <BigButton
                type="submit"
                variant="primary"
                loading={saving}
                loadingText="Saving…"
                disabled={addingBlocked}
                className="w-full"
              >
                Add
              </BigButton>
            </form>
          </section>
        )}
      </main>

      <Toast message={toast} onClose={() => setToast('')} />
    </div>
  );
}
