/**
 * Client-side export helpers using in-memory Blob downloads.
 * Never transmits data to external servers or cloud storage.
 */

function triggerBlobDownload(filename: string, content: string, mimeType: string): void {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  URL.revokeObjectURL(url);
}

export function exportAsJson(filename: string, payload: unknown): void {
  const serialized = JSON.stringify(payload, null, 2);
  triggerBlobDownload(filename.endsWith('.json') ? filename : `${filename}.json`, serialized, 'application/json;charset=utf-8');
}

function escapeCsvCell(value: unknown): string {
  const raw = String(value ?? '');
  const escaped = raw.replace(/"/g, '""');
  return `"${escaped}"`;
}

export function exportAsCsv(
  filename: string,
  headers: string[],
  rows: Array<Array<string | number | boolean | null | undefined>>,
): void {
  const lines = [
    headers.map(escapeCsvCell).join(','),
    ...rows.map((row) => row.map(escapeCsvCell).join(',')),
  ];
  triggerBlobDownload(filename.endsWith('.csv') ? filename : `${filename}.csv`, lines.join('\r\n'), 'text/csv;charset=utf-8');
}

export function triggerPrintableReportPdf(): void {
  window.print();
}
