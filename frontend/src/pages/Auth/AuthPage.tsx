import React, { useState } from 'react';
import { Lock, LogOut, UserCheck } from 'lucide-react';
import { useAppState } from '../../context/AppStateContext';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { governanceService } from '../../services/governanceService';
import { FormInput } from '../../components/common/FormInput';
import { PageHeader } from '../../components/common/PageHeader';

export const AuthPage: React.FC = () => {
  useDocumentTitle('Local Auditor Sign-In');
  const { authUser, setAuthUser } = useAppState();

  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    try {
      if (mode === 'register') {
        const res = await governanceService.register({
          username,
          email,
          full_name: fullName,
          password,
        });
        setAuthUser(res.user);
      } else {
        const res = await governanceService.login({ username, password });
        setAuthUser(res.user);
      }
      setPassword('');
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Authentication failed.');
    }
  };

  const handleLogout = async () => {
    await governanceService.logout();
    setAuthUser(null);
  };

  return (
    <div className="flex flex-col gap-gutter-lg max-w-xl">
      <PageHeader
        title="Local Auditor Authentication"
        subtitle="Sign in or register a local JWT auditor account. Tokens remain strictly in volatile browser memory."
      />

      {authUser ? (
        <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
          <div className="flex items-center gap-gutter-sm text-light-secondary">
            <UserCheck className="w-5 h-5" aria-hidden="true" />
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Signed in as {authUser.full_name}
            </h2>
          </div>
          <div className="font-mono text-mono-sm text-light-on-surface-variant">
            Username: {authUser.username} · Role: {authUser.role} · Email: {authUser.email}
          </div>
          <div>
            <button
              type="button"
              onClick={() => void handleLogout()}
              className="inline-flex items-center gap-1.5 px-gutter-md py-gutter-sm rounded border border-light-outline-variant font-body text-label-md text-light-on-surface hover:bg-light-surface-container"
            >
              <LogOut className="w-4 h-4" aria-hidden="true" />
              <span>Sign Out</span>
            </button>
          </div>
        </section>
      ) : (
        <form
          onSubmit={(e) => void handleSubmit(e)}
          className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md"
        >
          <div className="flex gap-gutter-xs border-b border-border-subtle pb-gutter-sm">
            <button
              type="button"
              onClick={() => setMode('login')}
              className={`px-gutter-md py-1.5 rounded font-body text-label-md ${
                mode === 'login'
                  ? 'bg-light-primary text-light-on-primary'
                  : 'text-light-on-surface-variant hover:bg-light-surface-container'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => setMode('register')}
              className={`px-gutter-md py-1.5 rounded font-body text-label-md ${
                mode === 'register'
                  ? 'bg-light-primary text-light-on-primary'
                  : 'text-light-on-surface-variant hover:bg-light-surface-container'
              }`}
            >
              Register Local User
            </button>
          </div>

          {errorMsg ? (
            <div className="p-gutter-sm rounded bg-light-error-container text-light-on-error-container font-body text-body-sm">
              {errorMsg}
            </div>
          ) : null}

          <FormInput
            label="Username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
          />

          {mode === 'register' ? (
            <>
              <FormInput
                label="Email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              <FormInput
                label="Full Name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
              />
            </>
          ) : null}

          <FormInput
            label="Password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />

          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container"
          >
            <Lock className="w-4 h-4" aria-hidden="true" />
            <span>{mode === 'register' ? 'Create Account & Sign In' : 'Sign In'}</span>
          </button>
        </form>
      )}
    </div>
  );
};
