import React, { useEffect, useState } from 'react';
import { CalendarClock, GitCompare, Trash2 } from 'lucide-react';
import { useAppState } from '../../context/AppStateContext';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { governanceService } from '../../services/governanceService';
import { scanService } from '../../services/scanService';
import type { ScanComparisonResult } from '../../types/compliance';
import { EmptyState } from '../../components/common/EmptyState';
import { FormInput } from '../../components/common/FormInput';
import { FormSelect } from '../../components/common/FormSelect';
import { PageHeader } from '../../components/common/PageHeader';

export const SchedulesAndRetestsPage: React.FC = () => {
  useDocumentTitle('Schedules & Retest Compare');
  const { projects, scans, schedules, reloadAll } = useAppState();

  const [projectId, setProjectId] = useState(projects[0]?.id ?? '');
  const [cronExpr, setCronExpr] = useState('0 2 * * 1');
  const [fwMode, setFwMode] = useState<'hipaa' | 'gdpr' | 'both'>('both');
  const [authConfirm, setAuthConfirm] = useState(false);

  const [baselineId, setBaselineId] = useState(scans[1]?.id ?? scans[0]?.id ?? '');
  const [currentId, setCurrentId] = useState(scans[0]?.id ?? '');
  const [comparison, setComparison] = useState<ScanComparisonResult | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  useEffect(() => {
    const firstProj = projects[0];
    if (!projectId && firstProj) {
      setProjectId(firstProj.id);
    }
  }, [projectId, projects]);

  useEffect(() => {
    const latest = scans[0];
    const older = scans[1];
    if (!currentId && latest) {
      setCurrentId(latest.id);
    }
    if (!baselineId && latest) {
      setBaselineId((older ?? latest).id);
    }
  }, [baselineId, currentId, scans]);

  const handleCreateSchedule = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrMsg(null);
    if (!projectId) {
      setErrMsg('Create or select a Project first before scheduling recurring scans.');
      return;
    }
    try {
      await governanceService.createSchedule({
        projectId,
        cronExpression: cronExpr,
        frameworkMode: fwMode,
        authorizationConfirmed: authConfirm,
        enabled: true,
      });
      await reloadAll();
    } catch (err) {
      setErrMsg(err instanceof Error ? err.message : 'Unable to create schedule.');
    }
  };

  const handleCompare = async () => {
    setErrMsg(null);
    if (!baselineId || !currentId) return;
    try {
      const res = await scanService.compareScans(baselineId, currentId);
      setComparison(res);
    } catch (err) {
      setErrMsg(err instanceof Error ? err.message : 'Comparison requires live backend scans.');
    }
  };

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="Scan Scheduling & Retest Comparison"
        subtitle="Schedule recurring authorized assessments and compare baseline vs. retest findings."
      />

      {errMsg ? (
        <div className="p-gutter-sm rounded bg-light-error-container text-light-on-error-container font-body text-body-sm">
          {errMsg}
        </div>
      ) : null}

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-gutter-lg">
        {/* Recurring Schedules */}
        <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
          <div className="flex items-center gap-gutter-sm border-b border-border-subtle pb-gutter-sm">
            <CalendarClock className="w-5 h-5 text-light-primary" aria-hidden="true" />
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Recurring Authorized Schedules
            </h2>
          </div>

          <form onSubmit={(e) => void handleCreateSchedule(e)} className="flex flex-col gap-gutter-md">
            <FormSelect
              label="Target Project"
              value={projectId}
              onChange={(e) => setProjectId(e.target.value)}
              options={
                projects.length > 0
                  ? projects.map((p) => ({ value: p.id, label: `${p.name} (${p.domain})` }))
                  : [{ value: '', label: 'No projects available' }]
              }
            />
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <FormInput
                label="Cron Expression"
                mono
                value={cronExpr}
                onChange={(e) => setCronExpr(e.target.value)}
              />
              <FormSelect
                label="Framework Scope"
                value={fwMode}
                onChange={(e) => setFwMode(e.target.value as 'hipaa' | 'gdpr' | 'both')}
                options={[
                  { value: 'both', label: 'Both HIPAA & GDPR' },
                  { value: 'hipaa', label: 'HIPAA Only' },
                  { value: 'gdpr', label: 'GDPR Only' },
                ]}
              />
            </div>

            <label className="flex items-center gap-gutter-sm font-body text-body-sm text-light-on-surface cursor-pointer">
              <input
                type="checkbox"
                checked={authConfirm}
                onChange={(e) => setAuthConfirm(e.target.checked)}
                className="rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
              />
              <span>Confirm ongoing authorization for automated recurring scans</span>
            </label>

            <button
              type="submit"
              className="inline-flex items-center justify-center gap-1.5 px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container"
            >
              Create Schedule
            </button>
          </form>

          {schedules.length === 0 ? (
            <EmptyState
              title="No Active Schedules"
              description="Create a recurring schedule for an authorized project above."
            />
          ) : (
            <div className="divide-y divide-border-subtle">
              {schedules.map((s) => (
                <div key={s.id} className="py-gutter-sm flex items-center justify-between gap-2">
                  <div>
                    <div className="font-mono text-mono-sm font-bold text-light-on-surface">
                      {s.id} · {s.cronExpression} ({s.frameworkMode.toUpperCase()})
                    </div>
                    <div className="font-body text-body-sm text-light-on-surface-variant">
                      Project {s.projectId} · Last run: {s.lastRunAt || 'Pending'}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => void governanceService.deleteSchedule(s.id).then(() => reloadAll())}
                    aria-label="Delete schedule"
                    className="p-1.5 text-light-error hover:bg-light-error-container/30 rounded"
                  >
                    <Trash2 className="w-4 h-4" aria-hidden="true" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Retest Comparison */}
        <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
          <div className="flex items-center gap-gutter-sm border-b border-border-subtle pb-gutter-sm">
            <GitCompare className="w-5 h-5 text-light-secondary" aria-hidden="true" />
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Compare Baseline vs. Retest Scan
            </h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
            <FormSelect
              label="Baseline Scan"
              value={baselineId}
              onChange={(e) => setBaselineId(e.target.value)}
              options={
                scans.length > 0
                  ? scans.map((s) => ({ value: s.id, label: `${s.id} — ${s.domain}` }))
                  : [{ value: '', label: 'No scans' }]
              }
            />
            <FormSelect
              label="Current / Retest Scan"
              value={currentId}
              onChange={(e) => setCurrentId(e.target.value)}
              options={
                scans.length > 0
                  ? scans.map((s) => ({ value: s.id, label: `${s.id} — ${s.domain}` }))
                  : [{ value: '', label: 'No scans' }]
              }
            />
          </div>

          <button
            type="button"
            onClick={() => void handleCompare()}
            className="inline-flex items-center justify-center gap-1.5 px-gutter-md py-gutter-sm rounded bg-light-secondary text-light-on-secondary font-body text-label-lg hover:opacity-90"
          >
            <GitCompare className="w-4 h-4" aria-hidden="true" />
            <span>Compare Scans</span>
          </button>

          {comparison ? (
            <div className="flex flex-col gap-gutter-md pt-gutter-sm">
              <div className="grid grid-cols-3 gap-gutter-sm text-center">
                <div className="p-gutter-sm rounded bg-success-container text-on-success-container">
                  <div className="font-headline text-headline-md tabular-nums">
                    {comparison.resolvedCount}
                  </div>
                  <div className="font-body text-label-sm">Resolved</div>
                </div>
                <div className="p-gutter-sm rounded bg-warning-container text-on-warning-container">
                  <div className="font-headline text-headline-md tabular-nums">
                    {comparison.recurringCount}
                  </div>
                  <div className="font-body text-label-sm">Recurring</div>
                </div>
                <div className="p-gutter-sm rounded bg-light-error-container text-light-on-error-container">
                  <div className="font-headline text-headline-md tabular-nums">
                    {comparison.newCount}
                  </div>
                  <div className="font-body text-label-sm">New</div>
                </div>
              </div>

              {comparison.resolved.length > 0 ? (
                <div>
                  <h3 className="font-headline text-headline-sm text-success">
                    Resolved Findings
                  </h3>
                  <ul className="list-disc pl-5 font-body text-body-sm text-light-on-surface">
                    {comparison.resolved.map((r) => (
                      <li key={r.controlId}>
                        <span className="font-mono">{r.controlId}</span>: {r.title}
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}

              {comparison.recurring.length > 0 ? (
                <div>
                  <h3 className="font-headline text-headline-sm text-warning">
                    Recurring Findings
                  </h3>
                  <ul className="list-disc pl-5 font-body text-body-sm text-light-on-surface">
                    {comparison.recurring.map((r) => (
                      <li key={r.controlId}>
                        <span className="font-mono">{r.controlId}</span>: {r.title}
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}
            </div>
          ) : null}
        </section>
      </div>
    </div>
  );
};
