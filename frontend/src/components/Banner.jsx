export default function Banner({ variant = 'error', title, message, children }) {
  if (!message && !title && !children) return null;

  const styles = {
    error: 'bg-red-50 border-red-600 text-red-950',
    warning: 'bg-amber-50 border-amber-600 text-amber-950',
    info: 'bg-blue-50 border-blue-600 text-blue-950',
  };

  return (
    <div
      role={variant === 'error' ? 'alert' : 'status'}
      className={`rounded-xl border-2 p-4 ${styles[variant] || styles.info}`}
    >
      {title && <h2 className="font-bold text-lg mb-1">{title}</h2>}
      {message && <p className="text-base whitespace-pre-line leading-relaxed">{message}</p>}
      {children}
    </div>
  );
}
