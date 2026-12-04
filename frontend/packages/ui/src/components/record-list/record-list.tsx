/**
 * RecordList — presentational list used by app-specific screens.
 *
 * It renders a typed column set over already-loaded rows. It does not fetch, so
 * it works in both server and client components and keeps the data boundary in
 * the page.
 */

import { cn } from '../../lib/cn';

export type RecordColumn = {
  key: string;
  label: string;
  render?: (row: Record<string, unknown>) => React.ReactNode;
};

export function RecordList({
  rows,
  columns,
  emptyTitle = 'Nothing here yet',
  emptyDetail = 'Records appear here when they are available.',
  caption,
  className,
}: {
  rows: Record<string, unknown>[];
  columns: RecordColumn[];
  emptyTitle?: string;
  emptyDetail?: string;
  caption?: string;
  className?: string;
}) {
  if (rows.length === 0) {
    return (
      <div className="empty-state">
        <span className="empty-state__icon" aria-hidden="true">⊘</span>
        <p className="empty-state__title">{emptyTitle}</p>
        <p className="empty-state__detail">{emptyDetail}</p>
      </div>
    );
  }

  return (
    <div className={cn('card nou-table-wrap', className)}>
      <table className="data-table">
        {caption ? <caption className="app-form__hint">{caption}</caption> : null}
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.key} scope="col">{column.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={String(row.id ?? index)}>
              {columns.map((column) => (
                <td key={column.key}>
                  {column.render
                    ? column.render(row)
                    : row[column.key] === null || row[column.key] === undefined
                      ? '—'
                      : String(row[column.key])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
