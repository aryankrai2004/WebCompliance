import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  Eye,
  EyeOff,
  Lock,
  LogOut,
  MailCheck,
  ShieldCheck,
  UserCheck,
} from 'lucide-react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { ROUTES } from '../../constants/routes';
import { useAppState } from '../../context/AppStateContext';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { authService } from '../../services/authService';

interface AuthPageProps {
  initialMode?: 'login' | 'register';
}

const PASSWORD_RULES = [
  { label: 'At least 10 characters', test: (p: string) => p.length >= 10 },
  { label: 'One uppercase letter (A-Z)', test: (p: string) => /[A-Z]/.test(p) },
  { label: 'One lowercase letter (a-z)', test: (p: string) => /[a-z]/.test(p) },
  { label: 'One number (0-9)', test: (p: string) => /\d/.test(p) },
  { label: 'One special character (!@#$...)', test: (p: string) => /[^A-Za-z0-9\s]/.test(p) },
];

export const AuthPage: React.FC<AuthPageProps> = ({ initialMode }) => {
  const location = useLocation();
  const navigate = useNavigate();
  const { authUser, completeAuthSession, logout, refreshAuthUser } = useAppState();

  const resolvedDefaultMode: 'login' | 'register' =
    initialMode ?? (location.pathname === ROUTES.REGISTER ? 'register' : 'login');

  const [mode, setMode] = useState<'login' | 'register'>(resolvedDefaultMode);
  useDocumentTitle(mode === 'register' ? 'Create Account' : 'Sign In');

  useEffect(() => {
    if (location.pathname === ROUTES.REGISTER) setMode('register');
    else if (location.pathname === ROUTES.LOGIN) setMode('login');
  }, [location.pathname]);

  const [email, setEmail] = useState('');
  const [username, setUsername] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [termsAccepted, setTermsAccepted] = useState(false);

  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [devVerifyToken, setDevVerifyToken] = useState<string | null>(null);
  const [manualVerifyToken, setManualVerifyToken] = useState('');

  const intendedDestination =
    (location.state as { from?: { pathname?: string; search?: string } } | null)?.from?.pathname &&
    (location.state as { from?: { pathname?: string } }).from?.pathname !== ROUTES.LOGIN &&
    (location.state as { from?: { pathname?: string } }).from?.pathname !== ROUTES.REGISTER
      ? `${(location.state as { from?: { pathname?: string; search?: string } }).from?.pathname ?? ''}${
          (location.state as { from?: { pathname?: string; search?: string } }).from?.search ?? ''
        }`
      : ROUTES.DASHBOARD;

  const validateRegisterInputs = (): string | null => {
    if (fullName.trim().length < 2) return 'Full name must be at least 2 characters.';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      return 'Please enter a valid email address.';
    }
    if (username.trim() && !/^[A-Za-z0-9_.-]{3,64}$/.test(username.trim())) {
      return 'Username must be 3-64 characters using letters, numbers, ".", "_", or "-".';
    }
    const failedRule = PASSWORD_RULES.find((r) => !r.test(password));
    if (failedRule) {
      return `Password requirement not met: ${failedRule.label}.`;
    }
    if (password !== confirmPassword) {
      return 'Password and confirmation password do not match.';
    }
    if (!termsAccepted) {
      return 'You must accept the Terms of Service and Privacy Policy to create an account.';
    }
    return null;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isSubmitting) return;
    setErrorMsg(null);
    setSuccessMsg(null);

    if (mode === 'register') {
      const clientErr = validateRegisterInputs();
      if (clientErr) {
        setErrorMsg(clientErr);
        return;
      }
    } else if (!email.trim() || !password) {
      setErrorMsg('Email address and password are required.');
      return;
    }

    setIsSubmitting(true);
    try {
      if (mode === 'register') {
        const res = await authService.register({
          full_name: fullName.trim(),
          email: email.trim().toLowerCase(),
          username: username.trim() || undefined,
          password,
          confirm_password: confirmPassword,
          terms_accepted: termsAccepted,
        });
        setPassword('');
        setConfirmPassword('');
        await completeAuthSession(res.user);
        if (res.dev_verification_token) {
          setDevVerifyToken(res.dev_verification_token);
          setManualVerifyToken(res.dev_verification_token);
          setSuccessMsg(
            'Account created! Email verification is currently pending (see local development verification below), or continue to the dashboard.',
          );
        } else {
          navigate(intendedDestination, { replace: true });
        }
      } else {
        const identifier = email.trim();
        const res = await authService.login({
          ...(identifier.includes('@') ? { email: identifier.toLowerCase() } : { username: identifier }),
          password,
        });
        setPassword('');
        await completeAuthSession(res.user);
        navigate(intendedDestination, { replace: true });
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Authentication failed.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleVerifyToken = async (tokenToVerify: string) => {
    if (!tokenToVerify.trim()) return;
    setErrorMsg(null);
    try {
      await authService.verifyEmail(tokenToVerify.trim());
      await refreshAuthUser();
      setDevVerifyToken(null);
      setSuccessMsg('Email verified successfully.');
      navigate(intendedDestination, { replace: true });
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Email verification failed.');
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate(ROUTES.LOGIN, { replace: true });
  };

  return (
    <div className="min-h-screen bg-light-surface flex flex-col justify-center items-center p-gutter-md">
      <div className="w-full max-w-lg flex flex-col gap-gutter-lg">
        {/* Brand Banner */}
        <div className="flex items-center justify-center gap-gutter-sm">
          <svg width="36" height="36" viewBox="0 0 32 32" fill="none" aria-hidden="true">
            <path d="M16 2.5L5 6.8V15.2C5 22.1 9.7 28.2 16 29.8C22.3 28.2 27 22.1 27 15.2V6.8L16 2.5Z" fill="#760009" />
            <circle cx="16" cy="14" r="4.5" stroke="#FFFFFF" strokeWidth="1.75" />
            <path d="M14 14.2L15.4 15.6L18.4 12.6" stroke="#80D5CB" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            <rect x="14.75" y="18.5" width="2.5" height="4" rx="1" fill="#FFFFFF" />
          </svg>
          <div>
            <h1 className="font-headline text-headline-lg text-light-on-surface leading-tight">
              WebCompliance Scanner
            </h1>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Local-First HIPAA &amp; GDPR Compliance Assessment Platform
            </p>
          </div>
        </div>

        {authUser ? (
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
            <div className="flex items-center gap-gutter-sm text-light-secondary">
              <UserCheck className="w-5 h-5" aria-hidden="true" />
              <h2 className="font-headline text-headline-md text-light-on-surface">
                Signed in as {authUser.full_name}
              </h2>
            </div>

            {successMsg ? (
              <div
                role="status"
                className="p-gutter-sm rounded bg-success-container text-on-success-container font-body text-body-sm flex items-start gap-2"
              >
                <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
                <span>{successMsg}</span>
              </div>
            ) : null}

            {errorMsg ? (
              <div
                role="alert"
                className="p-gutter-sm rounded bg-light-error-container text-light-on-error-container font-body text-body-sm flex items-start gap-2"
              >
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
                <span>{errorMsg}</span>
              </div>
            ) : null}

            <div className="p-gutter-sm rounded bg-light-surface-container-low border border-border-subtle font-mono text-mono-sm text-light-on-surface-variant flex flex-col gap-1">
              <span>Email: {authUser.email}</span>
              <span>Username: {authUser.username} · Role: {authUser.role}</span>
              <span>
                Email Verification:{' '}
                <strong className={authUser.is_verified ? 'text-success' : 'text-warning'}>
                  {authUser.is_verified ? 'Verified' : 'Pending Verification'}
                </strong>
              </span>
            </div>

            {!authUser.is_verified && devVerifyToken ? (
              <div className="p-gutter-md rounded border border-light-secondary/40 bg-light-secondary-container/40 flex flex-col gap-gutter-sm">
                <div className="font-body text-label-md text-light-on-surface flex items-center gap-1.5">
                  <MailCheck className="w-4 h-4 text-light-secondary" aria-hidden="true" />
                  <span>Local Development Email Verification</span>
                </div>
                <p className="font-body text-body-sm text-light-on-surface-variant">
                  Email verification is not auto-confirmed. Use the local development token below to complete verification:
                </p>
                <input
                  type="text"
                  aria-label="Verification token"
                  value={manualVerifyToken}
                  onChange={(e) => setManualVerifyToken(e.target.value)}
                  className="w-full px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-mono-sm"
                />
                <button
                  type="button"
                  onClick={() => void handleVerifyToken(manualVerifyToken)}
                  className="self-start px-gutter-md py-gutter-xs rounded bg-light-secondary text-light-on-secondary font-body text-label-md"
                >
                  Verify Email Now
                </button>
              </div>
            ) : null}

            <div className="flex flex-wrap items-center gap-gutter-sm">
              <button
                type="button"
                onClick={() => navigate(intendedDestination, { replace: true })}
                className="px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container"
              >
                Continue to Dashboard
              </button>
              <Link
                to={ROUTES.PROFILE}
                className="px-gutter-md py-gutter-sm rounded border border-light-outline-variant font-body text-label-md text-light-on-surface hover:bg-light-surface-container"
              >
                Profile &amp; Sessions
              </Link>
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
            noValidate
            className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md"
          >
            <div className="flex gap-gutter-xs border-b border-border-subtle pb-gutter-sm">
              <button
                type="button"
                onClick={() => {
                  setMode('login');
                  setErrorMsg(null);
                  setSuccessMsg(null);
                }}
                className={`px-gutter-md py-1.5 rounded font-body text-label-md transition-colors ${
                  mode === 'login'
                    ? 'bg-light-primary text-light-on-primary'
                    : 'text-light-on-surface-variant hover:bg-light-surface-container'
                }`}
              >
                Sign In
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode('register');
                  setErrorMsg(null);
                  setSuccessMsg(null);
                }}
                className={`px-gutter-md py-1.5 rounded font-body text-label-md transition-colors ${
                  mode === 'register'
                    ? 'bg-light-primary text-light-on-primary'
                    : 'text-light-on-surface-variant hover:bg-light-surface-container'
                }`}
              >
                Create Account
              </button>
            </div>

            {errorMsg ? (
              <div
                role="alert"
                className="p-gutter-sm rounded bg-light-error-container text-light-on-error-container font-body text-body-sm flex items-start gap-2"
              >
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
                <span>{errorMsg}</span>
              </div>
            ) : null}

            {mode === 'register' ? (
              <div className="flex flex-col gap-1">
                <label htmlFor="auth-fullname" className="font-body text-label-md text-light-on-surface">
                  Full Name <span className="text-light-error">*</span>
                </label>
                <input
                  id="auth-fullname"
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Jane Doe"
                  required
                  className="px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md text-light-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary"
                />
              </div>
            ) : null}

            <div className="flex flex-col gap-1">
              <label htmlFor="auth-email" className="font-body text-label-md text-light-on-surface">
                Email Address <span className="text-light-error">*</span>
              </label>
              <input
                id="auth-email"
                type={mode === 'register' ? 'email' : 'text'}
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="auditor@organization.org"
                required
                className="px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md text-light-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary"
              />
            </div>

            {mode === 'register' ? (
              <div className="flex flex-col gap-1">
                <label htmlFor="auth-username" className="font-body text-label-md text-light-on-surface">
                  Username <span className="font-normal text-light-on-surface-variant">(optional)</span>
                </label>
                <input
                  id="auth-username"
                  type="text"
                  autoComplete="username"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="auditor_jane"
                  className="px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md text-light-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary"
                />
              </div>
            ) : null}

            <div className="flex flex-col gap-1">
              <label htmlFor="auth-password" className="font-body text-label-md text-light-on-surface">
                Password <span className="text-light-error">*</span>
              </label>
              <div className="relative">
                <input
                  id="auth-password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete={mode === 'register' ? 'new-password' : 'current-password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  className="w-full pr-10 px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md text-light-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((s) => !s)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-light-on-surface-variant hover:text-light-on-surface"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              {mode === 'register' ? (
                <ul className="mt-1 grid grid-cols-1 sm:grid-cols-2 gap-1 text-[11px] font-body">
                  {PASSWORD_RULES.map((rule) => {
                    const ok = rule.test(password);
                    return (
                      <li
                        key={rule.label}
                        className={ok ? 'text-success font-semibold' : 'text-light-on-surface-variant'}
                      >
                        {ok ? '✓' : '•'} {rule.label}
                      </li>
                    );
                  })}
                </ul>
              ) : null}
            </div>

            {mode === 'register' ? (
              <>
                <div className="flex flex-col gap-1">
                  <label htmlFor="auth-confirm-password" className="font-body text-label-md text-light-on-surface">
                    Confirm Password <span className="text-light-error">*</span>
                  </label>
                  <div className="relative">
                    <input
                      id="auth-confirm-password"
                      type={showConfirmPassword ? 'text' : 'password'}
                      autoComplete="new-password"
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      required
                      className="w-full pr-10 px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md text-light-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary"
                    />
                    <button
                      type="button"
                      onClick={() => setShowConfirmPassword((s) => !s)}
                      aria-label={showConfirmPassword ? 'Hide confirm password' : 'Show confirm password'}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 text-light-on-surface-variant hover:text-light-on-surface"
                    >
                      {showConfirmPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                </div>

                <label className="flex items-start gap-2.5 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={termsAccepted}
                    onChange={(e) => setTermsAccepted(e.target.checked)}
                    className="mt-0.5 rounded border-light-outline text-light-primary focus:ring-light-primary"
                  />
                  <span className="font-body text-body-sm text-light-on-surface-variant">
                    I accept the platform{' '}
                    <strong className="text-light-on-surface">Terms of Service</strong> and{' '}
                    <strong className="text-light-on-surface">Privacy Policy</strong>, and confirm I will only assess authorized targets.
                  </span>
                </label>
              </>
            ) : null}

            <button
              type="submit"
              disabled={isSubmitting}
              className="inline-flex items-center justify-center gap-1.5 px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container disabled:opacity-60"
            >
              <Lock className="w-4 h-4" aria-hidden="true" />
              <span>
                {isSubmitting
                  ? 'Processing...'
                  : mode === 'register'
                    ? 'Create Account & Sign In'
                    : 'Sign In'}
              </span>
            </button>

            <div className="pt-gutter-xs border-t border-border-subtle flex items-center gap-2 font-body text-body-sm text-light-on-surface-variant">
              <ShieldCheck className="w-4 h-4 text-light-secondary shrink-0" aria-hidden="true" />
              <span>
                Sessions use HttpOnly SameSite cookies with CSRF protection and server-side revocation. No credentials are saved in localStorage.
              </span>
            </div>
          </form>
        )}
      </div>
    </div>
  );
};
