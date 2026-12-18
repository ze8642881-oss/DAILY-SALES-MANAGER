import { useNavigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { getTodayDDMMYYYY } from '../utils/money';

export default function AppHeader({ dateText }) {
  const { logout } = useAuth();
  const navigate = useNavigate();

  async function handleLogout() {
    await logout();
    navigate('/login', { replace: true });
  }

  return (
    <header className="bg-white border-b-2 border-slate-200 sticky top-0 z-30">
      <div className="max-w-4xl mx-auto px-4 py-3 flex items-center justify-between gap-3">
        <div className="min-w-0">
          <h1 className="text-lg sm:text-xl font-bold text-slate-900 leading-tight truncate">
            Daily Sales Manager
          </h1>
          <p className="text-base font-medium text-slate-700">
            Date: {dateText || getTodayDDMMYYYY()}
          </p>
        </div>

        <button
          type="button"
          onClick={handleLogout}
          className="min-h-[56px] px-5 py-2 rounded-xl border-2 border-slate-400 bg-white hover:bg-slate-100 font-semibold text-slate-900 cursor-pointer shrink-0 focus:outline-none focus-visible:ring-4 focus-visible:ring-slate-400"
        >
          Logout
        </button>
      </div>
    </header>
  );
}
