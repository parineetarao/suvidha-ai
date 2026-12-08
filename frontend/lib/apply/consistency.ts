/**
 * Compares what the checked documents say with each other and with the profile, on the device.
 * A difference is a common reason for rejection; it is not proof that anything is wrong, and a
 * match is not proof that a document is genuine.
 */
import { compareNames } from '@/lib/document-readiness/name-matching'
import type { ApplyKit } from './api'
import { dateKey, type CommonProfile, type SchemeState } from './state'

export type ConsistencyCode = 'name_mismatch' | 'name_variation' | 'dob_mismatch' | 'state_mismatch'

export interface ConsistencyIssue {
  code: ConsistencyCode
  /** Keys of the two documents (or of the one document, for a difference with the profile). */
  docKeys: string[]
}

export interface ConsistencyReport {
  /** Documents that had a readable name, date of birth or state. */
  compared: { names: number; dates: number; states: number }
  issues: ConsistencyIssue[]
}

const same = (a: string, b: string) => a.trim().toLowerCase() === b.trim().toLowerCase()

/** The first document is the reference; identity documents come first in most checklists. */
export function checkConsistency(kit: ApplyKit, common: CommonProfile, scheme: SchemeState): ConsistencyReport {
  const seen = kit.documents.flatMap((doc) => {
    const s = scheme.docs[doc.key]?.seen
    return s ? [{ key: doc.key, ...s }] : []
  })
  const issues: ConsistencyIssue[] = []

  const names = seen.filter((d) => d.name)
  for (const other of names.slice(1)) {
    const { label } = compareNames(names[0].name, other.name)
    if (label === 'mismatch') issues.push({ code: 'name_mismatch', docKeys: [names[0].key, other.key] })
    else if (label === 'minor_variation') issues.push({ code: 'name_variation', docKeys: [names[0].key, other.key] })
  }

  const dates = seen.filter((d) => dateKey(d.date_of_birth))
  for (const other of dates.slice(1)) {
    if (dateKey(other.date_of_birth) !== dateKey(dates[0].date_of_birth)) issues.push({ code: 'dob_mismatch', docKeys: [dates[0].key, other.key] })
  }

  const states = seen.filter((d) => d.state)
  const profileState = common.facts.state
  if (profileState) {
    for (const doc of states) {
      if (!same(doc.state!, profileState)) issues.push({ code: 'state_mismatch', docKeys: [doc.key] })
    }
  }
  return { compared: { names: names.length, dates: dates.length, states: states.length }, issues }
}
