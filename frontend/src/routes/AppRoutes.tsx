import React from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { ROUTES } from '../constants/routes';
import { AlertsPage } from '../pages/Alerts/AlertsPage';
import { ApplicabilityPage } from '../pages/Applicability/ApplicabilityPage';
import { AuthPage } from '../pages/Auth/AuthPage';
import { DashboardPage } from '../pages/Dashboard/DashboardPage';
import { FindingsPage } from '../pages/Findings/FindingsPage';
import { GdprAssessmentPage } from '../pages/GDPR/GdprAssessmentPage';
import { GovernancePage } from '../pages/Governance/GovernancePage';
import { HelpPage } from '../pages/Help/HelpPage';
import { HipaaAssessmentPage } from '../pages/HIPAA/HipaaAssessmentPage';
import { ProjectsPage } from '../pages/Projects/ProjectsPage';
import { ReportsPage } from '../pages/Reports/ReportsPage';
import { ScanHistoryPage } from '../pages/ScanHistory/ScanHistoryPage';
import { NewScanPage } from '../pages/Scanner/NewScanPage';
import { ScanExecutionPage } from '../pages/Scanner/ScanExecutionPage';
import { SchedulesAndRetestsPage } from '../pages/Schedules/SchedulesAndRetestsPage';
import { SecurityAssessmentPage } from '../pages/Security/SecurityAssessmentPage';
import { SettingsPage } from '../pages/Settings/SettingsPage';
import { ErrorState } from '../components/common/ErrorState';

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

export const AppRoutes: React.FC = () => {
  return (
    <AppErrorBoundary>
      <Routes>
        <Route path={ROUTES.DASHBOARD} element={<DashboardPage />} />
        <Route path={ROUTES.PROJECTS} element={<ProjectsPage />} />
        <Route path={ROUTES.APPLICABILITY} element={<ApplicabilityPage />} />
        <Route path={ROUTES.NEW_SCAN} element={<NewScanPage />} />
        <Route path={ROUTES.SCAN_EXECUTION} element={<ScanExecutionPage />} />
        <Route path={ROUTES.SCAN_HISTORY} element={<ScanHistoryPage />} />
        <Route path={ROUTES.SCHEDULES} element={<SchedulesAndRetestsPage />} />
        <Route path={ROUTES.HIPAA} element={<HipaaAssessmentPage />} />
        <Route path={ROUTES.GDPR} element={<GdprAssessmentPage />} />
        <Route path={ROUTES.SECURITY} element={<SecurityAssessmentPage />} />
        <Route path={ROUTES.GOVERNANCE} element={<GovernancePage />} />
        <Route path={ROUTES.FINDINGS} element={<FindingsPage />} />
        <Route path={ROUTES.ALERTS} element={<AlertsPage />} />
        <Route path={ROUTES.REPORTS} element={<ReportsPage />} />
        <Route path={ROUTES.SETTINGS} element={<SettingsPage />} />
        <Route path={ROUTES.HELP} element={<HelpPage />} />
        <Route path={ROUTES.AUTH} element={<AuthPage />} />
        <Route path="*" element={<Navigate to={ROUTES.DASHBOARD} replace />} />
      </Routes>
    </AppErrorBoundary>
  );
};
