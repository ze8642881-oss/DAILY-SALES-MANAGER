import { useEffect, useMemo, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import AppHeader from '../components/AppHeader';
import Banner from '../components/Banner';
import BigButton from '../components/BigButton';
import ConfirmModal from '../components/ConfirmModal';
import { useAuth } from '../hooks/useAuth';
import { useDay } from '../hooks/useDay';
import {
  formatDateDDMMYYYY,
  formatPaise,
  parseRupeesToPaiseClient,
} from '../utils/money';

function ReadOnlyRow({ label, value, highlight = false }) {
  return (
    <div
      className={`flex items-center justify-between gap-4 rounded-xl px-4 py-3 border-2 ${
        highlight
          ? 'bg-slate-100 border-slate-400'
          : 'bg-slate-50 border-slate-200'
      }`}
    >
      <span className="text-base font-semibold text-slate-800">{label}</span>
      <span className="text-xl font-bold text-slate-900 tabular-nums">
        {value}
      </span>
    </div>
  );
}

export default function EndOfDay() {
  const navigate = useNavigate();
  const location = useLocation();
  const { slowLoading } = useAuth();
  const { dayData, loading, error: dayError, reconcilePreview } = useDay();

  const [confirmed, setConfirmed] = useState(
    Boolean(location.state?.confirmedSubmit)
  );

  const [openingCash, setOpeningCash] = useState('');
  const [hasOpeningPaid, setHasOpeningPaid] = useState(false);
  const [openingCashPaid, setOpeningCashPaid] = useState('');
  const [hasClosingPaid, setHasClosingPaid] = useState(false);
  const [closingCashPaid, setClosingCashPaid] = useState('');

  const [serverTotals, setServerTotals] = useState(null);
  const [previewError, setPreviewError] = useState('');
  const [formError, setFormError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [verifiedMessage, setVerifiedMessage] = useState('');

  const state = dayData?.state;
  const isLocked =
    Boolean(dayData) &&
    state !== 'OPEN' &&
    state !== 'UNFINISHED_PREVIOUS_DAY';

  const summary = dayData?.summary || { total: 0, cash: 0, gpay: 0, count: 0 };

  const localCalc = useMemo(() => {
    const openPaise = parseRupeesToPaiseClient(openingCash);
    const openPaidPaise = hasOpeningPaid
      ? parseRupeesToPaiseClient(openingCashPaid)
      : 0;
    const closePaidPaise = hasClosingPaid
      ? parseRupeesToPaiseClient(closingCashPaid)
      : 0;

    if (
      openPaise === null ||
      (hasOpeningPaid && openPaidPaise === null) ||
      (hasClosingPaid && closePaidPaise === null)
    ) {
      return {
        validNumbers: false,
        openingBalance: null,
        sale: summary.total,
        gpay: summary.gpay,
        cash: null,
        total: null,
        closingBalance: null,
        validationMsg: '',
      };
    }

    if (openPaidPaise > openPaise) {
      return {
        validNumbers: false,
        openingBalance: null,
        sale: summary.total,
        gpay: summary.gpay,
        cash: null,
        total: null,
        closingBalance: null,
        validationMsg: 'Opening cash paid cannot be more than opening cash.',
      };
    }

    const openingBalance = openPaise - openPaidPaise;
    const cash = openingBalance + summary.cash;
    const total = openingBalance + summary.total;

    if (closePaidPaise > cash) {
      return {
        validNumbers: false,
        openingBalance,
        sale: summary.total,
        gpay: summary.gpay,
        cash,
        total,
        closingBalance: null,
        validationMsg: 'Closing cash paid cannot be more than available cash.',
      };
    }

    const closingBalance = cash - closePaidPaise;

    return {
      validNumbers: true,
      openingBalance,
      sale: summary.total,
      gpay: summary.gpay,
      cash,
      total,
      closingBalance,
      validationMsg: '',
    };
  }, [
    openingCash,
    hasOpeningPaid,
    openingCashPaid,
    hasClosingPaid,
    closingCashPaid,
    summary.total,
    summary.cash,
    summary.gpay,
  ]);

  // Confirm live math against POST /api/day/reconcile-preview whenever inputs are syntactically ready
  useEffect(() => {
    if (!confirmed || isLocked || !dayData) return undefined;

    const openPaise = parseRupeesToPaiseClient(openingCash);
    const openPaidValid = !hasOpeningPaid || parseRupeesToPaiseClient(openingCashPaid) !== null;
    const closePaidValid = !hasClosingPaid || parseRupeesToPaiseClient(closingCashPaid) !== null;

    if (openPaise === null || !openPaidValid || !closePaidValid) {
      setServerTotals(null);
      setPreviewError('');
      return undefined;
    }

    let cancelled = false;
    const timer = setTimeout(async () => {
      try {
        const res = await reconcilePreview({
          openingCash: openingCash.trim(),
          openingCashPaid: hasOpeningPaid ? openingCashPaid.trim() : null,
          closingCashPaid: hasClosingPaid ? closingCashPaid.trim() : null,
        });
        if (!cancelled) {
          setServerTotals(res.totals);
          setPreviewError('');
        }
      } catch (err) {
        if (!cancelled) {
          setServerTotals(null);
          setPreviewError(err.message || 'Please check the cash amounts entered.');
        }
      }
    }, 200);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [
    confirmed,
    isLocked,
    dayData,
    openingCash,
    hasOpeningPaid,
    openingCashPaid,
    hasClosingPaid,
    closingCashPaid,
    reconcilePreview,
  ]);

  function handleToggleOpeningPaid(checked) {
    setHasOpeningPaid(checked);
    setVerifiedMessage('');
    if (!checked) {
      setOpeningCashPaid('');
    }
  }

  function handleToggleClosingPaid(checked) {
    setHasClosingPaid(checked);
    setVerifiedMessage('');
    if (!checked) {
      setClosingCashPaid('');
    }
  }

  async function handleGenerateBill(e) {
    e.preventDefault();
    setFormError('');
    setVerifiedMessage('');

    if (!openingCash.trim()) {
      setFormError('Please enter the opening cash amount.');
      return;
    }
    if (parseRupeesToPaiseClient(openingCash) === null) {
      setFormError('Please enter a valid opening cash amount (up to 2 decimal places).');
      return;
    }

    if (hasOpeningPaid) {
      if (!openingCashPaid.trim()) {
        setFormError('Please enter the opening cash paid amount, or untick the box.');
        return;
      }
      if (parseRupeesToPaiseClient(openingCashPaid) === null) {
        setFormError('Please enter a valid opening cash paid amount.');
        return;
      }
    }

    if (hasClosingPaid) {
      if (!closingCashPaid.trim()) {
        setFormError('Please enter the closing cash paid amount, or untick the box.');
        return;
      }
      if (parseRupeesToPaiseClient(closingCashPaid) === null) {
        setFormError('Please enter a valid closing cash paid amount.');
        return;
      }
    }

    if (localCalc.validationMsg) {
      setFormError(localCalc.validationMsg);
      return;
    }

    setSubmitting(true);
    try {
      const res = await reconcilePreview({
        openingCash: openingCash.trim(),
        openingCashPaid: hasOpeningPaid ? openingCashPaid.trim() : null,
        closingCashPaid: hasClosingPaid ? closingCashPaid.trim() : null,
      });
      setServerTotals(res.totals);
      setPreviewError('');
      setVerifiedMessage(
        'Cash reconciliation verified. PDF bill generation and final submission will be enabled in Phase 8.'
      );
    } catch (err) {
      setFormError(err.message || 'Could not verify cash details. Please check your entries.');
    } finally {
      setSubmitting(false);
    }
  }

  const displayed = serverTotals || localCalc;
  const activeError = formError || previewError || localCalc.validationMsg;

  return (
    <div className="min-h-screen bg-slate-50 pb-12">
      <AppHeader
        dateText={dayData ? formatDateDDMMYYYY(dayData.business_date) : undefined}
        showBack
      />

      <main className="max-w-3xl mx-auto px-4 py-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <h2 className="text-2xl font-bold text-slate-900">End-of-Day Submission</h2>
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

        {dayError && <Banner variant="error" message={dayError} />}

        {state === 'UNFINISHED_PREVIOUS_DAY' && (
          <Banner
            variant="warning"
            title="Completing Previous Day's Sales"
            message={`You are submitting the unfinished sales for ${formatDateDDMMYYYY(dayData.business_date)}.`}
          />
        )}

        {isLocked && (
          <Banner
            variant="warning"
            title="Day Already Submitted"
            message={
              state === 'REPORT_PENDING'
                ? 'This day has already been submitted and is waiting for PDF download.'
                : "Today's sales have already been submitted."
            }
          />
        )}

        {loading ? (
          <section className="bg-white rounded-2xl border-2 border-slate-300 p-6">
            <p className="text-lg text-slate-700">Loading daily sales…</p>
          </section>
        ) : !isLocked && confirmed ? (
          <form onSubmit={handleGenerateBill} className="space-y-6" noValidate>
            {activeError && <Banner variant="error" message={activeError} />}
            {verifiedMessage && <Banner variant="info" message={verifiedMessage} />}

            {/* SECTION A: OPENING CASH DETAILS */}
            <section className="bg-white rounded-2xl border-2 border-slate-300 p-5 sm:p-6 shadow-sm space-y-4">
              <h3 className="text-xl font-bold text-slate-900">
                A. Opening Cash Details
              </h3>

              <div>
                <label
                  htmlFor="opening-cash"
                  className="block text-base font-semibold text-slate-900 mb-2"
                >
                  Opening Cash (₹)
                </label>
                <input
                  id="opening-cash"
                  type="text"
                  inputMode="decimal"
                  placeholder="e.g. 5000"
                  value={openingCash}
                  onChange={(e) => {
                    setOpeningCash(e.target.value);
                    setFormError('');
                    setVerifiedMessage('');
                  }}
                  disabled={submitting}
                  className="w-full min-h-[56px] px-4 py-3 rounded-xl border-2 border-slate-400 bg-white text-slate-900 text-lg font-semibold tabular-nums focus:outline-none focus:border-blue-700"
                />
              </div>

              <label className="flex items-start gap-3 p-3 rounded-xl border-2 border-slate-200 bg-slate-50 cursor-pointer">
                <input
                  type="checkbox"
                  checked={hasOpeningPaid}
                  onChange={(e) => handleToggleOpeningPaid(e.target.checked)}
                  disabled={submitting}
                  className="mt-1 w-6 h-6 shrink-0 accent-blue-700 cursor-pointer"
                />
                <span className="text-base font-semibold text-slate-900">
                  I gave cash to the owner at the start of the day
                </span>
              </label>

              {hasOpeningPaid && (
                <div>
                  <label
                    htmlFor="opening-cash-paid"
                    className="block text-base font-semibold text-slate-900 mb-2"
                  >
                    Opening Cash Paid (₹)
                  </label>
                  <input
                    id="opening-cash-paid"
                    type="text"
                    inputMode="decimal"
                    placeholder="e.g. 1000"
                    value={openingCashPaid}
                    onChange={(e) => {
                      setOpeningCashPaid(e.target.value);
                      setFormError('');
                      setVerifiedMessage('');
                    }}
                    disabled={submitting}
                    className="w-full min-h-[56px] px-4 py-3 rounded-xl border-2 border-slate-400 bg-white text-slate-900 text-lg font-semibold tabular-nums focus:outline-none focus:border-blue-700"
                  />
                </div>
              )}

              <ReadOnlyRow
                label="Opening Balance"
                value={
                  displayed.opening_balance !== undefined &&
                  displayed.opening_balance !== null
                    ? formatPaise(displayed.opening_balance)
                    : displayed.openingBalance !== null &&
                        displayed.openingBalance !== undefined
                      ? formatPaise(displayed.openingBalance)
                      : '—'
                }
                highlight
              />
            </section>

            {/* SECTION B: DAILY SALES DETAILS */}
            <section className="bg-white rounded-2xl border-2 border-slate-300 p-5 sm:p-6 shadow-sm space-y-3">
              <h3 className="text-xl font-bold text-slate-900 mb-1">
                B. Daily Sales Details
              </h3>

              <ReadOnlyRow
                label="Sale"
                value={formatPaise(
                  displayed.sale !== undefined ? displayed.sale : summary.total
                )}
              />
              <ReadOnlyRow
                label="GPay"
                value={formatPaise(
                  displayed.gpay !== undefined ? displayed.gpay : summary.gpay
                )}
              />
              <ReadOnlyRow
                label="Cash"
                value={
                  displayed.cash !== null && displayed.cash !== undefined
                    ? formatPaise(displayed.cash)
                    : '—'
                }
              />
              <ReadOnlyRow
                label="Total"
                value={
                  displayed.total !== null && displayed.total !== undefined
                    ? formatPaise(displayed.total)
                    : '—'
                }
                highlight
              />
            </section>

            {/* SECTION C: CLOSING CASH DETAILS */}
            <section className="bg-white rounded-2xl border-2 border-slate-300 p-5 sm:p-6 shadow-sm space-y-4">
              <h3 className="text-xl font-bold text-slate-900">
                C. Closing Cash Details
              </h3>

              <label className="flex items-start gap-3 p-3 rounded-xl border-2 border-slate-200 bg-slate-50 cursor-pointer">
                <input
                  type="checkbox"
                  checked={hasClosingPaid}
                  onChange={(e) => handleToggleClosingPaid(e.target.checked)}
                  disabled={submitting}
                  className="mt-1 w-6 h-6 shrink-0 accent-blue-700 cursor-pointer"
                />
                <span className="text-base font-semibold text-slate-900">
                  I gave cash to the owner at the end of the day
                </span>
              </label>

              {hasClosingPaid && (
                <div>
                  <label
                    htmlFor="closing-cash-paid"
                    className="block text-base font-semibold text-slate-900 mb-2"
                  >
                    Closing Cash Paid (₹)
                  </label>
                  <input
                    id="closing-cash-paid"
                    type="text"
                    inputMode="decimal"
                    placeholder="e.g. 2000"
                    value={closingCashPaid}
                    onChange={(e) => {
                      setClosingCashPaid(e.target.value);
                      setFormError('');
                      setVerifiedMessage('');
                    }}
                    disabled={submitting}
                    className="w-full min-h-[56px] px-4 py-3 rounded-xl border-2 border-slate-400 bg-white text-slate-900 text-lg font-semibold tabular-nums focus:outline-none focus:border-blue-700"
                  />
                </div>
              )}

              <ReadOnlyRow
                label="Closing Balance"
                value={
                  displayed.closing_balance !== undefined &&
                  displayed.closing_balance !== null
                    ? formatPaise(displayed.closing_balance)
                    : displayed.closingBalance !== null &&
                        displayed.closingBalance !== undefined
                      ? formatPaise(displayed.closingBalance)
                      : '—'
                }
                highlight
              />
            </section>

            <BigButton
              type="submit"
              variant="submit"
              loading={submitting}
              loadingText="Checking…"
              className="w-full"
            >
              Generate Bill
            </BigButton>
          </form>
        ) : null}
      </main>

      <ConfirmModal
        open={!loading && !isLocked && !confirmed}
        title="Submit Day"
        message={
          "Are you sure you want to submit today's sales?\n\nPlease check all purchase entries before continuing.\n\nAfter submission, you will not be able to add, delete, or modify today's purchases."
        }
        confirmLabel="Continue"
        cancelLabel="Cancel"
        confirmVariant="submit"
        onConfirm={() => setConfirmed(true)}
        onCancel={() => navigate('/')}
      />
    </div>
  );
}
