import { useNavigate } from 'react-router-dom';
import AppHeader from '../components/AppHeader';
import Banner from '../components/Banner';
import BigButton from '../components/BigButton';
import { getTodayDDMMYYYY } from '../utils/money';

export default function Dashboard() {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-slate-50">
      <AppHeader dateText={getTodayDDMMYYYY()} />

      <main className="max-w-4xl mx-auto px-4 py-6 space-y-6">
        <Banner
          variant="info"
          message="Products management is ready. Daily purchase recording and end-of-day submission will be enabled in the next build phases."
        />

        <section className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <BigButton
            variant="primary"
            disabled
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
            disabled
            className="w-full"
          >
            Submit Day
          </BigButton>
        </section>
      </main>
    </div>
  );
}
