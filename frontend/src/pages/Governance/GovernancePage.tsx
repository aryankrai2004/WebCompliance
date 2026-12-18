import React, { useEffect, useState } from 'react';
import { Check, Download, FileUp, ShieldCheck, X } from 'lucide-react';
import { useAppState } from '../../context/AppStateContext';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { governanceService } from '../../services/governanceService';
import type { DsarRecord } from '../../types/compliance';
import { EmptyState } from '../../components/common/EmptyState';
import { FormInput } from '../../components/common/FormInput';
import { FormSelect } from '../../components/common/FormSelect';
import { PageHeader } from '../../components/common/PageHeader';
import { StatusBadge } from '../../components/common/StatusBadge';

const EVIDENCE_CATEGORIES = [
  'HIPAA Policy',
  'BAA',
  'GDPR DPA',
  'RoPA',
  'DPIA',
  'Privacy Notice',
  'Risk Assessment',
  'Workforce Training',
  'Incident Response Plan',
  'Backup & DR Policy',
  'Access Control Policy',
  'Audit Log Sample',
];

export const GovernancePage: React.FC = () => {
  useDocumentTitle('Manual Evidence & DSAR');
  const {
    hipaaControls,
    gdprCategories,
    scans,
    manualEvidence,
    dsarRecords,
    settings,
    reloadAll,
  } = useAppState();

  // Manual Evidence Form
  const [controlId, setControlId] = useState(hipaaControls[0]?.id ?? 'HIPAA-CHK-009');
  const [scanId, setScanId] = useState(scans[0]?.id ?? '');
  const [category, setCategory] = useState('HIPAA Policy');
  const [description, setDescription] = useState('');
  const [notes, setNotes] = useState('');
  const [expirationDate, setExpirationDate] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  // DSAR Form
  const [rightType, setRightType] = useState<DsarRecord['rightType']>('Access');
  const [dsarEndpoint, setDsarEndpoint] = useState('');
  const [dsarStatus, setDsarStatus] = useState<DsarRecord['status']>('PENDING');
  const [legalNote, setLegalNote] = useState('');
  const [respSummary, setRespSummary] = useState('');

  useEffect(() => {
    const first = hipaaControls[0];
    if (!controlId && first) {
      setControlId(first.id);
    }
  }, [controlId, hipaaControls]);

  const controlOptions = [
    ...hipaaControls.map((c) => ({ value: c.id, label: `${c.id} — ${c.title}` })),
    ...gdprCategories.map((g) => ({ value: g.id, label: `${g.id} — ${g.name}` })),
  ];

  const handleSubmitEvidence = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    setErrMsg(null);
    if (!notes.trim()) {
      setErrMsg('Reviewer evidence notes are required.');
      return;
    }
    try {
      const created = await governanceService.createManualEvidence({
        scanId: scanId || undefined,
        controlId,
        category,
        description: description.trim(),
        reviewerName: settings?.auditorName || 'Auditor',
        reviewStatus: 'PASS',
        notes: notes.trim(),
        expirationDate: expirationDate || undefined,
      });
      if (selectedFile) {
        await governanceService.uploadManualEvidenceFile(created.id, selectedFile);
      }
      setDescription('');
      setNotes('');
      setSelectedFile(null);
      setMsg(`Saved manual evidence ${created.id}.`);
      await reloadAll();
    } catch (err) {
      setErrMsg(err instanceof Error ? err.message : 'Unable to submit manual evidence.');
    }
  };

  const handleReviewDecision = async (
    evidenceId: string,
    approvalStatus: 'APPROVED' | 'REJECTED',
    reviewStatus: 'PASS' | 'FAIL',
  ) => {
    await governanceService.reviewManualEvidence(evidenceId, {
      approvalStatus,
      reviewStatus,
      approvedBy: settings?.auditorName || 'Compliance Reviewer',
      reviewerNotes: `${approvalStatus} in Governance Console`,
    });
    await reloadAll();
  };

  const handleCreateDsar = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrMsg(null);
    try {
      await governanceService.createDsarRecord({
        scanId: scanId || null,
        rightType,
        targetEndpoint: dsarEndpoint,
        executionMode: 'MANUAL_TRACKED',
        status: dsarStatus,
        dueWithinDays: 30,
        legalExceptionNotes: legalNote,
        responseSummary: respSummary,
      });
      setDsarEndpoint('');
      setLegalNote('');
      setRespSummary('');
      await reloadAll();
    } catch (err) {
      setErrMsg(err instanceof Error ? err.message : 'Unable to save DSAR tracking record.');
    }
  };

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="Manual Governance, Evidence & DSAR Tracking"
        subtitle="Upload supporting organizational documentation (BAAs, DPAs, RoPA, DPIAs, policies), record reviewer approvals, and track GDPR data subject rights."
      />

      {msg ? (
        <div className="p-gutter-sm rounded bg-success-container text-on-success-container font-body text-body-sm">
          {msg}
        </div>
      ) : null}
      {errMsg ? (
        <div className="p-gutter-sm rounded bg-light-error-container text-light-on-error-container font-body text-body-sm">
          {errMsg}
        </div>
      ) : null}

      {/* Manual Evidence Form */}
      <form
        onSubmit={(e) => void handleSubmitEvidence(e)}
        className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md"
      >
        <div className="flex items-center gap-gutter-sm border-b border-border-subtle pb-gutter-sm">
          <FileUp className="w-5 h-5 text-light-tertiary" aria-hidden="true" />
          <h2 className="font-headline text-headline-md text-light-on-surface">
            Submit Manual Evidence &amp; Attachment
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-gutter-md">
          <FormSelect
            label="Compliance Control"
            value={controlId}
            onChange={(e) => setControlId(e.target.value)}
            options={controlOptions}
          />
          <FormSelect
            label="Document Category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            options={EVIDENCE_CATEGORIES.map((c) => ({ value: c, label: c }))}
          />
          <FormSelect
            label="Linked Scan (Optional)"
            value={scanId}
            onChange={(e) => setScanId(e.target.value)}
            options={[
              { value: '', label: 'None / Organizational' },
              ...scans.map((s) => ({ value: s.id, label: `${s.id} — ${s.domain}` })),
            ]}
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-md">
          <FormInput
            label="Description"
            value={description}
            placeholder="e.g., Signed AWS / Email Vendor BAA 2026"
            onChange={(e) => setDescription(e.target.value)}
          />
          <FormInput
            label="Expiration / Review Due Date"
            type="date"
            value={expirationDate}
            onChange={(e) => setExpirationDate(e.target.value)}
          />
        </div>

        <FormInput
          label="Assessment Notes"
          value={notes}
          placeholder="Document how the control is satisfied, reviewed, or excepted..."
          onChange={(e) => setNotes(e.target.value)}
        />

        <label className="flex flex-col gap-gutter-xs">
          <span className="font-body text-label-md text-light-on-surface">
            Supporting File (.pdf, .docx, .xlsx, .csv, .json, .txt, .png/.jpg, max 10 MB)
          </span>
          <input
            type="file"
            accept=".pdf,.txt,.md,.json,.csv,.png,.jpg,.jpeg,.docx,.xlsx"
            onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
            className="font-body text-body-sm text-light-on-surface"
          />
        </label>

        <div>
          <button
            type="submit"
            className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container"
          >
            <ShieldCheck className="w-4 h-4" aria-hidden="true" />
            <span>Submit Manual Evidence</span>
          </button>
        </div>
      </form>

      {/* Manual Evidence List & Reviewer Approvals */}
      <section className="flex flex-col gap-gutter-sm">
        <h2 className="font-headline text-headline-md text-light-on-surface">
          Submitted Evidence &amp; Reviewer Sign-Off ({manualEvidence.length})
        </h2>
        {manualEvidence.length === 0 ? (
          <EmptyState
            title="No Manual Evidence Submitted"
            description="Submit policy documents, BAAs, DPAs, RoPA, or audit samples above to complete manual compliance controls."
          />
        ) : (
          <div className="grid grid-cols-1 gap-gutter-md">
            {manualEvidence.map((ev) => (
              <article
                key={ev.id}
                className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col md:flex-row md:items-center justify-between gap-gutter-md"
              >
                <div className="flex flex-col gap-1">
                  <div className="flex flex-wrap items-center gap-gutter-xs">
                    <span className="font-mono text-mono-sm font-bold text-light-tertiary">
                      {ev.controlId}
                    </span>
                    <span className="px-2 py-0.5 rounded-full bg-light-surface-container text-light-on-surface font-body text-label-sm">
                      {ev.category}
                    </span>
                    <StatusBadge
                      status={
                        ev.approvalStatus === 'APPROVED'
                          ? 'PASS'
                          : ev.approvalStatus === 'REJECTED'
                            ? 'FAIL'
                            : 'MANUAL_REVIEW'
                      }
                      compact
                    />
                  </div>
                  <div className="font-body text-label-md text-light-on-surface">
                    {ev.description || ev.notes}
                  </div>
                  <div className="font-mono text-mono-sm text-light-on-surface-variant">
                    Submitted by {ev.reviewerName} on {ev.createdAt}
                    {ev.expirationDate ? ` · Expires ${ev.expirationDate}` : ''}
                    {ev.approvedBy ? ` · ${ev.approvalStatus} by ${ev.approvedBy}` : ''}
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-gutter-xs shrink-0">
                  {ev.attachmentName ? (
                    <a
                      href={governanceService.getManualEvidenceDownloadUrl(ev.id)}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 px-gutter-sm py-1.5 rounded border border-light-outline-variant font-body text-label-sm text-light-secondary hover:bg-light-surface-container"
                    >
                      <Download className="w-3.5 h-3.5" aria-hidden="true" />
                      <span>{ev.attachmentName}</span>
                    </a>
                  ) : null}
                  <button
                    type="button"
                    onClick={() => void handleReviewDecision(ev.id, 'APPROVED', 'PASS')}
                    className="inline-flex items-center gap-1 px-gutter-sm py-1.5 rounded bg-success-container text-on-success-container font-body text-label-sm hover:opacity-90"
                  >
                    <Check className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>Approve</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleReviewDecision(ev.id, 'REJECTED', 'FAIL')}
                    className="inline-flex items-center gap-1 px-gutter-sm py-1.5 rounded bg-light-error-container text-light-on-error-container font-body text-label-sm hover:opacity-90"
                  >
                    <X className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>Reject</span>
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {/* DSAR Privacy Rights Tracker */}
      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
        <h2 className="font-headline text-headline-md text-light-on-surface border-b border-border-subtle pb-gutter-sm">
          GDPR Data Subject Rights (DSAR) Workflow Tracker
        </h2>

        <form onSubmit={(e) => void handleCreateDsar(e)} className="grid grid-cols-1 md:grid-cols-4 gap-gutter-md items-end">
          <FormSelect
            label="Right Type (Art. 15–22)"
            value={rightType}
            onChange={(e) => setRightType(e.target.value as DsarRecord['rightType'])}
            options={[
              { value: 'Access', label: 'Access (Art. 15)' },
              { value: 'Rectification', label: 'Rectification (Art. 16)' },
              { value: 'Erasure', label: 'Erasure (Art. 17)' },
              { value: 'Restriction', label: 'Restriction (Art. 18)' },
              { value: 'Export', label: 'Portability / Export (Art. 20)' },
              { value: 'Objection', label: 'Objection (Art. 21)' },
              { value: 'WithdrawConsent', label: 'Withdraw Consent (Art. 7(3))' },
            ]}
          />
          <FormSelect
            label="Verification Status"
            value={dsarStatus}
            onChange={(e) => setDsarStatus(e.target.value as DsarRecord['status'])}
            options={[
              { value: 'PENDING', label: 'Pending' },
              { value: 'PASSED', label: 'Passed (Verified)' },
              { value: 'FAILED', label: 'Failed' },
              { value: 'LEGAL_EXCEPTION', label: 'Lawful Retention Exception' },
              { value: 'NEEDS_REVIEW', label: 'Needs Legal Review' },
            ]}
          />
          <FormInput
            label="Target Endpoint / Form URL"
            mono
            value={dsarEndpoint}
            placeholder="https://portal.example.org/privacy/dsar"
            onChange={(e) => setDsarEndpoint(e.target.value)}
          />
          <button
            type="submit"
            className="px-gutter-md py-gutter-sm rounded bg-light-secondary text-light-on-secondary font-body text-label-lg hover:opacity-90"
          >
            Record DSAR Test
          </button>
          <div className="md:col-span-2">
            <FormInput
              label="Lawful Exception / Retention Notes"
              value={legalNote}
              placeholder="e.g., HIPAA 6-year retention override for medical records"
              onChange={(e) => setLegalNote(e.target.value)}
            />
          </div>
          <div className="md:col-span-2">
            <FormInput
              label="Response / SLA Summary"
              value={respSummary}
              placeholder="e.g., Exported JSON within 30-day statutory SLA"
              onChange={(e) => setRespSummary(e.target.value)}
            />
          </div>
        </form>

        {dsarRecords.length > 0 ? (
          <div className="divide-y divide-border-subtle">
            {dsarRecords.map((d) => (
              <div key={d.id} className="py-gutter-sm flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <div className="font-body text-label-md text-light-on-surface">
                    {d.rightType} ({d.executionMode}) — <span className="font-mono text-mono-sm">{d.status}</span>
                  </div>
                  <div className="font-mono text-mono-sm text-light-on-surface-variant">
                    {d.targetEndpoint || 'Manual process'} · SLA {d.dueWithinDays}d
                  </div>
                  {d.legalExceptionNotes ? (
                    <div className="font-body text-body-sm text-light-on-surface-variant">
                      Exception: {d.legalExceptionNotes}
                    </div>
                  ) : null}
                </div>
                <span className="font-mono text-mono-sm text-light-on-surface-variant">{d.createdAt}</span>
              </div>
            ))}
          </div>
        ) : null}
      </section>
    </div>
  );
};
