/**
 * notification-preferences — application-specific component.
 *
 * Renders each notification channel as a labelled switch. The parent owns the
 * persisted preferences and applies optimistic updates.
 */

"use client";

import { Toggle } from "@nou/ui/src/components/toggle";

export function NotificationPreferences({
  preferences,
  onToggle,
}: {
  preferences: { event: string; label: string; channel: string; enabled: boolean }[];
  onToggle: (event: string, channel: string, enabled: boolean) => void;
}) {
  return (
    <div className="cp__panel">
      {preferences.map((preference) => (
        <Toggle
          key={`${preference.event}-${preference.channel}`}
          label={preference.label}
          description={`via ${preference.channel}`}
          checked={preference.enabled}
          onChange={(enabled) => onToggle(preference.event, preference.channel, enabled)}
        />
      ))}
    </div>
  );
}
