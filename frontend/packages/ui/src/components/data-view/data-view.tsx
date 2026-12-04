/**
 * DataView — server component that renders a live API resource.
 *
 * It is used by the administrative screens for resources that share the
 * list/detail shape defined in the API contract. The page supplies the endpoint
 * and copy; this component handles loading, empty, error and table states.
 */

import { formatKes, formatNairobi, serverApi } from '../../server/api';
import { Badge } from '../badge';

export interface DataViewProps {
  screen: string;
  title: string;
  kicker?: string;
  description?: string;
  endpoint: string;
  actions?: React.ReactNode;
  emptyTitle?: string;
  emptyDetail?: string;
  detailBase?: string;
  maxColumns?: number;
  hidden?: string[];
  filterId?: string;
  filterKey?: string;
  embedded?: boolean;
}

type Row = Record<string, unknown>;

function isRecord(value: unknown): value is Row {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function normalise(payload: unknown): { rows: Row[]; single: boolean } {
  if (Array.isArray(payload)) {
    return { rows: payload.filter(isRecord), single: false };
  }
  if (!isRecord(payload)) return { rows: [], single: false };
  for (const key of ['items', 'results', 'rows', 'data', 'periods', 'records']) {
    const candidate = payload[key];
    if (Array.isArray(candidate)) {
      return { rows: candidate.filter(isRecord), single: false };
    }
    if (isRecord(candidate)) {
      return {
        rows: Object.entries(candidate).map(([entryKey, entryValue]) =>
          isRecord(entryValue)
            ? { key: entryKey, ...entryValue }
            : { key: entryKey, value: entryValue },
        ),
        single: false,
      };
    }
  }
  return { rows: [payload], single: true };
}

const LABELS: Record<string, string> = {
  id: 'ID',
  tenant_id: 'Tenant',
  subscriber_id: 'Subscriber',
  package_id: 'Package',
  amount_minor: 'Amount',
  price_minor: 'Price',
  total_minor: 'Total',
  balance_minor: 'Balance',
  status: 'Status',
  created_at: 'Created',
  updated_at: 'Updated',
  verified_at: 'Verified',
  initiated_at: 'Initiated',
};

function labelFor(key: string): string {
  if (LABELS[key]) return LABELS[key];
  return key
    .replace(/_minor$/, '')
    .replace(/_at$/, '')
    .replaceAll('_', ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function isDate(value: string): boolean {
  return /^\d{4}-\d{2}-\d{2}(?:[T ][\d:.]+(?:Z|[+-]\d{2}:?\d{2})?)?$/.test(value);
}

function cell(key: string, value: unknown): React.ReactNode {
  if (value === null || value === undefined || value === '') return '—';
  if (typeof value === 'boolean') return value ? 'Yes' : 'No';
  if (typeof value === 'number') {
    if (key.endsWith('_minor')) return formatKes(value);
    if (key.endsWith('_pct')) return `${value}%`;
    return value.toLocaleString('en-KE');
  }
  if (typeof value === 'string') {
    if (key.endsWith('_minor') && /^\d+$/.test(value)) return formatKes(Number(value));
    if (isDate(value)) return formatNairobi(value);
    if (key === 'status' || key.endsWith('_status')) {
      const tone =
        /active|succeeded|paid|approved|resolved|online|complete/i.test(value)
          ? 'success'
          : /pending|grace|warning|provision|review|open/i.test(value)
            ? 'warning'
            : /failed|suspended|cancelled|overdue|rejected|offline/i.test(value)
              ? 'danger'
              : 'neutral';
      return <Badge variant={tone}>{value.replaceAll('_', ' ')}</Badge>;
    }
    return value.length > 80 ? `${value.slice(0, 77)}…` : value;
  }
  if (Array.isArray(value)) return `${value.length} item${value.length === 1 ? '' : 's'}`;
  return '—';
}

function columnsFor(rows: Row[], hidden: string[], max: number): string[] {
  const keys: string[] = [];
  for (const row of rows) {
    for (const key of Object.keys(row)) {
      if (hidden.includes(key) || keys.includes(key)) continue;
      const value = row[key];
      if (typeof value === 'object' && value !== null) continue;
      keys.push(key);
    }
  }
  const priority = ['id', 'name', 'phone', 'status', 'amount_minor', 'created_at'];
  return keys
    .sort((a, b) => {
      const ai = priority.indexOf(a);
      const bi = priority.indexOf(b);
      return (ai === -1 ? 99 : ai) - (bi === -1 ? 99 : bi);
    })
    .slice(0, max);
}

export async function DataView({
  screen,
  title,
  kicker = 'Operations',
  description,
  endpoint,
  actions,
  emptyTitle = 'Nothing here yet',
  emptyDetail = 'Records appear here as soon as they are created.',
  detailBase,
  maxColumns = 8,
  hidden = [],
  filterId,
  filterKey = 'id',
  embedded = false,
}: DataViewProps) {
  const payload = await serverApi<unknown>(endpoint);
  const normalised = normalise(payload);
  const filtered = filterId
    ? normalised.rows.filter((row) => String(row[filterKey]) === filterId)
    : normalised.rows;
  const rows = filtered;
  const single = normalised.single || Boolean(filterId);
  const columns = columnsFor(rows, hidden, maxColumns);

  const content = (
    <>
        {payload === null ? (
          <div className="empty-state" role="alert">
            <span className="empty-state__icon" aria-hidden="true">!</span>
            <p className="empty-state__title">Could not load this page</p>
            <p className="empty-state__detail">
              The API did not return {title.toLowerCase()}. Check that the
              backend is running and that you are signed in, then try again.
            </p>
          </div>
        ) : rows.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">⊘</span>
            <p className="empty-state__title">{emptyTitle}</p>
            <p className="empty-state__detail">{emptyDetail}</p>
          </div>
        ) : single ? (
          <div className="card">
            <dl className="nou-detail-list">
              {Object.entries(rows[0] ?? {}).map(([key, value]) => (
                <div key={key} className="nou-detail-list__row">
                  <dt>{labelFor(key)}</dt>
                  <dd>{cell(key, value)}</dd>
                </div>
              ))}
            </dl>
          </div>
        ) : (
          <div className="card nou-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  {columns.map((key) => (
                    <th key={key} scope="col">{labelFor(key)}</th>
                  ))}
                  {detailBase ? <th scope="col"><span className="sr-only">Actions</span></th> : null}
                </tr>
              </thead>
              <tbody>
                {rows.map((row, index) => (
                  <tr key={String(row.id ?? index)}>
                    {columns.map((key) => (
                      <td key={key} className={typeof row[key] === 'number' ? 'mono nowrap' : undefined}>
                        {cell(key, row[key])}
                      </td>
                    ))}
                    {detailBase ? (
                      <td>
                        <a href={`${detailBase}/${String(row.id ?? '')}`}>Open</a>
                      </td>
                    ) : null}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
    </>
  );

  if (embedded) return content;

  return (
    <main data-screen={screen}>
      <div className="app-shell__content">
        <header className="app-shell__content-header">
          <p className="app-shell__kicker">{kicker}</p>
          <h1 className="app-shell__title">{title}</h1>
          {description ? <p className="app-shell__desc">{description}</p> : null}
        </header>

        {actions ? <div className="app-form__actions">{actions}</div> : null}
        {content}
      </div>
    </main>
  );
}
