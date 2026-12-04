import type { MetadataRoute } from 'next';

import { buildManifest } from '@nou/ui/src/pwa/manifest';

export default function manifest(): MetadataRoute.Manifest {
  return buildManifest({
    name: 'N.O.U. ISP Admin',
    shortName: 'ISP Admin',
    description: 'Operate subscribers, packages, routers and billing.',
    shortcuts: [
      { name: 'Dashboard', url: '/dashboard' },
      { name: 'Subscribers', url: '/subscribers' },
      { name: 'Transactions', url: '/transactions' },
    ],
  }) as MetadataRoute.Manifest;
}
