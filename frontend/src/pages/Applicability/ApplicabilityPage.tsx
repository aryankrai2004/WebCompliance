import React, { useState } from 'react';
import { ArrowRight, CheckCircle2, Scale } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { ROUTES } from '../../constants/routes';
import { useAppState } from '../../context/AppStateContext';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { governanceService } from '../../services/governanceService';
import type { ApplicabilityRecord } from '../../types/compliance';
import { FormInput } from '../../components/common/FormInput';
import { FormSelect } from '../../components/common/FormSelect';
import { PageHeader } from '../../components/common/PageHeader';

export const ApplicabilityPage: React.FC = () => {
  useDocumentTitle('Regulatory Applicability');
  const navigate = useNavigate();
  const { projects, applicabilityRecords, reloadAll, setScanConfig } = useAppState();

  const [projectId, setProjectId] = useState('');
  const [orgName, setOrgName] = useState('');
  const [hipaaCovered, setHipaaCovered] = useState(false);
  const [hipaaBa, setHipaaBa] = useState(false);
  const [hipaaEphi, setHipaaEphi] = useState(false);
  const [hipaaHealthcare, setHipaaHealthcare] = useState(false);
  const [hipaaOnBehalf, setHipaaOnBehalf] = useState(false);

  const [gdprEuEst, setGdprEuEst] = useState(false);
  const [gdprTargetsEu, setGdprTargetsEu] = useState(false);
  const [gdprMonitorsEu, setGdprMonitorsEu] = useState(false);
  const [gdprPersonal, setGdprPersonal] = useState(true);
  const [gdprSpecial, setGdprSpecial] = useState(false);
  const [gdprRole, setGdprRole] = useState<'Controller' | 'Processor' | 'Joint Controller'>('Controller');
  const [gdprTransfers, setGdprTransfers] = useState(false);

  const [latestResult, setLatestResult] = useState<ApplicabilityRecord | null>(
    applicabilityRecords[0] ?? null,
  );
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    try {
      const saved = await governanceService.evaluateApplicability({
        projectId: projectId || null,
        organizationName: orgName,
        hipaaCoveredEntity: hipaaCovered,
        hipaaBusinessAssociate: hipaaBa,
        hipaaHandlesEphi: hipaaEphi,
        hipaaHealthcareActivities: hipaaHealthcare,
        hipaaPhiOnBehalf: hipaaOnBehalf,
        gdprEuEstablishment: gdprEuEst,
        gdprTargetsEuIndividuals: gdprTargetsEu,
        gdprMonitorsEuBehavior: gdprMonitorsEu,
        gdprProcessesPersonalData: gdprPersonal,
        gdprSpecialCategoryData: gdprSpecial,
        gdprRole,
        gdprInternationalTransfers: gdprTransfers,
      });
      setLatestResult(saved);
      await reloadAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Unable to evaluate applicability.');
    }
  };

  const handleApplyToScan = (rec: ApplicabilityRecord) => {
    setScanConfig((prev) => ({
      ...prev,
      applicabilityId: rec.id,
      projectId: rec.projectId ?? prev.projectId,
      frameworkMode: rec.recommendedFrameworkMode,
    }));
    navigate(ROUTES.NEW_SCAN);
  };

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="Regulatory Applicability Questionnaire"
        subtitle="Determine HIPAA and GDPR applicability from organizational roles and data activities—never from URL or IP alone."
      />

      {errorMsg ? (
        <div className="p-gutter-sm rounded bg-light-error-container text-light-on-error-container font-body text-body-sm">
          {errorMsg}
        </div>
      ) : null}

      <form onSubmit={(e) => void handleSubmit(e)} className="grid grid-cols-1 lg:grid-cols-2 gap-gutter-lg">
        {/* HIPAA Questionnaire */}
        <section className="bg-light-surface-container-lowest border border-light-outline-variant border-t-4 border-t-light-tertiary rounded-md p-gutter-lg flex flex-col gap-gutter-md">
          <h2 className="font-headline text-headline-md text-light-on-surface">
            HIPAA Applicability Factors (45 CFR §160.103)
          </h2>

          <FormInput
            label="Organization Name"
            value={orgName}
            placeholder="e.g., Northstar Health System"
            onChange={(e) => setOrgName(e.target.value)}
          />

          <FormSelect
            label="Associated Project (Optional)"
            value={projectId}
            onChange={(e) => setProjectId(e.target.value)}
            options={[
              { value: '', label: 'None / Standalone Assessment' },
              ...projects.map((p) => ({ value: p.id, label: `${p.name} (${p.domain})` })),
            ]}
          />

          {(
            [
              ['Covered Entity (healthcare provider, health plan, or clearinghouse)', hipaaCovered, setHipaaCovered],
              ['Business Associate providing services involving PHI', hipaaBa, setHipaaBa],
              ['Creates, receives, maintains, or transmits electronic PHI (ePHI)', hipaaEphi, setHipaaEphi],
              ['Performs healthcare or clinical intake activities', hipaaHealthcare, setHipaaHealthcare],
              ['Handles PHI on behalf of another covered entity or business associate', hipaaOnBehalf, setHipaaOnBehalf],
            ] as const
          ).map(([label, checked, setter]) => (
            <label key={label} className="flex items-start gap-gutter-sm font-body text-body-md text-light-on-surface cursor-pointer">
              <input
                type="checkbox"
                checked={checked}
                onChange={(e) => setter(e.target.checked)}
                className="mt-1 rounded border-light-outline-variant text-light-tertiary focus:ring-light-tertiary"
              />
              <span>{label}</span>
            </label>
          ))}
        </section>

        {/* GDPR Questionnaire */}
        <section className="bg-light-surface-container-lowest border border-light-outline-variant border-t-4 border-t-light-secondary rounded-md p-gutter-lg flex flex-col gap-gutter-md">
          <h2 className="font-headline text-headline-md text-light-on-surface">
            GDPR Applicability Factors (Art. 3 &amp; Art. 9)
          </h2>

          <FormSelect
            label="Organization Role"
            value={gdprRole}
            onChange={(e) =>
              setGdprRole(e.target.value as 'Controller' | 'Processor' | 'Joint Controller')
            }
            options={[
              { value: 'Controller', label: 'Data Controller' },
              { value: 'Processor', label: 'Data Processor' },
              { value: 'Joint Controller', label: 'Joint Controller' },
            ]}
          />

          {(
            [
              ['Established in the EU / EEA (Art. 3(1))', gdprEuEst, setGdprEuEst],
              ['Offers goods or services to individuals in the EU / EEA (Art. 3(2)(a))', gdprTargetsEu, setGdprTargetsEu],
              ['Monitors behavior of individuals in the EU / EEA (Art. 3(2)(b))', gdprMonitorsEu, setGdprMonitorsEu],
              ['Processes personal data (names, emails, IPs, accounts)', gdprPersonal, setGdprPersonal],
              ['Processes Article 9 special-category data (health, biometric, genetic)', gdprSpecial, setGdprSpecial],
              ['Performs international personal data transfers outside the EEA', gdprTransfers, setGdprTransfers],
            ] as const
          ).map(([label, checked, setter]) => (
            <label key={label} className="flex items-start gap-gutter-sm font-body text-body-md text-light-on-surface cursor-pointer">
              <input
                type="checkbox"
                checked={checked}
                onChange={(e) => setter(e.target.checked)}
                className="mt-1 rounded border-light-outline-variant text-light-secondary focus:ring-light-secondary"
              />
              <span>{label}</span>
            </label>
          ))}

          <div className="pt-gutter-sm">
            <button
              type="submit"
              className="w-full inline-flex items-center justify-center gap-gutter-sm px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container"
            >
              <Scale className="w-4 h-4" aria-hidden="true" />
              <span>Determine Applicability</span>
            </button>
          </div>
        </section>
      </form>

      {latestResult ? (
        <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-gutter-sm border-b border-border-subtle pb-gutter-sm">
            <div className="flex items-center gap-gutter-sm">
              <CheckCircle2 className="w-5 h-5 text-light-secondary" aria-hidden="true" />
              <h2 className="font-headline text-headline-md text-light-on-surface">
                Applicability Determination ({latestResult.id})
              </h2>
            </div>
            <button
              type="button"
              onClick={() => handleApplyToScan(latestResult)}
              className="inline-flex items-center gap-1.5 px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-md hover:bg-light-primary-container"
            >
              <span>Use in New Assessment ({latestResult.recommendedFrameworkMode.toUpperCase()})</span>
              <ArrowRight className="w-4 h-4" aria-hidden="true" />
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-md">
            <div className="p-gutter-md rounded bg-light-tertiary-container/40 border border-light-tertiary/20">
              <div className="font-headline text-headline-sm text-light-tertiary">
                HIPAA: {latestResult.hipaaApplicable}
              </div>
              <p className="font-body text-body-sm text-light-on-surface mt-1">
                {latestResult.hipaaRationale}
              </p>
            </div>
            <div className="p-gutter-md rounded bg-light-secondary-container/40 border border-light-secondary/20">
              <div className="font-headline text-headline-sm text-light-secondary">
                GDPR: {latestResult.gdprApplicable}
              </div>
              <p className="font-body text-body-sm text-light-on-surface mt-1">
                {latestResult.gdprRationale}
              </p>
            </div>
          </div>

          <p className="font-body text-body-sm text-light-on-surface-variant">
            Note: Automated applicability intake supports scoping only; formal regulatory determination requires qualified legal counsel review.
          </p>
        </section>
      ) : null}
    </div>
  );
};
