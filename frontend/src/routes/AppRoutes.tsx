import React from 'react';
import { Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom';
import { ErrorState } from '../components/common/ErrorState';
import { LoadingState } from '../components/common/LoadingState';
import { AppLayout } from '../components/layout/AppLayout';
import { ROUTES } from '../constants/routes';
import { useAppState } from '../context/AppStateContext';
import { AlertsPage } from '../pages/Alerts/AlertsPage';
import { ApplicabilityPage } from '../pages/Applicability/ApplicabilityPage';
import { AuthPage } from '../pages/Auth/AuthPage';
import { DashboardPage } from '../pages/Dashboard/DashboardPage';
import { FindingsPage } from '../pages/Findings/FindingsPage';
import { GdprAssessmentPage } from '../pages/GDPR/GdprAssessmentPage';
import { GovernancePage } from '../pages/Governance/GovernancePage';
import { HelpPage } from '../pages/Help/HelpPage';
import { HipaaAssessmentPage } from '../pages/HIPAA/HipaaAssessmentPage';
import { ProfilePage } from '../pages/Profile/ProfilePage';
import { ProjectsPage } from '../pages/Projects/ProjectsPage';
import { ReportsPage } from '../pages/Reports/ReportsPage';
import { ScanHistoryPage } from '../pages/ScanHistory/ScanHistoryPage';
import { NewScanPage } from '../pages/Scanner/NewScanPage';
import { ScanExecutionPage } from '../pages/Scanner/ScanExecutionPage';
import { SchedulesAndRetestsPage } from '../pages/Schedules/SchedulesAndRetestsPage';
import { SearchHistoryPage } from '../pages/SearchHistory/SearchHistoryPage';
import { SecurityAssessmentPage } from '../pages/Security/SecurityAssessmentPage';
import { SettingsPage } from '../pages/Settings/SettingsPage';
import { apiConfig } from '../services/apiClient';

class AppErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { hasError: boolean; message: string }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false, message: '' };
  }

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, message: error.message || 'Unexpected rendering error.' };
  }

  render() {
    if (this.state.hasError) {
      return (
        <ErrorState
          message={this.state.message}
          onRetry={() => this.setState({ hasError: false, message: '' })}
        />
      );
    }
    return this.props.children;
  }
}

const ProtectedShell: React.FC = () => {
  const location = useLocation();
  const { authStatus } = useAppState();

  if (!apiConfig.useMockData) {
    if (authStatus === 'checking') {
      return (
        <div className="min-h-screen bg-light-surface flex items-center justify-center p-gutter-lg">
          <LoadingState message="Verifying authenticated session..." />
        </div>
      );
    }
    if (authStatus !== 'authenticated') {
      return <Navigate to={ROUTES.LOGIN} state={{ from: location }} replace />;
    }
  }

  return (
    <AppLayout>
      <Outlet />
    </AppLayout>
  );
};

export const AppRoutes: React.FC = () => {
  return (
    <AppErrorBoundary>
      <Routes>
        {/* Public Auth Routes (accessible without authentication) */}
        <Route path={ROUTES.LOGIN} element={<AuthPage initialMode="login" />} />
        <Route path={ROUTES.REGISTER} element={<AuthPage initialMode="register" />} />
        <Route path={ROUTES.AUTH} element={<AuthPage />} />

        {/* Protected Assessment & Account Routes */}
        <Route element={<ProtectedShell />}>
          <Route path={ROUTES.DASHBOARD} element={<DashboardPage />} />
          <Route path={ROUTES.PROJECTS} element={<ProjectsPage />} />
          <Route path={ROUTES.APPLICABILITY} element={<ApplicabilityPage />} />
          <Route path={ROUTES.NEW_SCAN} element={<NewScanPage />} />
          <Route path={ROUTES.SCAN_EXECUTION} element={<ScanExecutionPage />} />
          <Route path={ROUTES.SCAN_HISTORY} element={<ScanHistoryPage />} />
          <Route path={ROUTES.SEARCH_HISTORY} element={<SearchHistoryPage />} />
          <Route path={ROUTES.SCHEDULES} element={<SchedulesAndRetestsPage />} />
          <Route path={ROUTES.HIPAA} element={<HipaaAssessmentPage />} />
          <Route path={ROUTES.GDPR} element={<GdprAssessmentPage />} />
          <Route path={ROUTES.SECURITY} element={<SecurityAssessmentPage />} />
          <Route path={ROUTES.GOVERNANCE} element={<GovernancePage />} />
          <Route path={ROUTES.FINDINGS} element={<FindingsPage />} />
          <Route path={ROUTES.ALERTS} element={<AlertsPage />} />
          <Route path={ROUTES.REPORTS} element={<ReportsPage />} />
          <Route path={ROUTES.PROFILE} element={<ProfilePage />} />
          <Route path={ROUTES.SETTINGS} element={<SettingsPage />} />
          <Route path={ROUTES.HELP} element={<HelpPage />} />
          <Route path="*" element={<Navigate to={ROUTES.DASHBOARD} replace />} />
        </Route>
      </Routes>
    </AppErrorBoundary>
  );
};
