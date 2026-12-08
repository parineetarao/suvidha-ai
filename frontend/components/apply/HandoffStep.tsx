'use client'

import { useState } from 'react'
import { ExternalLink, LocateFixed, MapPin, Search, ShieldAlert } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { getCscsInArea, getCscsNearby, type CscInArea, type KitPortal } from '@/lib/apply/api'
import { INDIAN_STATES } from '@/lib/apply/states'
import type { Translate } from '@/lib/apply/ui-strings'
import { getCurrentPosition } from '@/lib/csc'
import { ApplicationTracker } from './ApplicationTracker'
import { Notice, OUTLINE, PRIMARY, Section, StepNav, StepTitle, type StepProps } from './parts'

const LINK = 'inline-flex items-center justify-center gap-2 rounded-[8px] px-4 py-3 text-[13.5px] font-bold min-h-[44px] w-full sm:w-auto'

/** Host of a plain https address, or undefined. */
function httpsHost(url: string | null | undefined): string | undefined {
  try {
    const parsed = new URL(url ?? '')
    return parsed.protocol === 'https:' ? parsed.hostname : undefined
  } catch {
    return undefined
  }
}

/**
 * The way out to the official site. A link is called official only when the backend judged its
 * host a government domain; otherwise the government's own scheme directory is offered. The
 * destination is told nothing about where the visitor came from.
 */
function PortalLink({ portal, t }: { portal: KitPortal; t: Translate }) {
  const official = portal.is_government_domain && portal.url ? httpsHost(portal.url) : undefined
  const directory = httpsHost(portal.myscheme_url)
  const directoryOk = !!directory && (directory === 'myscheme.gov.in' || directory.endsWith('.myscheme.gov.in'))
  return (
    <Section title={t('handoff.portal_title')}>
      {official ? (
        <div className="space-y-2.5" data-testid="official-portal">
          <p className="text-[12.5px] text-[#57534E]">{t('handoff.portal_host')}</p>
          <p className="text-[17px] font-extrabold text-[#1C1917] break-all" data-testid="portal-host">{official}</p>
          <Notice tone="warn">
            <span className="flex items-start gap-2">
              <ShieldAlert size={15} className="flex-shrink-0 mt-0.5" aria-hidden="true" />
              {t('handoff.lookalike')}
            </span>
          </Notice>
          {portal.is_document && <p className="text-[12px] text-[#57534E]">{t('handoff.portal_document')}</p>}
          <a href={portal.url!} target="_blank" rel="noopener noreferrer" referrerPolicy="no-referrer" className={`${LINK} bg-[#1A6B3C] text-white hover:bg-[#155a32]`} data-testid="open-official-portal">
            <ExternalLink size={16} aria-hidden="true" />
            {t('handoff.open_portal')}
          </a>
        </div>
      ) : (
        <div className="space-y-2.5" data-testid="no-official-portal">
          <p className="text-[12.5px] text-[#57534E] leading-[1.6]">{t('handoff.no_portal')}</p>
          {directoryOk && (
            <>
              <p className="text-[15px] font-extrabold text-[#1C1917] break-all">{directory}</p>
              <a href={portal.myscheme_url} target="_blank" rel="noopener noreferrer" referrerPolicy="no-referrer" className={`${LINK} bg-[#1A6B3C] text-white hover:bg-[#155a32]`} data-testid="open-myscheme">
                <ExternalLink size={16} aria-hidden="true" />
                {t('handoff.open_myscheme')}
              </a>
            </>
          )}
        </div>
      )}
      <p className="text-[12px] text-[#78716C] leading-[1.5] mt-3">{t('handoff.we_do_not_submit')}</p>
    </Section>
  )
}

type CscStatus = 'idle' | 'loading' | 'done' | 'denied' | 'failed'

