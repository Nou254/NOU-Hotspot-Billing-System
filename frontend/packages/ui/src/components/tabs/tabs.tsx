/**
 * Tabs — shared component.
 * Specification: docs/design-system/components.md
 */

import { useState } from 'react';
import { cn } from '../../lib/cn';

interface TabsProps {
  items: { value: string; label: string; content: React.ReactNode }[];
  defaultValue?: string;
  className?: string;
}

export function Tabs({ items, defaultValue, className }: TabsProps) {
  const [active, setActive] = useState(defaultValue ?? items[0]?.value ?? '');

  return (
    <div className={cn('tabs', className)}>
      <div className="tabs__list" role="tablist">
        {items.map((item) => (
          <button
            key={item.value}
            className={cn(
              'tabs__tab',
              active === item.value && 'tabs__tab--active',
            )}
            onClick={() => setActive(item.value)}
            role="tab"
            aria-selected={active === item.value}
          >
            {item.label}
          </button>
        ))}
      </div>
      <div className="tabs__panel" role="tabpanel">
        {items.find((i) => i.value === active)?.content}
      </div>
    </div>
  );
}
