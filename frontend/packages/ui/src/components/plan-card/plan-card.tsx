/**
 * PlanCard — shared component.
 *
 * Presents a purchasable package with its price, validity and selection state.
 * The whole card is a button so keyboard users get one obvious target.
 */

import { cn } from '../../lib/cn';
import { Badge } from '../badge';

export interface PlanCardProps {
  name: string;
  price: string;
  period: string;
  description?: string;
  features?: string[];
  selected?: boolean;
  onSelect?: () => void;
  disabled?: boolean;
  className?: string;
}

export function PlanCard({
  name,
  price,
  period,
  description,
  features = [],
  selected,
  onSelect,
  disabled,
  className,
}: PlanCardProps) {
  return (
    <button
      type="button"
      className={cn(
        'card nou-plan-card',
        selected && 'nou-plan-card--selected',
        className,
      )}
      onClick={onSelect}
      disabled={disabled}
      aria-pressed={selected}
    >
      <span className="nou-plan-card__head">
        <span className="card__title">{name}</span>
        {selected ? <Badge variant="info">Selected</Badge> : null}
      </span>
      <span className="nou-plan-card__price">{price}</span>
      <span className="card__meta">{period}</span>
      {description ? <span className="card__desc">{description}</span> : null}
      {features.length > 0 ? (
        <ul className="nou-plan-card__features">
          {features.map((feature) => (
            <li key={feature}>{feature}</li>
          ))}
        </ul>
      ) : null}
    </button>
  );
}
