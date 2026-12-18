import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import Banner from './components/Banner';
import { AuthProvider, useAuth } from './hooks/useAuth';
import AddPurchase from './pages/AddPurchase';
import Dashboard from './pages/Dashboard';
import EndOfDay from './pages/EndOfDay';
import Login from './pages/Login';
import ManageProducts from './pages/ManageProducts';
import ReportPage from './pages/ReportPage';

function ProtectedRoute({ children }) {
  const { user, checkingSession, slowLoading } = useAuth();

  if (checkingSession) {
    return (
      <main className="min-h-screen flex items-center justify-center px-4 bg-slate-50">
        <div className="w-full max-w-md space-y-4 text-center">
          <p className="text-xl font-semibold text-slate-800">Loading…</p>
          {slowLoading && (
            <Banner variant="info" message="Starting up, please wait a moment…" />
          )}
        </div>
      </main>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Dashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/products"
            element={
              <ProtectedRoute>
                <ManageProducts />
              </ProtectedRoute>
            }
          />
          <Route
            path="/purchases/new"
            element={
              <ProtectedRoute>
                <AddPurchase />
              </ProtectedRoute>
            }
          />
          <Route
            path="/submit"
            element={
              <ProtectedRoute>
                <EndOfDay />
              </ProtectedRoute>
            }
          />
          <Route
            path="/report"
            element={
              <ProtectedRoute>
                <ReportPage />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
