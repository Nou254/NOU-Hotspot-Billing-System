import type { MetadataRoute } from 'next';

import { buildManifest } from '@nou/ui/src/pwa/manifest';

export default function manifest(): MetadataRoute.Manifest {
  return buildManifest({
    name: 'N.O.U. Hotspot',
    shortName: 'Hotspot',
    description: 'Buy a package, redeem a voucher, or sign your ISP up.',
    shortcuts: [{ name: 'Sign up', url: '/signup', description: 'Register an ISP' }],
  }) as MetadataRoute.Manifest;
}
