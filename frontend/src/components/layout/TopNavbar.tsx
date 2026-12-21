import React, { useState } from 'react';
import { Bell, ChevronDown, HelpCircle, LogOut, Menu, Search, Settings, Trash2, User } from 'lucide-react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { PAGE_TITLES, ROUTES } from '../../constants/routes';
import { useAppState } from '../../context/AppStateContext';
import { PrivacyStatusIndicator } from '../common/PrivacyStatusIndicator';
import { Breadcrumbs } from './Breadcrumbs';

interface TopNavbarProps {
  onOpenMobileMenu: () => void;
}

export const TopNavbar: React.FC<TopNavbarProps> = ({ onOpenMobileMenu }) => {
  const location = useLocation();
  const navigate = useNavigate();
  const {
    authUser,
    logout,
    activeExecution,
    settings,
    systemHealth,
    notifications,
    unreadNotificationCount,
    markNotificationRead,
    markAllNotificationsRead,
    deleteNotification,
  } = useAppState();

  const [notifOpen, setNotifOpen] = useState(false);
  const [notifUnreadOnly, setNotifUnreadOnly] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);

  const pageTitle = PAGE_TITLES[location.pathname] ?? 'Compliance Workspace';

  const scanStatusLabel =
    activeExecution?.status === 'running'
      ? `Running (${activeExecution.progressPercent}%)`
      : activeExecution?.status === 'paused'
        ? 'Paused'
        : 'Idle';

  const dotColor =
    activeExecution?.status === 'running'
      ? 'bg-info'
      : activeExecution?.status === 'paused'
        ? 'bg-warning'
        : 'bg-light-secondary';

  const auditorName = authUser?.full_name || settings?.auditorName || 'Auditor';
  const initials = auditorName
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() ?? '')
    .join('');

  const handleLogoutClick = async () => {
    setProfileOpen(false);
    if (logout) {
      await logout();
    }
    navigate(ROUTES.LOGIN, { replace: true });
  };

  return (
    <header className="h-16 bg-light-surface-container-lowest border-b border-light-outline-variant px-gutter-md lg:px-gutter-lg flex items-center justify-between gap-gutter-md sticky top-0 z-30">
      <div className="flex items-center gap-gutter-sm min-w-0">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
          className="lg:hidden inline-flex items-center justify-center w-9 h-9 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface hover:bg-light-surface-container"
        >
          <Menu className="w-4 h-4" aria-hidden="true" />
        </button>
        <Breadcrumbs currentLabel={pageTitle} />
      </div>

      <div className="flex items-center gap-gutter-sm md:gap-gutter-md shrink-0">
        <div className="hidden md:block">
          <PrivacyStatusIndicator
            localPrivacyEnabled={settings?.localPrivacyModeEnabled ?? true}
            hostFirewallVerified={settings?.hostFirewallVerified ?? false}
          />
        </div>

        <div className="hidden xl:flex items-center gap-gutter-md px-gutter-sm py-gutter-xs rounded bg-light-surface-container-low border border-border-subtle">
          <Link
            to={activeExecution ? ROUTES.SCAN_EXECUTION : ROUTES.NEW_SCAN}
            className="inline-flex items-center gap-gutter-xs font-body text-body-sm text-light-on-surface-variant hover:text-light-on-surface"
          >
            <span
              role="status"
              aria-label={`Scan Status: ${scanStatusLabel}`}
              className={`inline-block w-2 h-2 rounded-full ${dotColor}`}
            />
            <span>Scan Status: {scanStatusLabel}</span>
          </Link>
          <span className="text-light-outline-variant" aria-hidden="true">
            |
          </span>
          <span className="font-mono text-mono-sm text-light-on-surface-variant">
            {systemHealth?.backendReachable ? 'System: Local API OK' : 'System: Standalone UI'}
          </span>
        </div>

        {/* Notifications Popover */}
        <div className="relative">
          <button
            type="button"
            onClick={() => {
              setNotifOpen((o) => !o);
              setProfileOpen(false);
            }}
            aria-label="View notifications"
            aria-expanded={notifOpen}
            className="relative inline-flex items-center justify-center w-9 h-9 bg-light-surface-container-lowest text-light-on-surface-variant border border-light-outline-variant rounded transition-colors duration-state-change hover:bg-light-surface-container hover:text-light-on-surface"
          >
            <Bell className="w-4 h-4" aria-hidden="true" />
            {unreadNotificationCount > 0 ? (
              <span
                className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-light-primary"
                aria-hidden="true"
              />
            ) : null}
          </button>

          {notifOpen ? (
            <div className="absolute right-0 mt-2 w-96 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-sm z-40 shadow-md">
              <div className="flex items-center justify-between border-b border-border-subtle pb-gutter-xs">
                <span className="font-headline text-headline-sm text-light-on-surface">
                  Notifications ({unreadNotificationCount} unread)
                </span>
                <div className="flex items-center gap-gutter-sm">
                  <button
                    type="button"
                    onClick={() => setNotifUnreadOnly((u) => !u)}
                    className="font-body text-label-sm text-light-tertiary hover:underline"
                  >
                    {notifUnreadOnly ? 'Show all' : 'Unread only'}
                  </button>
                  <button
                    type="button"
                    onClick={() => void markAllNotificationsRead()}
                    className="font-body text-label-sm text-light-secondary hover:underline"
                  >
                    Mark all read
                  </button>
                </div>
              </div>
              <div className="flex flex-col gap-gutter-sm max-h-80 overflow-y-auto">
                {(notifUnreadOnly ? notifications.filter((n) => !n.read) : notifications).length === 0 ? (
                  <p className="font-body text-body-sm text-light-on-surface-variant py-gutter-md text-center">
                    No notifications to display.
                  </p>
                ) : (
                  (notifUnreadOnly ? notifications.filter((n) => !n.read) : notifications).map((n) => (
                    <div
                      key={n.id}
                      className={`p-gutter-sm rounded border flex flex-col gap-1 ${
                        n.read
                          ? 'bg-light-surface-container-lowest border-border-subtle opacity-80'
                          : 'bg-light-surface-container-low border-light-primary/30'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <button
                          type="button"
                          onClick={() => {
                            if (!n.read) void markNotificationRead(n.id);
                            if (n.relatedUrl) {
                              setNotifOpen(false);
                              navigate(n.relatedUrl);
                            }
                          }}
                          className="text-left font-body text-label-md text-light-on-surface hover:underline"
                        >
                          {n.title}
                        </button>
                        <button
                          type="button"
                          aria-label={`Delete notification ${n.title}`}
                          onClick={() => void deleteNotification(n.id)}
                          className="text-light-on-surface-variant hover:text-light-error shrink-0"
                        >
                          <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                        </button>
                      </div>
                      <p className="font-body text-body-sm text-light-on-surface-variant">
                        {n.message ?? n.detail}
                      </p>
                      <div className="flex items-center justify-between font-mono text-mono-sm text-light-on-surface-variant mt-0.5">
                        <span>{n.createdAt ?? n.timestamp}</span>
                        {!n.read ? (
                          <button
                            type="button"
                            onClick={() => void markNotificationRead(n.id)}
                            className="font-body text-label-sm text-light-secondary hover:underline"
                          >
                            Mark read
                          </button>
                        ) : null}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          ) : null}
        </div>

        {/* Profile Dropdown */}
        <div className="relative">
          <button
            type="button"
            onClick={() => {
              setProfileOpen((o) => !o);
              setNotifOpen(false);
            }}
            aria-expanded={profileOpen}
            className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-surface-container transition-colors duration-state-change"
          >
            <span className="w-6 h-6 rounded-full bg-light-tertiary text-light-on-tertiary flex items-center justify-center font-headline text-label-sm">
              {initials || 'AU'}
            </span>
            <span className="hidden sm:inline font-body text-label-md text-light-on-surface">
              {authUser?.full_name || 'Auditor'}
            </span>
            <ChevronDown className="w-4 h-4 text-light-on-surface-variant" aria-hidden="true" />
          </button>

          {profileOpen ? (
            <div className="absolute right-0 mt-2 w-60 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-xs flex flex-col z-40 shadow-md">
              <div className="px-gutter-sm py-gutter-xs border-b border-border-subtle">
                <div className="font-body text-label-md text-light-on-surface truncate">{auditorName}</div>
                <div className="font-body text-body-sm text-light-on-surface-variant truncate">
                  {authUser?.email || settings?.organizationName}
                </div>
              </div>
              <Link
                to={ROUTES.PROFILE}
                onClick={() => setProfileOpen(false)}
                className="flex items-center gap-gutter-sm px-gutter-sm py-gutter-sm rounded font-body text-body-md text-light-on-surface hover:bg-light-surface-container"
              >
                <User className="w-4 h-4 text-light-on-surface-variant" aria-hidden="true" />
                <span>Profile</span>
              </Link>
              <Link
                to={ROUTES.SETTINGS}
                onClick={() => setProfileOpen(false)}
                className="flex items-center gap-gutter-sm px-gutter-sm py-gutter-sm rounded font-body text-body-md text-light-on-surface hover:bg-light-surface-container"
              >
                <Settings className="w-4 h-4 text-light-on-surface-variant" aria-hidden="true" />
                <span>Account Settings</span>
              </Link>
              <Link
                to={ROUTES.SEARCH_HISTORY}
                onClick={() => setProfileOpen(false)}
                className="flex items-center gap-gutter-sm px-gutter-sm py-gutter-sm rounded font-body text-body-md text-light-on-surface hover:bg-light-surface-container"
              >
                <Search className="w-4 h-4 text-light-on-surface-variant" aria-hidden="true" />
                <span>Search History</span>
              </Link>
              <Link
                to={ROUTES.HELP}
                onClick={() => setProfileOpen(false)}
                className="flex items-center gap-gutter-sm px-gutter-sm py-gutter-sm rounded font-body text-body-md text-light-on-surface hover:bg-light-surface-container"
              >
                <HelpCircle className="w-4 h-4 text-light-on-surface-variant" aria-hidden="true" />
                <span>Help &amp; Documentation</span>
              </Link>
              {authUser ? (
                <button
                  type="button"
                  onClick={() => void handleLogoutClick()}
                  className="flex items-center gap-gutter-sm px-gutter-sm py-gutter-sm rounded font-body text-body-md text-light-error hover:bg-light-error-container text-left border-t border-border-subtle mt-1 pt-2"
                >
                  <LogOut className="w-4 h-4" aria-hidden="true" />
                  <span>Logout</span>
                </button>
              ) : null}
            </div>
          ) : null}
        </div>
      </div>
    </header>
  );
};
