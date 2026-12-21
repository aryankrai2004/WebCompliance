import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  Laptop,
  MailCheck,
  ShieldAlert,
  Trash2,
  UserCog,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { ConfirmationDialog } from '../../components/common/ConfirmationDialog';
import { FormInput } from '../../components/common/FormInput';
import { FormSelect } from '../../components/common/FormSelect';
import { PageHeader } from '../../components/common/PageHeader';
import { ROUTES } from '../../constants/routes';
import { useAppState } from '../../context/AppStateContext';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { authService } from '../../services/authService';
import type { AuthSessionRecord } from '../../types/compliance';

export const ProfilePage: React.FC = () => {
  useDocumentTitle('User Profile & Sessions');
  const navigate = useNavigate();
  const { authUser, refreshAuthUser, logout } = useAppState();

  const [fullName, setFullName] = useState(authUser?.full_name ?? '');
  const [email, setEmail] = useState(authUser?.email ?? '');
  const [retentionDays, setRetentionDays] = useState<string>(
    authUser?.search_history_retention_days ? String(authUser.search_history_retention_days) : '0',
  );
  const [profileSaving, setProfileSaving] = useState(false);

  const [verifyTokenInput, setVerifyTokenInput] = useState('');
  const [devVerifyToken, setDevVerifyToken] = useState<string | null>(null);

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmNewPassword, setConfirmNewPassword] = useState('');
  const [showPasswords, setShowPasswords] = useState(false);
  const [passwordSaving, setPasswordSaving] = useState(false);

  const [sessions, setSessions] = useState<AuthSessionRecord[]>([]);
  const [sessionsLoading, setSessionsLoading] = useState(false);

  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [deletePassword, setDeletePassword] = useState('');
  const [deleteConfirmText, setDeleteConfirmText] = useState('');
  const [deletingAccount, setDeletingAccount] = useState(false);

  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const loadSessions = useCallback(async () => {
    setSessionsLoading(true);
    try {
      const res = await authService.listSessions();
      setSessions(res.items);
    } catch {
      // ignore
    } finally {
      setSessionsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (authUser) {
      setFullName(authUser.full_name);
      setEmail(authUser.email);
      setRetentionDays(
        authUser.search_history_retention_days ? String(authUser.search_history_retention_days) : '0',
      );
    }
  }, [authUser]);

  useEffect(() => {
    void loadSessions();
  }, [loadSessions]);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    setProfileSaving(true);
    try {
      const res = await authService.updateProfile({
        full_name: fullName.trim(),
        email: email.trim().toLowerCase(),
        search_history_retention_days: Number(retentionDays) as 0 | 7 | 30 | 90,
      });
      await refreshAuthUser();
      if (res.dev_verification_token) {
        setDevVerifyToken(res.dev_verification_token);
        setVerifyTokenInput(res.dev_verification_token);
        setFeedback({
          type: 'success',
          text: 'Profile updated. Email verification reset to pending until you verify the new email address.',
        });
      } else {
        setFeedback({ type: 'success', text: 'Profile and search retention preferences saved.' });
      }
    } catch (err) {
      setFeedback({
        type: 'error',
        text: err instanceof Error ? err.message : 'Unable to update profile.',
      });
    } finally {
      setProfileSaving(false);
    }
  };

  const handleResendVerification = async () => {
    setFeedback(null);
    try {
      const res = await authService.resendVerification();
      if (res.dev_verification_token) {
        setDevVerifyToken(res.dev_verification_token);
        setVerifyTokenInput(res.dev_verification_token);
      }
      setFeedback({
        type: 'success',
        text: res.dev_verification_token
          ? 'Local verification token generated below.'
          : 'Verification request processed.',
      });
    } catch (err) {
      setFeedback({
        type: 'error',
        text: err instanceof Error ? err.message : 'Could not issue verification token.',
      });
    }
  };

  const handleVerifyEmail = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    try {
      await authService.verifyEmail(verifyTokenInput.trim());
      await refreshAuthUser();
      setDevVerifyToken(null);
      setVerifyTokenInput('');
      setFeedback({ type: 'success', text: 'Email address verified successfully.' });
    } catch (err) {
      setFeedback({
        type: 'error',
        text: err instanceof Error ? err.message : 'Invalid verification token.',
      });
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    if (newPassword !== confirmNewPassword) {
      setFeedback({ type: 'error', text: 'New password confirmation does not match.' });
      return;
    }
    setPasswordSaving(true);
    try {
      await authService.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
        confirm_new_password: confirmNewPassword,
      });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmNewPassword('');
      await refreshAuthUser();
      await loadSessions();
      setFeedback({
        type: 'success',
        text: 'Password updated. All other active sessions were revoked and your current session rotated.',
      });
    } catch (err) {
      setFeedback({
        type: 'error',
        text: err instanceof Error ? err.message : 'Unable to change password.',
      });
    } finally {
      setPasswordSaving(false);
    }
  };

  const handleRevokeSession = async (sessionId: string, isCurrent: boolean) => {
    setFeedback(null);
    try {
      await authService.revokeSession(sessionId);
      if (isCurrent) {
        await logout();
        navigate(ROUTES.LOGIN, { replace: true });
        return;
      }
      await loadSessions();
      setFeedback({ type: 'success', text: `Revoked session ${sessionId}.` });
    } catch (err) {
      setFeedback({
        type: 'error',
        text: err instanceof Error ? err.message : 'Failed to revoke session.',
      });
    }
  };

  const handleRevokeOthers = async () => {
    setFeedback(null);
    try {
      const res = await authService.revokeOtherSessions();
      await loadSessions();
      setFeedback({
        type: 'success',
        text: `Revoked ${res.revoked_count} other active session(s).`,
      });
    } catch (err) {
      setFeedback({
        type: 'error',
        text: err instanceof Error ? err.message : 'Failed to revoke other sessions.',
      });
    }
  };

  const handleConfirmDeleteAccount = async () => {
    setFeedback(null);
    setDeletingAccount(true);
    try {
      await authService.deleteAccount({
        password: deletePassword,
        confirmation_text: deleteConfirmText,
      });
      setDeleteDialogOpen(false);
      await logout();
      navigate(ROUTES.LOGIN, { replace: true });
    } catch (err) {
      setFeedback({
        type: 'error',
        text: err instanceof Error ? err.message : 'Unable to delete account.',
      });
      setDeleteDialogOpen(false);
    } finally {
      setDeletingAccount(false);
    }
  };

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="User Profile & Account Security"
        subtitle="Manage your profile, email verification, password credentials, active device sessions, and personal data retention."
      />

      {feedback ? (
        <div
          role={feedback.type === 'error' ? 'alert' : 'status'}
          className={`px-gutter-md py-gutter-sm rounded flex items-center gap-2 font-body text-body-md ${
            feedback.type === 'success'
              ? 'bg-success-container text-on-success-container'
              : 'bg-light-error-container text-light-on-error-container'
          }`}
        >
          {feedback.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 shrink-0" />
          ) : (
            <ShieldAlert className="w-4 h-4 shrink-0" />
          )}
          <span>{feedback.text}</span>
        </div>
      ) : null}

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-gutter-lg items-start">
        {/* Profile Details & Edit */}
        <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
          <div className="flex items-center justify-between border-b border-border-subtle pb-gutter-sm">
            <div className="flex items-center gap-2">
              <UserCog className="w-5 h-5 text-light-primary" aria-hidden="true" />
              <h2 className="font-headline text-headline-md text-light-on-surface">
                Profile &amp; Preferences
              </h2>
            </div>
            <span
              className={`px-2 py-0.5 rounded-full font-body text-label-sm ${
                authUser?.is_verified
                  ? 'bg-success-container text-on-success-container'
                  : 'bg-warning-container text-on-warning-container'
              }`}
            >
              {authUser?.is_verified ? 'Email Verified' : 'Unverified Email'}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-gutter-sm p-gutter-sm rounded bg-light-surface-container-low border border-border-subtle font-mono text-mono-sm text-light-on-surface-variant">
            <div>Username: {authUser?.username ?? '-'}</div>
            <div>Role: {authUser?.role ?? '-'}</div>
            <div>Status: {authUser?.is_active ? 'Active' : 'Inactive'}</div>
            <div>Created: {authUser?.created_at?.slice(0, 16).replace('T', ' ') ?? '-'}</div>
            <div className="col-span-2">
              Last Login: {authUser?.last_login_at ? authUser.last_login_at.slice(0, 16).replace('T', ' ') : 'First session'}
            </div>
          </div>

          <form onSubmit={(e) => void handleSaveProfile(e)} className="flex flex-col gap-gutter-md">
            <FormInput
              label="Full Name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              required
            />
            <FormInput
              label="Email Address"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              helperText="Changing your email address marks it unverified until re-confirmed."
              required
            />
            <FormSelect
              label="Search History Retention Policy"
              value={retentionDays}
              onChange={(e) => setRetentionDays(e.target.value)}
              options={[
                { value: '0', label: 'Keep history until manually deleted' },
                { value: '7', label: 'Automatically delete after 7 days' },
                { value: '30', label: 'Automatically delete after 30 days' },
                { value: '90', label: 'Automatically delete after 90 days' },
              ]}
            />
            <button
              type="submit"
              disabled={profileSaving}
              className="self-start px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container disabled:opacity-60"
            >
              {profileSaving ? 'Saving...' : 'Save Profile Changes'}
            </button>
          </form>

          {!authUser?.is_verified ? (
            <form
              onSubmit={(e) => void handleVerifyEmail(e)}
              className="mt-gutter-xs p-gutter-md rounded border border-border-subtle bg-light-surface-container-low flex flex-col gap-gutter-sm"
            >
              <div className="flex items-center justify-between">
                <span className="font-body text-label-md text-light-on-surface flex items-center gap-1.5">
                  <MailCheck className="w-4 h-4 text-light-secondary" />
                  <span>Complete Email Verification</span>
                </span>
                <button
                  type="button"
                  onClick={() => void handleResendVerification()}
                  className="font-body text-label-sm text-light-tertiary hover:underline"
                >
                  Issue Dev Token
                </button>
              </div>
              {devVerifyToken ? (
                <div className="font-mono text-mono-sm text-light-on-surface-variant break-all">
                  Local dev token: {devVerifyToken}
                </div>
              ) : null}
              <div className="flex gap-gutter-sm">
                <input
                  type="text"
                  value={verifyTokenInput}
                  onChange={(e) => setVerifyTokenInput(e.target.value)}
                  placeholder="Paste verification token..."
                  className="flex-1 px-3 py-1.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-mono-sm"
                />
                <button
                  type="submit"
                  className="px-gutter-md py-1.5 rounded bg-light-secondary text-light-on-secondary font-body text-label-md"
                >
                  Verify Email
                </button>
              </div>
            </form>
          ) : null}
        </section>

        {/* Change Password */}
        <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
          <div className="flex items-center justify-between border-b border-border-subtle pb-gutter-sm">
            <div className="flex items-center gap-2">
              <KeyRound className="w-5 h-5 text-light-tertiary" aria-hidden="true" />
              <h2 className="font-headline text-headline-md text-light-on-surface">
                Change Password
              </h2>
            </div>
            <button
              type="button"
              onClick={() => setShowPasswords((s) => !s)}
              className="inline-flex items-center gap-1 font-body text-label-sm text-light-on-surface-variant hover:text-light-on-surface"
            >
              {showPasswords ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              <span>{showPasswords ? 'Hide' : 'Show'}</span>
            </button>
          </div>

          <form onSubmit={(e) => void handleChangePassword(e)} className="flex flex-col gap-gutter-md">
            <FormInput
              label="Current Password"
              type={showPasswords ? 'text' : 'password'}
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              required
            />
            <FormInput
              label="New Password"
              type={showPasswords ? 'text' : 'password'}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              helperText="Minimum 10 characters with uppercase, lowercase, digit, and special character."
              required
            />
            <FormInput
              label="Confirm New Password"
              type={showPasswords ? 'text' : 'password'}
              value={confirmNewPassword}
              onChange={(e) => setConfirmNewPassword(e.target.value)}
              required
            />
            <button
              type="submit"
              disabled={passwordSaving}
              className="self-start px-gutter-md py-gutter-sm rounded bg-light-tertiary text-light-on-tertiary font-body text-label-lg disabled:opacity-60"
            >
              {passwordSaving ? 'Updating...' : 'Update Password & Rotate Session'}
            </button>
          </form>
        </section>
      </div>

      {/* Active Sessions */}
      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
        <div className="flex flex-wrap items-center justify-between gap-gutter-sm border-b border-border-subtle pb-gutter-sm">
          <div className="flex items-center gap-2">
            <Laptop className="w-5 h-5 text-light-secondary" aria-hidden="true" />
            <div>
              <h2 className="font-headline text-headline-md text-light-on-surface">
                Active &amp; Recent Device Sessions
              </h2>
              <p className="font-body text-body-sm text-light-on-surface-variant">
                Review active sign-ins and revoke compromised or unused devices immediately.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => void handleRevokeOthers()}
            className="px-gutter-md py-gutter-xs rounded border border-light-outline-variant font-body text-label-md text-light-on-surface hover:bg-light-surface-container"
          >
            Revoke All Other Sessions
          </button>
        </div>

        {sessionsLoading ? (
          <p className="font-body text-body-sm text-light-on-surface-variant">Loading sessions...</p>
        ) : sessions.length === 0 ? (
          <p className="font-body text-body-sm text-light-on-surface-variant">No recorded sessions found.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-border-subtle font-body text-label-sm text-light-on-surface-variant uppercase">
                  <th className="py-2 pr-4">Device</th>
                  <th className="py-2 pr-4">IP Address</th>
                  <th className="py-2 pr-4">Last Activity</th>
                  <th className="py-2 pr-4">Expires</th>
                  <th className="py-2 pr-4">Status</th>
                  <th className="py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-subtle font-body text-body-sm">
                {sessions.map((s) => (
                  <tr key={s.id}>
                    <td className="py-2.5 pr-4">
                      <div className="font-semibold text-light-on-surface flex items-center gap-2">
                        <span>{s.device_name}</span>
                        {s.is_current ? (
                          <span className="px-2 py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container text-[11px]">
                            Current
                          </span>
                        ) : null}
                      </div>
                      <div className="font-mono text-[11px] text-light-on-surface-variant">{s.id}</div>
                    </td>
                    <td className="py-2.5 pr-4 font-mono text-mono-sm">{s.ip_address || '-'}</td>
                    <td className="py-2.5 pr-4 font-mono text-mono-sm">
                      {s.last_activity_at.slice(0, 16).replace('T', ' ')}
                    </td>
                    <td className="py-2.5 pr-4 font-mono text-mono-sm">
                      {s.expires_at.slice(0, 16).replace('T', ' ')}
                    </td>
                    <td className="py-2.5 pr-4">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[11px] font-bold ${
                          s.is_active
                            ? 'bg-success-container text-on-success-container'
                            : 'bg-light-surface-container text-light-on-surface-variant'
                        }`}
                      >
                        {s.is_active ? 'Active' : 'Revoked / Expired'}
                      </span>
                    </td>
                    <td className="py-2.5 text-right">
                      {s.is_active ? (
                        <button
                          type="button"
                          onClick={() => void handleRevokeSession(s.id, s.is_current)}
                          className="px-2.5 py-1 rounded border border-light-error/40 text-light-error font-body text-label-sm hover:bg-light-error-container"
                        >
                          {s.is_current ? 'Sign Out Here' : 'Revoke'}
                        </button>
                      ) : (
                        <span className="text-light-on-surface-variant text-xs">-</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Danger Zone: Delete Account */}
      <section className="bg-light-surface-container-lowest border border-light-error/40 rounded-md p-gutter-lg flex flex-col gap-gutter-sm">
        <div className="flex items-center gap-2 text-light-error">
          <AlertTriangle className="w-5 h-5" aria-hidden="true" />
          <h2 className="font-headline text-headline-md">Delete Account</h2>
        </div>
        <p className="font-body text-body-sm text-light-on-surface-variant">
          Permanently deletes your user credentials, active sessions, and personal search history.
          Compliance projects, scans, findings, uploaded evidence, and audit logs are preserved to maintain regulatory integrity.
        </p>
        <div>
          <button
            type="button"
            onClick={() => setDeleteDialogOpen(true)}
            className="inline-flex items-center gap-1.5 px-gutter-md py-gutter-sm rounded bg-light-error text-light-on-error font-body text-label-md"
          >
            <Trash2 className="w-4 h-4" aria-hidden="true" />
            <span>Delete My Account</span>
          </button>
        </div>
      </section>

      <ConfirmationDialog
        open={deleteDialogOpen}
        title="Confirm Permanent Account Deletion"
        description="This permanently removes your account, signs out all devices, and deletes your personal search history. Compliance evidence, scans, and audit records remain retained."
        confirmLabel={deletingAccount ? 'Deleting...' : 'Delete Account'}
        tone="danger"
        onCancel={() => setDeleteDialogOpen(false)}
        onConfirm={() => void handleConfirmDeleteAccount()}
      >
        <div className="flex flex-col gap-gutter-sm">
          <FormInput
            label="Current Password"
            type="password"
            value={deletePassword}
            onChange={(e) => setDeletePassword(e.target.value)}
          />
          <FormInput
            label='Type "DELETE" to confirm'
            value={deleteConfirmText}
            onChange={(e) => setDeleteConfirmText(e.target.value)}
            placeholder="DELETE"
          />
        </div>
      </ConfirmationDialog>
    </div>
  );
};
