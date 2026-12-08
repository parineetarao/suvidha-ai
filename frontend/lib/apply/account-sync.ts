/**
 * Opt-in copy of a tracker entry to the signed-in user's account, through the existing applications
 * API. Only the scheme's id and a status are sent: no reference number, profile detail or answer.
 */
import { ApiError } from '@/lib/api-client'
import { createApplication, listApplications, updateApplication, type ApplicationOut } from '@/lib/applications'
import type { TrackerStatus } from './tracker'

/** "partial": the application is on the account, but the server's status rules did not accept this status yet. */
export type SyncOutcome = 'synced' | 'partial'

const rejected = (err: unknown) => err instanceof ApiError && err.status === 400

export async function syncApplication(schemeId: string, status: TrackerStatus): Promise<SyncOutcome> {
  let application: ApplicationOut | undefined
  try {
    application = await createApplication(schemeId)
  } catch (err) {
    if (!rejected(err)) throw err
    // The account already has an application for this scheme.
    application = (await listApplications()).find((a) => a.scheme_id === schemeId)
    if (!application) throw err
  }
  if (status === 'preparing' || application.status === status) return 'synced'
  try {
    await updateApplication(application.id, { status })
    return 'synced'
  } catch (err) {
    if (rejected(err)) return 'partial'
    throw err
  }
}
