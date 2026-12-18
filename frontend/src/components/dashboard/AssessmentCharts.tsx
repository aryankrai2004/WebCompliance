import React from 'react';
import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { Finding, ScanRecord } from '../../types/compliance';
import { ChartCard } from '../common/ChartCard';

interface AssessmentChartsProps {
  scans: ScanRecord[];
  findings: Finding[];
  activity7d: Array<{ day: string; label: string; scans: number }>;
}

export const AssessmentCharts: React.FC<AssessmentChartsProps> = ({
  scans,
  findings,
  activity7d,
}) => {
  // Compute scan status distribution from active dataset
  const passedScans = scans.filter(
    (s) =>
      (s.hipaaStatus === 'PASS' || s.hipaaStatus === 'NOT_APPLICABLE') &&
      (s.gdprStatus === 'PASS' || s.gdprStatus === 'NOT_APPLICABLE'),
  ).length;
  const failedScans = scans.filter(
    (s) => s.hipaaStatus === 'FAIL' || s.gdprStatus === 'FAIL',
  ).length;
  const reviewScans = Math.max(0, scans.length - passedScans - failedScans);

  const statusData = [
    { name: 'Passed', value: passedScans, color: '#166534' },
    { name: 'Review', value: reviewScans, color: '#92400E' },
    { name: 'Failed', value: failedScans, color: '#BA1A1A' },
  ];

  // Compute severity distribution from active findings
  const openOrActiveFindings = findings.filter(
    (f) => f.lifecycleStatus !== 'Resolved',
  );
  const severityData = [
    {
      name: 'Critical',
      count: openOrActiveFindings.filter((f) => f.severity === 'Critical').length,
      color: '#BA1A1A',
    },
    {
      name: 'High',
      count: openOrActiveFindings.filter((f) => f.severity === 'High').length,
      color: '#760009',
    },
    {
      name: 'Medium',
      count: openOrActiveFindings.filter((f) => f.severity === 'Medium').length,
      color: '#92400E',
    },
    {
      name: 'Low',
      count: openOrActiveFindings.filter((f) => f.severity === 'Low').length,
      color: '#006A63',
    },
  ];

  return (
    <section
      aria-label="Assessment Analytics"
      className="grid grid-cols-1 lg:grid-cols-3 gap-gutter-lg items-stretch"
    >
      {/* 1. Assessment Status Distribution */}
      <ChartCard
        title="Assessment Status Distribution"
        subtitle={`Across ${scans.length} local website scans`}
      >
        <div className="flex items-center gap-gutter-md">
          <div className="w-28 h-28 shrink-0">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={statusData}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={32}
                  outerRadius={48}
                  paddingAngle={2}
                  isAnimationActive={false}
                >
                  {statusData.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="flex-1 flex flex-col gap-gutter-sm">
            {statusData.map((item) => (
              <div key={item.name} className="flex items-center justify-between text-body-sm">
                <span className="flex items-center gap-gutter-xs text-light-on-surface">
                  <span
                    className="w-2.5 h-2.5 rounded-full shrink-0"
                    style={{ backgroundColor: item.color }}
                  />
                  <span>{item.name}</span>
                </span>
                <span className="font-mono tabular-nums font-bold text-light-on-surface">
                  {item.value}
                </span>
              </div>
            ))}
          </div>
        </div>
      </ChartCard>

      {/* 2. Finding Severity Distribution */}
      <ChartCard
        title="Finding Severity Distribution"
        subtitle={`${openOrActiveFindings.length} open or in-review findings`}
      >
        <div className="h-32 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={severityData}
              layout="vertical"
              margin={{ top: 0, right: 16, left: 0, bottom: 0 }}
            >
              <XAxis type="number" hide allowDecimals={false} />
              <YAxis
                type="category"
                dataKey="name"
                width={58}
                tick={{ fontSize: 12, fill: '#454746' }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip />
              <Bar dataKey="count" radius={[0, 4, 4, 0]} barSize={14} isAnimationActive={false}>
                {severityData.map((entry) => (
                  <Cell key={entry.name} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      {/* 3. Recent Scanning Activity */}
      <ChartCard
        title="Recent Scanning Activity"
        subtitle="Local assessments over the past 7 days"
      >
        <div className="h-32 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={activity7d} margin={{ top: 4, right: 4, left: -24, bottom: 0 }}>
              <XAxis
                dataKey="day"
                tick={{ fontSize: 11, fill: '#454746' }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                allowDecimals={false}
                tick={{ fontSize: 11, fill: '#454746' }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip />
              <Bar dataKey="scans" radius={[4, 4, 0, 0]} barSize={22} isAnimationActive={false}>
                {activity7d.map((entry, idx) => (
                  <Cell
                    key={entry.day}
                    fill={idx === activity7d.length - 1 ? '#760009' : '#006A63'}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>
    </section>
  );
};
