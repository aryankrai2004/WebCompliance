import React, { useState } from 'react';
import { FolderPlus, Pencil, Play, Trash2 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { ROUTES } from '../../constants/routes';
import { useAppState } from '../../context/AppStateContext';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { governanceService } from '../../services/governanceService';
import { ConfirmationDialog } from '../../components/common/ConfirmationDialog';
import { EmptyState } from '../../components/common/EmptyState';
import { FormInput } from '../../components/common/FormInput';
import { PageHeader } from '../../components/common/PageHeader';

export const ProjectsPage: React.FC = () => {
  useDocumentTitle('Projects & Scope');
  const navigate = useNavigate();
  const { projects, reloadAll, setScanConfig } = useAppState();

  const [name, setName] = useState('');
  const [targetUrl, setTargetUrl] = useState('');
  const [description, setDescription] = useState('');
  const [authorizedDomains, setAuthorizedDomains] = useState('');
  const [excludedPaths, setExcludedPaths] = useState('/logout, /admin');
  const [authConfirmed, setAuthConfirmed] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [deleteTargetId, setDeleteTargetId] = useState<string | null>(null);
  const [editingProjectId, setEditingProjectId] = useState<string | null>(null);

  const handleCreateOrUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    if (!name.trim() || !targetUrl.trim()) {
      setErrorMsg('Project name and target URL are required.');
      return;
    }
    const payload = {
      name: name.trim(),
      description: description.trim(),
      target_url: targetUrl.trim(),
      scope: {
        authorization_confirmed: authConfirmed,
        authorized_domains: authorizedDomains
          .split(',')
          .map((d) => d.trim())
          .filter(Boolean),
        approved_third_party_domains: [],
        allowed_paths: [],
        excluded_paths: excludedPaths
          .split(',')
          .map((p) => p.trim())
          .filter(Boolean),
        max_pages: 150,
        max_depth: 4,
        request_timeout_ms: 8000,
      },
    };
    try {
      if (editingProjectId) {
        await governanceService.updateProject(editingProjectId, payload);
      } else {
        await governanceService.createProject(payload);
      }
      setEditingProjectId(null);
      setName('');
      setTargetUrl('');
      setDescription('');
      setAuthorizedDomains('');
      setAuthConfirmed(false);
      await reloadAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Unable to save project.');
    }
  };

  const handleStartEdit = (p: (typeof projects)[number]) => {
    setEditingProjectId(p.id);
    setName(p.name);
    setTargetUrl(p.target_url);
    setDescription(p.description);
    setAuthorizedDomains(p.scope.authorized_domains.join(', '));
    setExcludedPaths(p.scope.excluded_paths.join(', '));
    setAuthConfirmed(p.scope.authorization_confirmed);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleDelete = async () => {
    if (!deleteTargetId) return;
    await governanceService.deleteProject(deleteTargetId);
    setDeleteTargetId(null);
    await reloadAll();
  };

  const handleLaunchScanFromProject = (p: (typeof projects)[number]) => {
    setScanConfig((prev) => ({
      ...prev,
      projectId: p.id,
      targetUrl: p.target_url,
      authorizationConfirmed: p.scope.authorization_confirmed,
      authorizedTargetDomains: p.scope.authorized_domains.join(', ') || p.domain,
      approvedThirdPartyDomains: p.scope.approved_third_party_domains.join(', '),
      maxPages: p.scope.max_pages,
      maxDepth: p.scope.max_depth,
      requestTimeoutMs: p.scope.request_timeout_ms,
    }));
    navigate(ROUTES.NEW_SCAN);
  };

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="Assessment Projects & Scope"
        subtitle="Manage authorized target websites, scope boundaries, excluded paths, and project scan history."
      />

      <form
        onSubmit={(e) => void handleCreateOrUpdate(e)}
        className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md"
      >
        <div className="flex items-center justify-between gap-gutter-sm border-b border-border-subtle pb-gutter-sm">
          <div className="flex items-center gap-gutter-sm">
            <FolderPlus className="w-5 h-5 text-light-primary" aria-hidden="true" />
            <h2 className="font-headline text-headline-sm text-light-on-surface">
              {editingProjectId ? `Edit Project (${editingProjectId})` : 'Create Assessment Project'}
            </h2>
          </div>
          {editingProjectId ? (
            <button
              type="button"
              onClick={() => {
                setEditingProjectId(null);
                setName('');
                setTargetUrl('');
                setDescription('');
                setAuthorizedDomains('');
                setAuthConfirmed(false);
              }}
              className="font-body text-label-md text-light-secondary hover:underline"
            >
              Cancel Edit
            </button>
          ) : null}
        </div>

        {errorMsg ? (
          <div className="p-gutter-sm rounded bg-light-error-container text-light-on-error-container font-body text-body-sm">
            {errorMsg}
          </div>
        ) : null}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-md">
          <FormInput
            label="Project Name"
            value={name}
            placeholder="e.g., Northstar Patient Portal"
            onChange={(e) => setName(e.target.value)}
          />
          <FormInput
            label="Target Website URL"
            type="url"
            mono
            value={targetUrl}
            placeholder="https://portal.example.org"
            onChange={(e) => setTargetUrl(e.target.value)}
          />
          <FormInput
            label="Authorized Domains (comma-separated)"
            mono
            value={authorizedDomains}
            placeholder="portal.example.org, auth.example.org"
            onChange={(e) => setAuthorizedDomains(e.target.value)}
          />
          <FormInput
            label="Excluded Paths (comma-separated)"
            mono
            value={excludedPaths}
            onChange={(e) => setExcludedPaths(e.target.value)}
          />
        </div>

        <FormInput
          label="Description"
          value={description}
          placeholder="Scope notes and authorization reference..."
          onChange={(e) => setDescription(e.target.value)}
        />

        <label className="flex items-center gap-gutter-sm font-body text-body-md text-light-on-surface cursor-pointer">
          <input
            type="checkbox"
            checked={authConfirmed}
            onChange={(e) => setAuthConfirmed(e.target.checked)}
            className="rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
          />
          <span>Written authorization confirmed for this project target and scope</span>
        </label>

        <div>
          <button
            type="submit"
            className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container"
          >
            <FolderPlus className="w-4 h-4" aria-hidden="true" />
            <span>{editingProjectId ? 'Save Project Changes' : 'Create Project'}</span>
          </button>
        </div>
      </form>

      {projects.length === 0 ? (
        <EmptyState
          title="No Projects Created Yet"
          description="Create an authorized assessment project above to organize target scopes, recurring schedules, and scan history."
        />
      ) : (
        <section className="grid grid-cols-1 md:grid-cols-2 gap-gutter-lg">
          {projects.map((p) => (
            <article
              key={p.id}
              className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col justify-between gap-gutter-md"
            >
              <div className="flex flex-col gap-gutter-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-mono-sm text-light-tertiary font-bold">
                    {p.id}
                  </span>
                  <span className="font-mono text-mono-sm text-light-on-surface-variant">
                    {p.scan_count} scan(s)
                  </span>
                </div>
                <h3 className="font-headline text-headline-md text-light-on-surface">
                  {p.name}
                </h3>
                <div className="font-mono text-mono-sm text-light-secondary break-all">
                  {p.target_url}
                </div>
                {p.description ? (
                  <p className="font-body text-body-sm text-light-on-surface-variant">
                    {p.description}
                  </p>
                ) : null}
                <div className="font-body text-body-sm text-light-on-surface-variant pt-1">
                  Excluded: <span className="font-mono">{p.scope.excluded_paths.join(', ') || 'None'}</span>
                </div>
              </div>

              <div className="flex items-center justify-between gap-gutter-sm pt-gutter-sm border-t border-border-subtle">
                <div className="flex items-center gap-gutter-xs">
                  <button
                    type="button"
                    onClick={() => handleLaunchScanFromProject(p)}
                    className="inline-flex items-center gap-1.5 px-gutter-md py-gutter-xs rounded bg-light-primary text-light-on-primary font-body text-label-md hover:bg-light-primary-container"
                  >
                    <Play className="w-4 h-4" aria-hidden="true" />
                    <span>Configure Scan</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => handleStartEdit(p)}
                    className="inline-flex items-center gap-1 px-gutter-sm py-gutter-xs rounded border border-light-outline-variant text-light-on-surface hover:bg-light-surface-container font-body text-label-md"
                  >
                    <Pencil className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>Edit</span>
                  </button>
                </div>
                <button
                  type="button"
                  onClick={() => setDeleteTargetId(p.id)}
                  aria-label={`Delete project ${p.name}`}
                  className="inline-flex items-center gap-1 px-gutter-sm py-gutter-xs rounded border border-light-outline-variant text-light-error hover:bg-light-error-container/30 font-body text-label-md"
                >
                  <Trash2 className="w-4 h-4" aria-hidden="true" />
                  <span>Delete</span>
                </button>
              </div>
            </article>
          ))}
        </section>
      )}

      <ConfirmationDialog
        open={Boolean(deleteTargetId)}
        title="Delete Project?"
        description="Deleting a project removes its scope configuration permanently. Existing scans remain detached unless cleaned up."
        confirmLabel="Delete Project"
        onConfirm={() => void handleDelete()}
        onCancel={() => setDeleteTargetId(null)}
      />
    </div>
  );
};
