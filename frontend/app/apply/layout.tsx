import type { Metadata } from 'next'

/**
 * The application-preparation pages tell other sites nothing about themselves: no referrer (also
 * set as a response header in next.config.mjs) and no indexing. Page analytics are off here, see
 * components/SafeAnalytics.tsx.
 */
export const metadata: Metadata = {
  title: 'Application preparation - SuvidhaAI',
  referrer: 'no-referrer',
  robots: { index: false, follow: false },
}

export default function ApplyLayout({ children }: { children: React.ReactNode }) {
  return children
}
