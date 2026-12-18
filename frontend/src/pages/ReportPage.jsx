import { useEffect, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import AppHeader from '../components/AppHeader';
import Banner from '../components/Banner';
import BigButton from '../components/BigButton';
import ConfirmModal from '../components/ConfirmModal';
import Toast from '../components/Toast';
import { useAuth } from '../hooks/useAuth';
import { useDay } from '../hooks/useDay';
import { formatDateDDMMYYYY } from '../utils/money';

export default function ReportPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { slowLoading } = useAuth();
  const { dayData, loading: dayLoading, fetchReportPdf, completeDay } = useDay();

  const initialBlob = location.state?.pdfBlob || null;
  const initialFilename = location.state?.filename || null;
  const initialBusinessDate = location.state?.businessDate || null;

  const [pdfUrl, setPdfUrl] = useState('');
  const [filename, setFilename] = useState(
    initialFilename || 'daily-sales-report.pdf'
  );
  const [loadingPdf, setLoadingPdf] = useState(!initialBlob);
  const [error, setError] = useState('');
  const [completing, setCompleting] = useState(false);
  const [completed, setCompleted] = useState(false);
  const [toast, setToast] = useState('');
  const [showLeaveConfirm, setShowLeaveConfirm] = useState(false);

  const iframeRef = useRef(null);
  const createdUrlRef = useRef('');

  // Manage Blob URL creation and cleanup
  useEffect(() => {
    if (!initialBlob) return undefined;
    const url = URL.createObjectURL(initialBlob);
    createdUrlRef.current = url;
    setPdfUrl(url);
    setLoadingPdf(false);
    return () => {
      URL.revokeObjectURL(url);
      if (createdUrlRef.current === url) {
        createdUrlRef.current = '';
      }
    };
  }, [initialBlob]);

  // Fallback fetch when arriving from Dashboard REPORT_PENDING or reloading /report
  useEffect(() => {
    if (initialBlob || dayLoading) return undefined;

    if (dayData?.state !== 'REPORT_PENDING') {
      setLoadingPdf(false);
      return undefined;
    }

    let cancelled = false;
    async function loadPendingPdf() {
      setLoadingPdf(true);
      setError('');
      try {
        const res = await fetchReportPdf();
        if (cancelled) return;
        const url = URL.createObjectURL(res.blob);
        if (createdUrlRef.current) {
          URL.revokeObjectURL(createdUrlRef.current);
        }
        createdUrlRef.current = url;
        setPdfUrl(url);
        setFilename(res.filename);
      } catch (err) {
        if (!cancelled) {
          setError(err.message || 'Could not load the PDF report.');
        }
      } finally {
        if (!cancelled) {
          setLoadingPdf(false);
        }
      }
    }

    loadPendingPdf();
    return () => {
      cancelled = true;
    };
  }, [initialBlob, dayLoading, dayData?.state, fetchReportPdf]);

  // Revoke any URL created by fallback fetch on unmount
  useEffect(() => {
    return () => {
      if (createdUrlRef.current) {
        URL.revokeObjectURL(createdUrlRef.current);
        createdUrlRef.current = '';
      }
    };
  }, []);

  // Warn before closing/leaving browser tab if PDF has not been downloaded/completed yet
  useEffect(() => {
    if (!pdfUrl || completed) return undefined;
    function handleBeforeUnload(e) {
      e.preventDefault();
      e.returnValue = '';
    }
    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, [pdfUrl, completed]);

  async function handleDownloadPdf() {
    if (!pdfUrl) return;
    setError('');

    const link = document.createElement('a');
    link.href = pdfUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();

    if (completed) {
      setToast('Report downloaded.');
      return;
    }

    setCompleting(true);
    try {
      await completeDay();
      setCompleted(true);
      setToast("Report saved to your device. Today's work is complete.");
    } catch (err) {
      setError(
        err.message ||
          'The PDF was downloaded, but cleanup could not finish. Please tap Download PDF again.'
      );
    } finally {
      setCompleting(false);
    }
  }

  function handlePrint() {
    if (!pdfUrl) return;
    try {
      const win = iframeRef.current?.contentWindow;
      if (win) {
        win.focus();
        win.print();
        return;
      }
    } catch {
      // Fallback to opening in new window/tab
    }
    window.open(pdfUrl, '_blank', 'noopener,noreferrer');
  }

  function handleBackAttempt() {
    if (pdfUrl && !completed) {
      setShowLeaveConfirm(true);
      return;
    }
    navigate('/');
  }

  const displayDate = formatDateDDMMYYYY(
    initialBusinessDate || dayData?.business_date
  );

  return (
    <div className="min-h-screen bg-slate-50 pb-12">
      <AppHeader dateText={displayDate} />

      <main className="max-w-4xl mx-auto px-4 py-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <h2 className="text-2xl font-bold text-slate-900">Daily Sales Report</h2>
          <BigButton
            variant="secondary"
            onClick={handleBackAttempt}
            className="w-full sm:w-auto"
          >
            Back to Dashboard
          </BigButton>
        </div>

        {slowLoading && (
          <Banner variant="info" message="Starting up, please wait a moment…" />
        )}

        {error && <Banner variant="error" message={error} />}

        {completed ? (
          <Banner
            variant="info"
            title="Today's Work Is Complete"
            message="Report saved to your device. Today's work is complete."
          />
        ) : pdfUrl ? (
          <Banner
            variant="warning"
            message="Please tap Download PDF to save this report to your device and finish today's work. Keep this PDF as your permanent daily record."
          />
        ) : null}

        {loadingPdf || (dayLoading && !initialBlob) ? (
          <section className="bg-white rounded-2xl border-2 border-slate-300 p-6">
            <p className="text-lg text-slate-700">Preparing PDF report…</p>
          </section>
        ) : !pdfUrl ? (
          <section className="bg-white rounded-2xl border-2 border-slate-300 p-6 space-y-4">
            <p className="text-lg text-slate-800">
              {dayData?.state === 'ALREADY_COMPLETED'
                ? "Today's sales have already been submitted and completed."
                : 'No submitted PDF report is available right now.'}
            </p>
            <BigButton
              variant="primary"
              onClick={() => navigate('/')}
              className="w-full sm:w-auto"
            >
              Go to Dashboard
            </BigButton>
          </section>
        ) : (
          <section className="space-y-5">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <BigButton
                variant="primary"
                onClick={handleDownloadPdf}
                loading={completing}
                loadingText="Finishing…"
                className="w-full"
              >
                Download PDF
              </BigButton>

              <BigButton
                variant="secondary"
                onClick={handlePrint}
                disabled={completing}
                className="w-full"
              >
                Print
              </BigButton>
            </div>

            <div className="bg-white rounded-2xl border-2 border-slate-300 p-2 sm:p-4 shadow-sm space-y-2">
              <iframe
                ref={iframeRef}
                src={pdfUrl}
                title="Daily Sales Report PDF"
                className="w-full h-[65vh] min-h-[420px] rounded-xl border border-slate-200 bg-slate-100"
              />
              <p className="text-sm text-slate-700 px-1 sm:hidden">
                If the preview does not appear on your phone, tap Download PDF above to save and view it.
              </p>
            </div>
          </section>
        )}
      </main>

      <ConfirmModal
        open={showLeaveConfirm}
        title="Download PDF First?"
        message="You have not downloaded the PDF report yet. Are you sure you want to go back? You can still download it from the Dashboard before starting a new day."
        confirmLabel="Leave Page"
        cancelLabel="Stay Here"
        confirmVariant="danger"
        onConfirm={() => {
          setShowLeaveConfirm(false);
          navigate('/');
        }}
        onCancel={() => setShowLeaveConfirm(false)}
      />

      <Toast message={toast} onClose={() => setToast('')} />
    </div>
  );
}
