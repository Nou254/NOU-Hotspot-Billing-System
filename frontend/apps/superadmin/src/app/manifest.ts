import type { MetadataRoute } from 'next';

import { buildManifest } from '@nou/ui/src/pwa/manifest';

export default function manifest(): MetadataRoute.Manifest {
  return buildManifest({
    name: 'N.O.U. Platform',
    shortName: 'Platform',
    description: 'Tenants, plans, invoices, enforcement and platform revenue.',
    shortcuts: [
      { name: 'Tenants', url: '/tenants' },
      { name: 'Revenue', url: '/revenue' },
      { name: 'Enforcement', url: '/enforcement' },
    ],
  }) as MetadataRoute.Manifest;
}
