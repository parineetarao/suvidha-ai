'use client'

import { useEffect, useState } from 'react'
import { Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { syncApplication, type SyncOutcome } from '@/lib/apply/account-sync'
import type { ApplyKit } from '@/lib/apply/api'
import { clearTracker, loadTracker, removeTrackerEntry, TRACKER_LIMIT, TRACKER_STATUSES, upsertTrackerEntry, type TrackerEntry, type TrackerStatus } from '@/lib/apply/tracker'
import type { Translate, UiKey } from '@/lib/apply/ui-strings'
import { useAuth } from '@/lib/auth-context'
import { Notice, OUTLINE, PRIMARY, Section } from './parts'

const STATUS_TEXT: Record<TrackerStatus, UiKey> = {
  preparing: 'tracker.status_preparing',
  docs_pending: 'tracker.status_docs_pending',
  submitted: 'tracker.status_submitted',
  under_review: 'tracker.status_under_review',
  approved: 'tracker.status_approved',
  rejected: 'tracker.status_rejected',
}

const SYNC_TEXT: Record<SyncOutcome | 'failed', { key: UiKey; tone: 'good' | 'warn' | 'bad' }> = {
  synced: { key: 'tracker.sync_done', tone: 'good' },
  partial: { key: 'tracker.sync_partial', tone: 'warn' },
  failed: { key: 'tracker.sync_failed', tone: 'bad' },
}

const INPUT = 'mt-1 w-full border-[1.5px] border-[#E7E0D8] bg-white rounded-[8px] px-3 py-2.5 min-h-[44px] text-[#1C1917]'

/** An optional note of where an application stands, kept on this device only until the user deletes it. */
export function ApplicationTracker({ kit, t }: { kit: ApplyKit; t: Translate }) {
  const { isAuthenticated } = useAuth()
  const [entries, setEntries] = useState<TrackerEntry[]>([])
  const [status, setStatus] = useState<TrackerStatus>('preparing')
  const [reference, setReference] = useState('')
  const [alsoAccount, setAlsoAccount] = useState(false)
  const [sync, setSync] = useState<SyncOutcome | 'failed' | 'working' | null>(null)

  useEffect(() => {
    const stored = loadTracker()
    setEntries(stored)
    const mine = stored.find((e) => e.scheme_code === kit.scheme_code)
    if (mine) {
      setStatus(mine.status)
      setReference(mine.reference)
    }
  }, [kit.scheme_code])

  const save = async () => {
    setEntries(upsertTrackerEntry({ scheme_code: kit.scheme_code, scheme_name: kit.name, date: new Date().toISOString().slice(0, 10), status, reference }))
    if (!isAuthenticated || !alsoAccount) return
    setSync('working')
    try {
      setSync(await syncApplication(kit.scheme_id, status))
    } catch {
      setSync('failed')
    }
  }

  return (
    <Section title={t('tracker.title')}>
      <p className="text-[12.5px] text-[#57534E] leading-[1.6] mb-3">{t('tracker.intro', { limit: TRACKER_LIMIT })}</p>
      <form
        className="grid gap-2 sm:grid-cols-2"
        onSubmit={(e) => {
          e.preventDefault()
          void save()
        }}
      >
        <label className="block text-[11.5px] font-semibold text-[#57534E]">
          {t('tracker.status')}
          <select value={status} onChange={(e) => setStatus(e.target.value as TrackerStatus)} className={INPUT} style={{ fontSize: 16 }} data-testid="tracker-status">
            {TRACKER_STATUSES.map((s) => (
              <option key={s} value={s}>{t(STATUS_TEXT[s])}</option>
            ))}
          </select>
        </label>
        <label className="block text-[11.5px] font-semibold text-[#57534E]">
          {t('tracker.reference')}
          <input type="text" value={reference} maxLength={40} autoComplete="off" onChange={(e) => setReference(e.target.value)} className={INPUT} style={{ fontSize: 16 }} data-testid="tracker-reference" />
        </label>
        {isAuthenticated && (
          <label className="sm:col-span-2 flex items-start gap-2 text-[12px] text-[#57534E] leading-[1.5] cursor-pointer">
            <input type="checkbox" className="size-4 mt-0.5 accent-[#E8690B]" checked={alsoAccount} onChange={(e) => setAlsoAccount(e.target.checked)} />
            {t('tracker.sync_optin')}
          </label>
        )}
        <Button type="submit" className={`${PRIMARY} sm:col-span-2`} disabled={sync === 'working'} data-testid="tracker-save">
          {t('tracker.save')}
        </Button>
      </form>
      {sync && sync !== 'working' && (
        <div className="mt-2">
          <Notice tone={SYNC_TEXT[sync].tone} role="status">{t(SYNC_TEXT[sync].key)}</Notice>
        </div>
      )}

      {entries.length > 0 && (
        <div className="mt-4">
          <div className="flex items-center justify-between gap-2 mb-2">
            <p className="text-[12.5px] font-bold text-[#1C1917]">{t('tracker.saved_title')}</p>
            <Button
              type="button"
              variant="outline"
              size="sm"
              className={`${OUTLINE} min-h-[36px]`}
              onClick={() => {
                clearTracker()
                setEntries([])
              }}
              data-testid="tracker-delete-all"
            >
              <Trash2 aria-hidden="true" />
              {t('tracker.delete_all')}
            </Button>
          </div>
          <ul className="space-y-2" data-testid="tracker-entries">
            {entries.map((entry) => (
              <li key={entry.scheme_code} className="flex items-start justify-between gap-2 border border-[#E7E0D8] rounded-[8px] p-2.5">
                <div className="min-w-0 text-[12px]">
                  <p className="text-[13px] font-bold text-[#1C1917] break-words">{entry.scheme_name}</p>
                  <p className="text-[#57534E]">
                    {t(STATUS_TEXT[entry.status] ?? 'tracker.status_preparing')} · {entry.date}
                  </p>
                  {entry.reference && <p className="text-[#57534E] break-all">{t('tracker.reference_short', { reference: entry.reference })}</p>}
                </div>
                <button
                  type="button"
                  onClick={() => setEntries(removeTrackerEntry(entry.scheme_code))}
                  aria-label={t('tracker.delete_one', { name: entry.scheme_name })}
                  className="flex-shrink-0 size-10 flex items-center justify-center rounded-[8px] border border-[#FECACA] bg-[#FEF2F2] text-[#DC2626] hover:bg-[#FEE2E2]"
                >
                  <Trash2 size={15} aria-hidden="true" />
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Section>
  )
}
