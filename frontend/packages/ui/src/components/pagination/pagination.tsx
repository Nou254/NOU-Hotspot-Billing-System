/**
 * Pagination — shared component.
 *
 * Builds page links from a callback, preserving the caller's query string.
 * The current page is marked with aria-current and the nav has a label.
 */

import { cn } from '../../lib/cn';

export function Pagination({
  page,
  pageCount,
  hrefForPage,
  className,
}: {
  page: number;
  pageCount: number;
  hrefForPage: (page: number) => string;
  className?: string;
}) {
  if (pageCount <= 1) return null;
  const pages = Array.from({ length: pageCount }, (_, index) => index + 1).filter(
    (candidate) =>
      candidate === 1 ||
      candidate === pageCount ||
      Math.abs(candidate - page) <= 1,
  );

  return (
    <nav className={cn('nou-pagination', className)} aria-label="Pagination">
      {page > 1 ? (
        <a className="btn btn--ghost btn--sm" href={hrefForPage(page - 1)}>
          Previous
        </a>
      ) : null}
      {pages.map((candidate, index) => (
        <span key={candidate} className="nou-pagination__item">
          {index > 0 && candidate - (pages[index - 1] ?? candidate) > 1 ? (
            <span aria-hidden="true">…</span>
          ) : null}
          <a
            className={cn(
              'btn btn--sm',
              candidate === page ? 'btn--primary' : 'btn--ghost',
            )}
            href={hrefForPage(candidate)}
            aria-current={candidate === page ? 'page' : undefined}
          >
            {candidate}
          </a>
        </span>
      ))}
      {page < pageCount ? (
        <a className="btn btn--ghost btn--sm" href={hrefForPage(page + 1)}>
          Next
        </a>
      ) : null}
    </nav>
  );
}
