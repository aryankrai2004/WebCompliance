import React from 'react';
import { ShieldCheck, ShieldAlert } from 'lucide-react';

interface PrivacyStatusIndicatorProps {
  localPrivacyEnabled: boolean;
  hostFirewallVerified: boolean;
  compact?: boolean;
}

export const PrivacyStatusIndicator: React.FC<PrivacyStatusIndicatorProps> = ({
  localPrivacyEnabled,
  hostFirewallVerified,
  compact = false,
}) => {
  if (!localPrivacyEnabled) {
    return (
      <div
        className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full bg-warning-container text-on-warning-container border border-light-outline-variant"
        title="Local Privacy Mode is disabled in session settings."
      >
        <ShieldAlert className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
        <span className="font-mono text-mono-sm font-bold">
          {compact ? 'PRIVACY: STANDARD' : 'LOCAL PRIVACY MODE OFF'}
        </span>
      </div>
    );
  }

  return (
    <div
      className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full bg-light-secondary-container text-light-on-secondary-container border border-light-outline-variant"
      title={
        hostFirewallVerified
          ? 'App-level local privacy active; operator marked host firewall verified.'
          : 'App-level local processing active. Host-level firewall isolation is not verified from the browser.'
      }
    >
      <ShieldCheck className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
      <span className="font-mono text-mono-sm font-bold">
        {hostFirewallVerified
          ? 'LOCAL PRIVACY MODE (HOST VERIFIED)'
          : compact
            ? 'LOCAL MODE (APP)'
            : 'LOCAL PRIVACY MODE (APP-LEVEL)'}
      </span>
    </div>
  );
};
