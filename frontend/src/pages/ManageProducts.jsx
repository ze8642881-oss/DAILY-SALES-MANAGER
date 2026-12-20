import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import AppHeader from '../components/AppHeader';
import Banner from '../components/Banner';
import BigButton from '../components/BigButton';
import ConfirmModal from '../components/ConfirmModal';
import Toast from '../components/Toast';
import { useAuth } from '../hooks/useAuth';
import { useProducts } from '../hooks/useProducts';
import { formatPaise } from '../utils/money';

export default function ManageProducts() {
  const navigate = useNavigate();
  const { slowLoading } = useAuth();
  const { products, loading, error: loadError, addProduct, deleteProduct } = useProducts();

  const [name, setName] = useState('');
  const [price, setPrice] = useState('');
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);

  const [toast, setToast] = useState('');
  const [productToDelete, setProductToDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);

  async function handleAddSubmit(e) {
    e.preventDefault();
    setFormError('');

    const cleanName = name.trim();
    if (!cleanName) {
      setFormError('Please enter a product name.');
      return;
    }

    const cleanPrice = price.trim();
    if (!cleanPrice || !/^\d+(\.\d{1,2})?$/.test(cleanPrice) || Number(cleanPrice) <= 0) {
      setFormError('Please enter a valid price greater than zero.');
      return;
    }

    setSaving(true);
    try {
      await addProduct({ name: cleanName, price: cleanPrice });
      setName('');
      setPrice('');
      setToast('Product saved.');
    } catch (err) {
      if (err.code === 'NETWORK_ERROR' || err.status === 0) {
        setFormError('Could not save. Please check your internet and try again.');
      } else {
        setFormError(err.message || 'Could not save. Please check your internet and try again.');
      }
    } finally {
      setSaving(false);
    }
  }

  async function handleConfirmDelete() {
    if (!productToDelete) return;
    setDeleting(true);
    setFormError('');
    try {
      await deleteProduct(productToDelete.id);
      setProductToDelete(null);
      setToast('Product deleted.');
    } catch (err) {
      setProductToDelete(null);
      setFormError(err.message || 'Could not delete product. Please try again.');
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 pb-12">
      <AppHeader />

      <main className="max-w-4xl mx-auto px-4 py-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <h2 className="text-2xl font-bold text-slate-900">Manage Products</h2>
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

        {formError && <Banner variant="error" message={formError} />}
        {loadError && !formError && <Banner variant="error" message={loadError} />}

        <section className="bg-white rounded-2xl border-2 border-slate-300 p-5 sm:p-6 shadow-sm">
          <h3 className="text-xl font-bold text-slate-900 mb-4">Add New Product</h3>
          <form onSubmit={handleAddSubmit} className="space-y-4" noValidate>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label
                  htmlFor="product-name"
                  className="block text-base font-semibold text-slate-900 mb-2"
                >
                  Product Name
                </label>
                <input
                  id="product-name"
                  type="text"
                  placeholder="e.g. Milk 500ml"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  disabled={saving}
                  className="w-full min-h-[56px] px-4 py-3 rounded-xl border-2 border-slate-400 bg-white text-slate-900 text-lg focus:outline-none focus:border-blue-700"
                />
              </div>

              <div>
                <label
                  htmlFor="product-price"
                  className="block text-base font-semibold text-slate-900 mb-2"
                >
                  Price (₹)
                </label>
                <input
                  id="product-price"
                  type="text"
                  inputMode="decimal"
                  placeholder="e.g. 50"
                  value={price}
                  onChange={(e) => setPrice(e.target.value)}
                  disabled={saving}
                  className="w-full min-h-[56px] px-4 py-3 rounded-xl border-2 border-slate-400 bg-white text-slate-900 text-lg focus:outline-none focus:border-blue-700"
                />
              </div>
            </div>

            <BigButton
              type="submit"
              variant="primary"
              loading={saving}
              loadingText="Saving…"
              className="w-full sm:w-auto"
            >
              Save Product
            </BigButton>
          </form>
        </section>

        <section className="bg-white rounded-2xl border-2 border-slate-300 p-5 sm:p-6 shadow-sm space-y-4">
          <h3 className="text-xl font-bold text-slate-900">
            Product List ({products.length})
          </h3>

          {loading ? (
            <p className="text-lg text-slate-700 py-4">Loading products…</p>
          ) : products.length === 0 ? (
            <p className="text-lg text-slate-700 py-4">
              No products added yet. Add your first product above.
            </p>
          ) : (
            <>
              {/* Desktop table */}
              <div className="hidden sm:block overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="border-b-2 border-slate-300 text-slate-700">
                      <th className="py-3 px-2 font-bold">Product</th>
                      <th className="py-3 px-2 font-bold text-right">Price</th>
                      <th className="py-3 px-2 font-bold text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {products.map((product) => (
                      <tr key={product.id}>
                        <td className="py-3 px-2 font-semibold text-slate-900">
                          {product.name}
                        </td>
                        <td className="py-3 px-2 font-semibold text-slate-900 text-right tabular-nums">
                          {formatPaise(product.price_paise)}
                        </td>
                        <td className="py-3 px-2 text-right">
                          <BigButton
                            variant="danger"
                            onClick={() => setProductToDelete(product)}
                            className="inline-flex ml-auto"
                          >
                            Delete
                          </BigButton>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Mobile card list */}
              <div className="sm:hidden space-y-3">
                {products.map((product) => (
                  <div
                    key={product.id}
                    className="rounded-xl border-2 border-slate-200 p-4 space-y-3 bg-slate-50"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <span className="font-bold text-lg text-slate-900">
                        {product.name}
                      </span>
                      <span className="font-bold text-lg text-slate-900 tabular-nums shrink-0">
                        {formatPaise(product.price_paise)}
                      </span>
                    </div>
                    <BigButton
                      variant="danger"
                      onClick={() => setProductToDelete(product)}
                      className="w-full"
                    >
                      Delete
                    </BigButton>
                  </div>
                ))}
              </div>
            </>
          )}
        </section>
      </main>

      <ConfirmModal
        open={Boolean(productToDelete)}
        title="Delete Product"
        message={
          productToDelete
            ? `Are you sure you want to delete ${productToDelete.name} — ${formatPaise(productToDelete.price_paise)}?`
            : ''
        }
        confirmLabel="Delete"
        cancelLabel="Cancel"
        confirmVariant="danger"
        loading={deleting}
        onConfirm={handleConfirmDelete}
        onCancel={() => setProductToDelete(null)}
      />

      <Toast message={toast} onClose={() => setToast('')} />
    </div>
  );
}
