import type { MetadataRoute } from 'next';

import { buildManifest } from '@nou/ui/src/pwa/manifest';

export default function manifest(): MetadataRoute.Manifest {
  return buildManifest({
    name: 'N.O.U. Hotspot — Connect',
    shortName: 'Hotspot',
    description: 'Buy a package or redeem a voucher to get online.',
  }) as MetadataRoute.Manifest;
}
