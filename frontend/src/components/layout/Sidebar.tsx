import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  Activity,
  BellRing,
  CalendarClock,
  ClipboardCheck,
  FileCheck2,
  FileText,
  FolderKanban,
  Gavel,
  HelpCircle,
  History,
  LayoutDashboard,
  Lock,
  PanelLeftClose,
  PanelLeftOpen,
  Radar,
  Scale,
  Search,
  Settings,
  ShieldAlert,
  ShieldCheck,
  User,
  X,
} from 'lucide-react';
import { ROUTES } from '../../constants/routes';
import { useAppState } from '../../context/AppStateContext';

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
}) => {
  const { openFindingsCount, openAlertsCount, activeExecution, settings, authUser } = useAppState();

  const assessmentNav = [
    { to: ROUTES.DASHBOARD, label: 'Dashboard', icon: LayoutDashboard, end: true },
    { to: ROUTES.PROJECTS, label: 'Projects & Scope', icon: FolderKanban, end: false },
    { to: ROUTES.APPLICABILITY, label: 'Applicability', icon: Scale, end: false },
    { to: ROUTES.NEW_SCAN, label: 'New Website Scan', icon: Radar, end: false },
    ...(activeExecution
      ? [{ to: ROUTES.SCAN_EXECUTION, label: 'Scan Execution', icon: Activity, end: false }]
      : []),
    { to: ROUTES.SCAN_HISTORY, label: 'Scan History', icon: History, end: false },
    { to: ROUTES.SEARCH_HISTORY, label: 'Search History', icon: Search, end: false },
    { to: ROUTES.SCHEDULES, label: 'Schedules & Retests', icon: CalendarClock, end: false },
    { to: ROUTES.HIPAA, label: 'HIPAA Assessment', icon: ShieldCheck, end: false },
    { to: ROUTES.GDPR, label: 'GDPR Assessment', icon: Gavel, end: false },
    { to: ROUTES.SECURITY, label: 'Security & API', icon: Lock, end: false },
    { to: ROUTES.GOVERNANCE, label: 'Manual Evidence & DSAR', icon: FileCheck2, end: false },
    {
      to: ROUTES.FINDINGS,
      label: 'Findings & Evidence',
      icon: ClipboardCheck,
      end: false,
      badge: openFindingsCount,
    },
    {
      to: ROUTES.ALERTS,
      label: 'Security Alerts',
      icon: BellRing,
      end: false,
      badge: openAlertsCount,
    },
    { to: ROUTES.REPORTS, label: 'Reports', icon: FileText, end: false },
  ];

  const systemNav = [
    { to: ROUTES.PROFILE, label: authUser ? `Profile (${authUser.username})` : 'Profile & Sessions', icon: User, end: false },
    { to: ROUTES.AUTH, label: authUser ? 'Account Session' : 'Sign In / Register', icon: Lock, end: false },
    { to: ROUTES.SETTINGS, label: 'Settings & Privacy', icon: Settings, end: false },
    { to: ROUTES.HELP, label: 'Help & Documentation', icon: HelpCircle, end: false },
  ];

  const localPrivacyOn = settings?.localPrivacyModeEnabled ?? true;
  const hostVerified = settings?.hostFirewallVerified ?? false;
  const auditorName = authUser?.full_name || settings?.auditorName || 'Compliance Auditor';
  const initials = auditorName
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() ?? '')
    .join('');

  const sidebarContent = (
    <div className="h-full flex flex-col justify-between bg-light-surface-container-low border-r border-light-outline-variant overflow-y-auto">
      <div>
        {/* Brand Header */}
        <div className="h-16 px-gutter-md border-b border-light-outline-variant flex items-center justify-between gap-gutter-sm">
          <div className="flex items-center gap-gutter-sm min-w-0">
            <svg width="32" height="32" viewBox="0 0 32 32" fill="none" aria-hidden="true" className="shrink-0">
              <path d="M16 2.5L5 6.8V15.2C5 22.1 9.7 28.2 16 29.8C22.3 28.2 27 22.1 27 15.2V6.8L16 2.5Z" fill="#760009" />
              <path d="M16 5.2L7.5 8.5V15.1C7.5 20.6 11.1 25.5 16 26.9C20.9 25.5 24.5 20.6 24.5 15.1V8.5L16 5.2Z" fill="#FFFFFF" fillOpacity="0.12" />
              <circle cx="16" cy="14" r="4.5" stroke="#FFFFFF" strokeWidth="1.75" />
              <path d="M14 14.2L15.4 15.6L18.4 12.6" stroke="#80D5CB" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
              <rect x="14.75" y="18.5" width="2.5" height="4" rx="1" fill="#FFFFFF" />
            </svg>
            {!collapsed && (
              <div className="min-w-0">
                <div className="font-headline text-headline-sm text-light-on-surface leading-tight truncate">
                  WebCompliance
                </div>
                <div className="font-body text-body-sm text-light-on-surface-variant truncate">
                  HIPAA &amp; GDPR Scanner
                </div>
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            className="hidden lg:inline-flex items-center justify-center w-9 h-9 bg-light-surface-container-lowest text-light-on-surface-variant border border-light-outline-variant rounded hover:bg-light-surface-container hover:text-light-on-surface shrink-0"
          >
            {collapsed ? <PanelLeftOpen className="w-4 h-4" aria-hidden="true" /> : <PanelLeftClose className="w-4 h-4" aria-hidden="true" />}
          </button>

          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close navigation menu"
            className="lg:hidden inline-flex items-center justify-center w-9 h-9 bg-light-surface-container-lowest text-light-on-surface-variant border border-light-outline-variant rounded"
          >
            <X className="w-4 h-4" aria-hidden="true" />
          </button>
        </div>

        {/* Navigation Links */}
        <nav aria-label="Main Navigation" className="p-gutter-md flex flex-col gap-gutter-xs">
          {!collapsed && (
            <div className="px-gutter-sm py-gutter-xs font-body text-label-sm text-light-on-surface-variant uppercase tracking-wider">
              Assessment
            </div>
          )}

          {assessmentNav.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={onCloseMobile}
                title={collapsed ? item.label : undefined}
                className={({ isActive }) =>
                  `flex items-center justify-between gap-gutter-sm px-gutter-sm py-gutter-xs rounded font-body text-label-md transition-colors duration-state-change ${
                    isActive
                      ? 'bg-light-primary text-light-on-primary'
                      : 'text-light-on-surface-variant hover:bg-light-surface-container hover:text-light-on-surface'
                  }`
                }
              >
                <span className="flex items-center gap-gutter-sm min-w-0">
                  <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                  {!collapsed && <span className="truncate">{item.label}</span>}
                </span>
                {!collapsed && typeof item.badge === 'number' ? (
                  <span className="inline-flex items-center justify-center px-2 py-0.5 rounded-full bg-light-surface-container-high text-light-on-surface font-mono text-mono-sm tabular-nums">
                    {item.badge}
                  </span>
                ) : null}
              </NavLink>
            );
          })}

          {!collapsed ? (
            <div className="mt-gutter-sm pt-gutter-sm border-t border-border-subtle px-gutter-sm py-gutter-xs font-body text-label-sm text-light-on-surface-variant uppercase tracking-wider">
              System
            </div>
          ) : (
            <div className="my-gutter-sm border-t border-border-subtle" />
          )}

          {systemNav.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={onCloseMobile}
                title={collapsed ? item.label : undefined}
                className={({ isActive }) =>
                  `flex items-center gap-gutter-sm px-gutter-sm py-gutter-xs rounded font-body text-label-md transition-colors duration-state-change ${
                    isActive
                      ? 'bg-light-primary text-light-on-primary'
                      : 'text-light-on-surface-variant hover:bg-light-surface-container hover:text-light-on-surface'
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </NavLink>
            );
          })}
        </nav>
      </div>

      {/* Bottom Sidebar Status & User */}
      <div className="p-gutter-md border-t border-light-outline-variant flex flex-col gap-gutter-sm">
        {!collapsed && (
          <div
            className={`p-gutter-sm rounded flex flex-col gap-gutter-xs ${
              localPrivacyOn
                ? 'bg-light-secondary-container text-light-on-secondary-container'
                : 'bg-warning-container text-on-warning-container'
            }`}
          >
            <div className="flex items-center gap-gutter-xs font-body text-label-sm">
              <ShieldAlert className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
              <span>{localPrivacyOn ? 'Local Privacy Mode' : 'Privacy Mode Disabled'}</span>
            </div>
            <p className="font-body text-body-sm">
              {hostVerified
                ? 'App-level local storage active; host firewall marked verified.'
                : 'No external telemetry in app. Verify host firewall for strict air-gap isolation.'}
            </p>
          </div>
        )}

        <div className="flex items-center gap-gutter-sm min-w-0">
          <div className="w-8 h-8 rounded-full bg-light-tertiary text-light-on-tertiary flex items-center justify-center font-headline text-label-md shrink-0" aria-hidden="true">
            {initials || 'AU'}
          </div>
          {!collapsed && (
            <div className="min-w-0">
              <div className="font-body text-label-md text-light-on-surface truncate">{auditorName}</div>
              <div className="font-mono text-mono-sm text-light-on-surface-variant truncate">v2.0.0-local</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );

  return (
    <>
      <aside className={`hidden lg:block shrink-0 transition-all duration-surface-enter ${collapsed ? 'w-20' : 'w-64'}`}>
        <div className="sticky top-0 h-screen">{sidebarContent}</div>
      </aside>

      {mobileOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-light-on-surface/40" onClick={onCloseMobile} aria-hidden="true" />
          <aside className="relative z-10 w-64 max-w-[85vw] h-full">{sidebarContent}</aside>
        </div>
      ) : null}
    </>
  );
};