/** Nearest CSC by a one-time location, or by a place picked by hand. The position is never put in state or storage. */
function CscFinder({ t }: { t: Translate }) {
  const [status, setStatus] = useState<CscStatus>('idle')
  const [centres, setCentres] = useState<CscInArea[]>([])
  const [place, setPlace] = useState({ state: '', district: '' })

  const run = async (load: () => Promise<CscInArea[]>) => {
    setStatus('loading')
    try {
      setCentres(await load())
      setStatus('done')
    } catch (err) {
      setStatus(typeof GeolocationPositionError !== 'undefined' && err instanceof GeolocationPositionError ? 'denied' : 'failed')
    }
  }
  const byLocation = () =>
    run(async () => {
      const { coords } = await getCurrentPosition()
      return getCscsNearby(coords.latitude, coords.longitude)
    })

  return (
    <Section title={t('csc.title')}>
      <p className="text-[12.5px] text-[#57534E] leading-[1.6] mb-3">{t('csc.intro')}</p>
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="border border-[#E7E0D8] rounded-[8px] p-3 space-y-2">
          <p className="text-[12.5px] font-bold text-[#1C1917]">{t('csc.by_location')}</p>
          <p className="text-[11.5px] text-[#78716C] leading-[1.5]">{t('csc.location_consent')}</p>
          <Button type="button" variant="outline" className={`${OUTLINE} w-full`} onClick={byLocation} disabled={status === 'loading'} data-testid="csc-locate">
            <LocateFixed aria-hidden="true" />
            {t('csc.use_location')}
          </Button>
        </div>
        <form
          className="border border-[#E7E0D8] rounded-[8px] p-3 space-y-2"
          onSubmit={(e) => {
            e.preventDefault()
            if (place.state) void run(() => getCscsInArea(place.state, place.district.trim()))
          }}
        >
          <p className="text-[12.5px] font-bold text-[#1C1917]">{t('csc.by_place')}</p>
          <label className="block text-[11.5px] font-semibold text-[#57534E]">
            {t('csc.state')}
            <select
              value={place.state}
              onChange={(e) => setPlace({ ...place, state: e.target.value })}
              className="mt-1 w-full border-[1.5px] border-[#E7E0D8] bg-white rounded-[8px] px-3 py-2.5 min-h-[44px] text-[#1C1917]"
              style={{ fontSize: 16 }}
              data-testid="csc-state"
            >
              <option value="">{t('field.choose')}</option>
              {INDIAN_STATES.map((name) => (
                <option key={name} value={name}>{name}</option>
              ))}
            </select>
          </label>
          <label className="block text-[11.5px] font-semibold text-[#57534E]">
            {t('csc.district')}
            <input
              type="text"
              value={place.district}
              maxLength={60}
              autoComplete="off"
              onChange={(e) => setPlace({ ...place, district: e.target.value })}
              className="mt-1 w-full border-[1.5px] border-[#E7E0D8] bg-white rounded-[8px] px-3 py-2.5 min-h-[44px] text-[#1C1917]"
              style={{ fontSize: 16 }}
              data-testid="csc-district"
            />
          </label>
          <Button type="submit" className={`${PRIMARY} w-full`} disabled={!place.state || status === 'loading'} data-testid="csc-search">
            <Search aria-hidden="true" />
            {t('csc.search')}
          </Button>
        </form>
      </div>

      <div className="mt-3" aria-live="polite" data-testid="csc-results" data-status={status}>
        {status === 'loading' && <Notice role="status">{t('csc.loading')}</Notice>}
        {status === 'denied' && <Notice tone="warn">{t('csc.denied')}</Notice>}
        {status === 'failed' && <Notice tone="bad" role="alert">{t('csc.failed')}</Notice>}
        {status === 'done' && centres.length === 0 && <Notice>{t('csc.none')}</Notice>}
        {status === 'done' && centres.length > 0 && (
          <ul className="space-y-2">
            {centres.map((c) => (
              <li key={c.id} className="flex items-start gap-2 border border-[#E7E0D8] rounded-[8px] p-2.5">
                <MapPin size={15} className="flex-shrink-0 mt-0.5 text-[#E8690B]" aria-hidden="true" />
                <div className="min-w-0">
                  <p className="text-[13px] font-bold text-[#1C1917]">{c.name}</p>
                  <p className="text-[12px] text-[#57534E] break-words">{c.address}</p>
                  {c.distance_km != null && <p className="text-[11.5px] font-semibold text-[#78716C]">{t('csc.distance', { km: c.distance_km.toFixed(1) })}</p>}
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Section>
  )
}

/** Step 7: leave for the official portal or a CSC, and keep a note of the application if wanted. */
export function HandoffStep({ kit, t, state }: StepProps) {
  return (
    <div className="space-y-3">
      <StepTitle title={t('handoff.title')} intro={t('handoff.intro')} />
      <PortalLink portal={kit.portal} t={t} />
      <CscFinder t={t} />
      <ApplicationTracker key={state.epoch} kit={kit} t={t} />
      <StepNav t={t} onBack={() => state.goTo('pack')} />
    </div>
  )
}
