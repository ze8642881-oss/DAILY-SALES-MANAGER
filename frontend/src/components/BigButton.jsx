import { forwardRef } from 'react';

const BigButton = forwardRef(function BigButton(
  {
    children,
    variant = 'primary',
    type = 'button',
    disabled = false,
    loading = false,
    loadingText = 'Please wait…',
    className = '',
    ...props
  },
  ref
) {
  const variants = {
    primary:
      'bg-blue-700 hover:bg-blue-800 text-white border border-blue-800 focus-visible:ring-blue-400',
    secondary:
      'bg-white hover:bg-slate-100 text-slate-900 border-2 border-slate-400 focus-visible:ring-slate-400',
    danger:
      'bg-red-700 hover:bg-red-800 text-white border border-red-800 focus-visible:ring-red-400',
    submit:
      'bg-amber-600 hover:bg-amber-700 text-white border border-amber-700 focus-visible:ring-amber-400',
    success:
      'bg-emerald-700 hover:bg-emerald-800 text-white border border-emerald-800 focus-visible:ring-emerald-400',
  };

  const style = variants[variant] || variants.primary;

  return (
    <button
      ref={ref}
      type={type}
      disabled={disabled || loading}
      className={`min-h-[56px] px-6 py-3 rounded-xl font-semibold text-lg transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed focus:outline-none focus-visible:ring-4 flex items-center justify-center gap-2 ${style} ${className}`}
      {...props}
    >
      {loading ? loadingText : children}
    </button>
  );
});

export default BigButton;
