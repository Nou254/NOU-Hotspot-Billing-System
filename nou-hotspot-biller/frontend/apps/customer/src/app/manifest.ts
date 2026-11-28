import type { MetadataRoute } from 'next';

import { buildManifest } from '@nou/ui/src/pwa/manifest';

export default function manifest(): MetadataRoute.Manifest {
  return buildManifest({
    name: 'N.O.U. Hotspot — My account',
    shortName: 'My account',
    description: 'Manage your internet subscription, payments and devices.',
    shortcuts: [
      { name: 'Renew', url: '/renew', description: 'Buy or renew a package' },
      { name: 'Receipts', url: '/payments', description: 'Payment history and receipts' },
    ],
  }) as MetadataRoute.Manifest;
}
