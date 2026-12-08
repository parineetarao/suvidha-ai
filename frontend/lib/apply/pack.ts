/**
 * The application pack, built on the device from what the user confirmed and entered. It is a
 * preparation sheet: nothing in it is sent anywhere, and it is not the official form.
 */
import type { ApplyKit, KitField } from './api'
import type { CommonProfile, DetailKey, SchemeState } from './state'
import type { UiKey } from './ui-strings'

export const DETAIL_LABELS: Record<DetailKey, UiKey> = {
  full_name: 'detail.full_name',
  date_of_birth: 'detail.date_of_birth',
  father_or_spouse_name: 'detail.father_or_spouse_name',
  pincode: 'detail.pincode',
  account_holder_name: 'detail.account_holder_name',
  bank_name: 'detail.bank_name',
  ifsc: 'detail.ifsc',
  branch: 'detail.branch',
  land_owner_name: 'detail.land_owner_name',
}

/** Details shown on every sheet, filled or not; the others appear only once they have a value. */
const ALWAYS: DetailKey[] = ['full_name', 'date_of_birth']

export interface AnswerRow {
  key: string
  /** A text key, or text that is already in the user's language (from the kit). */
  label: { key: UiKey } | { text: string }
  /** The label on the official portal, when the kit has a curated mapping for it. */
  officialLabel?: string
  /** What to show and copy. Empty when the user has to write it by hand. */
  value: string
}

/** The option's label for a select answer, the yes/no word for a flag, else the text itself. */
export function displayValue(field: KitField, raw: string | undefined): string {
  const value = raw?.trim() ?? ''
  if (!value) return ''
  return field.options.find((o) => o.value === value)?.label ?? value
}

export function buildAnswerSheet(kit: ApplyKit, common: CommonProfile, scheme: SchemeState): AnswerRow[] {
  const official = new Map((kit.portal_form?.fields ?? []).filter((f) => f.maps_to).map((f) => [f.maps_to as string, f.official_label]))
  const rows: AnswerRow[] = []
  for (const key of Object.keys(DETAIL_LABELS) as DetailKey[]) {
    const value = common.details[key] ?? ''
    if (value || ALWAYS.includes(key)) rows.push({ key, label: { key: DETAIL_LABELS[key] }, officialLabel: official.get(key), value })
  }
  const declined = (key: string) => scheme.skipped.includes(key)
  for (const field of kit.profile_fields) {
    rows.push({ key: field.key, label: { text: field.label }, officialLabel: official.get(field.key), value: declined(field.key) ? '' : displayValue(field, common.facts[field.key]) })
  }
  for (const field of kit.scheme_questions) {
    rows.push({ key: field.key, label: { text: field.label }, officialLabel: official.get(field.key), value: declined(field.key) ? '' : displayValue(field, scheme.answers[field.key]) })
  }
  return rows
}
