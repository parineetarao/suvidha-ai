/**
 * What page analytics may report. Nothing from the application-preparation pages, and for every
 * other page the address without its query string and hash, which can hold what a user searched for.
 */
export interface AnalyticsEvent {
  type: 'pageview' | 'event'
  url: string
}

export const PRIVATE_PATH = '/apply'

export function isPrivatePath(pathname: string | null | undefined): boolean {
  return !!pathname && (pathname === PRIVATE_PATH || pathname.startsWith(`${PRIVATE_PATH}/`))
}

export function filterAnalyticsEvent<T extends AnalyticsEvent>(event: T): T | null {
  if (event.url.includes(PRIVATE_PATH)) return null
  return { ...event, url: event.url.split(/[?#]/)[0] }
}
