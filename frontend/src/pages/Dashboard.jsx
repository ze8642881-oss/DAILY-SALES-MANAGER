import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import AppHeader from '../components/AppHeader';
import Banner from '../components/Banner';
import BigButton from '../components/BigButton';
import ConfirmModal from '../components/ConfirmModal';
import PurchaseTable from '../components/PurchaseTable';
import SummaryCards from '../components/SummaryCards';
import Toast from '../components/Toast';
import { useAuth } from '../hooks/useAuth';
import { useDay } from '../hooks/useDay';
import { formatDateDDMMYYYY } from '../utils/money';

export default function Dashboard() {
  const navigate = useNavigate();
  const { slowLoading } = useAuth();
  const { dayData, loading, error, deletePurchase } = useDay();

  const [purchaseToDelete, setPurchaseToDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [showSubmitConfirm, setShowSubmitConfirm] = useState(false);
  const [actionError, setActionError] = useState('');
  const [toast, setToast] = useState('');

  const state = dayData?.state;
  const canAdd = state === 'OPEN';
  const canDelete = state === 'OPEN' || state === 'UNFINISHED_PREVIOUS_DAY';
  const canSubmit = state === 'OPEN' || state === 'UNFINISHED_PREVIOUS_DAY';

  async function handleConfirmDelete() {
    if (!purchaseToDelete) return;
    setDeleting(true);
    setActionError('');
    try {
      await deletePurchase(purchaseToDelete.id);
      setPurchaseToDelete(null);
      setToast('Purchase deleted.');
    } catch (err) {
      setPurchaseToDelete(null);
      setActionError(err.message || 'Could not delete purchase. Please try again.');
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 pb-12">
      <AppHeader
        dateText={dayData ? formatDateDDMMYYYY(dayData.business_date) : undefined}
      />

      <main className="max-w-4xl mx-auto px-4 py-6 space-y-6">
        {slowLoading && (
          <Banner variant="info" message="Starting up, please wait a moment…" />
        )}

        {error && <Banner variant="error" message={error} />}
        {actionError && <Banner variant="error" message={actionError} />}

        {state === 'UNFINISHED_PREVIOUS_DAY' && (
          <Banner
            variant="warning"
            title="Previous Day Not Submitted"
            message={
              "Your previous day's sales have not been submitted yet.\n\nPlease complete the previous day's sales and generate its bill before starting today's records."
            }
          />
        )}

        {state === 'REPORT_PENDING' && (
          <Banner
            variant="warning"
            title="Daily Bill Ready"
            message="Your daily bill has been generated and sales are locked. Please download the PDF report to finish today's cleanup."
          >
            <div className="mt-3">
              <BigButton
                variant="primary"
                onClick={() => navigate('/report')}
                className="w-full sm:w-auto"
              >
                Download Report
              </BigButton>
            </div>
          </Banner>
        )}

        {state === 'ALREADY_COMPLETED' && (
          <Banner
            variant="info"
            message="Today's sales have already been submitted."
          />
        )}

        {/* Daily Summary Cards */}
        <SummaryCards summary={dayData?.summary} />

        {/* Main Actions */}
        <section className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <BigButton
            variant="primary"
            disabled={loading || !canAdd}
            onClick={() => navigate('/purchases/new')}
            className="w-full"
          >
            Add Purchase
          </BigButton>

          <BigButton
            variant="secondary"
            onClick={() => navigate('/products')}
            className="w-full"
          >
            Manage Products
          </BigButton>

          <BigButton
            variant="submit"
            disabled={loading || !canSubmit}
            onClick={() => setShowSubmitConfirm(true)}
            className="w-full"
          >
            Submit Day
          </BigButton>
        </section>

        {/* Purchase List */}
        <section className="bg-white rounded-2xl border-2 border-slate-300 p-5 sm:p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-xl font-bold text-slate-900">
              Today&apos;s Purchases
            </h2>
            {dayData?.business_date && (
              <span className="text-base font-medium text-slate-700 whitespace-nowrap shrink-0">
                {formatDateDDMMYYYY(dayData.business_date)}
              </span>
            )}
          </div>

          {loading ? (
            <p className="text-lg text-slate-700 py-4">Loading purchases…</p>
          ) : (
            <PurchaseTable
              purchases={dayData?.purchases || []}
              canDelete={canDelete}
              onRequestDelete={setPurchaseToDelete}
            />
          )}
        </section>
      </main>

      <ConfirmModal
        open={Boolean(purchaseToDelete)}
        title="Delete Purchase"
        message="Are you sure you want to delete this purchase? This action cannot be undone."
        confirmLabel="Delete"
        cancelLabel="Cancel"
        confirmVariant="danger"
        loading={deleting}
        onConfirm={handleConfirmDelete}
        onCancel={() => setPurchaseToDelete(null)}
      />

      <ConfirmModal
        open={showSubmitConfirm}
        title="Submit Day"
        message={
          "Are you sure you want to submit today's sales?\n\nPlease check all purchase entries before continuing.\n\nAfter submission, you will not be able to add, delete, or modify today's purchases."
        }
        confirmLabel="Continue"
        cancelLabel="Cancel"
        confirmVariant="submit"
        onConfirm={() => {
          setShowSubmitConfirm(false);
          navigate('/submit', { state: { confirmedSubmit: true } });
        }}
        onCancel={() => setShowSubmitConfirm(false)}
      />

      <Toast message={toast} onClose={() => setToast('')} />
    </div>
  );
}
