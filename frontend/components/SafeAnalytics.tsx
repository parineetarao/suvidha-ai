'use client'

import { Analytics } from '@vercel/analytics/next'
import { usePathname } from 'next/navigation'
import { filterAnalyticsEvent, isPrivatePath } from '@/lib/apply/analytics-filter'

/** Page analytics, switched off on the application-preparation pages and stripped of query strings elsewhere. */
export function SafeAnalytics() {
  const pathname = usePathname()
  if (isPrivatePath(pathname)) return null
  return <Analytics beforeSend={filterAnalyticsEvent} />
}
