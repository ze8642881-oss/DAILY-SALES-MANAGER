import { useEffect, useRef } from 'react';
import BigButton from './BigButton';

export default function ConfirmModal({
  open,
  title = 'Please Confirm',
  message,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  confirmVariant = 'danger',
  loading = false,
  onConfirm,
  onCancel,
}) {
  const cancelRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    // Focus the safe Cancel action first to prevent accidental Enter confirmation
    cancelRef.current?.focus();

    function handleKey(e) {
      if (e.key === 'Escape' && !loading) {
        onCancel();
      }
    }
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [open, loading, onCancel]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-modal-title"
      aria-describedby="confirm-modal-message"
    >
      <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl border-2 border-slate-300">
        <h2
          id="confirm-modal-title"
          className="text-xl font-bold text-slate-900 mb-3"
        >
          {title}
        </h2>
        <p
          id="confirm-modal-message"
          className="text-lg text-slate-800 whitespace-pre-line mb-6 leading-relaxed"
        >
          {message}
        </p>
        <div className="flex flex-col-reverse sm:flex-row gap-3 sm:justify-end">
          <BigButton
            ref={cancelRef}
            variant="secondary"
            onClick={onCancel}
            disabled={loading}
            className="w-full sm:w-auto"
          >
            {cancelLabel}
          </BigButton>
          <BigButton
            variant={confirmVariant}
            onClick={onConfirm}
            loading={loading}
            loadingText="Please wait…"
            className="w-full sm:w-auto"
          >
            {confirmLabel}
          </BigButton>
        </div>
      </div>
    </div>
  );
}
