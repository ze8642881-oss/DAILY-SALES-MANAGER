import { useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import Banner from '../components/Banner';
import BigButton from '../components/BigButton';
import { useAuth } from '../hooks/useAuth';

export default function Login() {
  const { user, login, slowLoading, sessionMessage, clearSessionMessage } = useAuth();
  const navigate = useNavigate();

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  if (user) {
    return <Navigate to="/" replace />;
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    clearSessionMessage();

    if (!username.trim() || !password) {
      setError('Incorrect username or password.');
      return;
    }

    setSubmitting(true);
    try {
      await login(username.trim(), password);
      navigate('/', { replace: true });
    } catch (err) {
      setError(err.message || 'Incorrect username or password.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="min-h-screen flex items-center justify-center px-4 py-8 bg-slate-50">
      <div className="w-full max-w-md bg-white rounded-2xl border-2 border-slate-300 shadow-sm p-6 sm:p-8 space-y-6">
        <div className="text-center space-y-1">
          <h1 className="text-2xl font-bold text-slate-900">Daily Sales Manager</h1>
          <p className="text-base text-slate-700">Please log in to continue</p>
        </div>

        {slowLoading && (
          <Banner variant="info" message="Starting up, please wait a moment…" />
        )}

        {sessionMessage && !error && (
          <Banner variant="warning" message={sessionMessage} />
        )}

        {error && <Banner variant="error" message={error} />}

        <form onSubmit={handleSubmit} className="space-y-5" noValidate>
          <div>
            <label
              htmlFor="login-username"
              className="block text-base font-semibold text-slate-900 mb-2"
            >
              Username
            </label>
            <input
              id="login-username"
              type="text"
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              disabled={submitting}
              className="w-full min-h-[56px] px-4 py-3 rounded-xl border-2 border-slate-400 bg-white text-slate-900 text-lg focus:outline-none focus:border-blue-700"
            />
          </div>

          <div>
            <label
              htmlFor="login-password"
              className="block text-base font-semibold text-slate-900 mb-2"
            >
              Password
            </label>
            <input
              id="login-password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={submitting}
              className="w-full min-h-[56px] px-4 py-3 rounded-xl border-2 border-slate-400 bg-white text-slate-900 text-lg focus:outline-none focus:border-blue-700"
            />
          </div>

          <BigButton
            type="submit"
            variant="primary"
            loading={submitting}
            loadingText="Logging in…"
            className="w-full"
          >
            Login
          </BigButton>
        </form>
      </div>
    </main>
  );
}
