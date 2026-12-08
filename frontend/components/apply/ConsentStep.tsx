'use client'

import { Send, ShieldCheck, Smartphone } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Notice, PRIMARY, Section, SensitivityBadge, StepTitle, type StepProps } from './parts'

/** Step 0: what stays on the device, what is sent and why, before anything is asked. */
export function ConsentStep({ kit, t, state }: StepProps) {
  // The first two entries describe the request itself (scheme and language), in fixed words.
  const facts = kit.privacy.sent.filter((item) => item.label)
  return (
    <div className="space-y-3">
      <StepTitle title={t('consent.title')} intro={t('consent.intro')} />

      <Section title={<span className="flex items-center gap-2"><Smartphone size={16} className="text-[#1A6B3C]" aria-hidden="true" />{t('consent.stays_title')}</span>}>
        <p className="text-[12.5px] text-[#57534E] leading-[1.6] mb-2">{t('consent.stays_body')}</p>
        <ul className="list-disc pl-5 space-y-1 text-[12.5px] text-[#1C1917]" data-testid="never-sent">
          {kit.privacy.never_sent.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      </Section>

      <Section title={<span className="flex items-center gap-2"><Send size={15} className="text-[#E8690B]" aria-hidden="true" />{t('consent.sent_title')}</span>}>
        <p className="text-[12.5px] text-[#57534E] leading-[1.6] mb-2">{t('consent.sent_body')}</p>
        <ul className="space-y-2 text-[12.5px]" data-testid="sent-list">
          <li>
            <span className="font-bold text-[#1C1917]">{t('consent.sent_scheme')}</span>
            <span className="block text-[#78716C]">{t('consent.sent_scheme_why')}</span>
          </li>
          <li>
            <span className="font-bold text-[#1C1917]">{t('consent.sent_language')}</span>
            <span className="block text-[#78716C]">{t('consent.sent_language_why')}</span>
          </li>
          {facts.map((item) => (
            <li key={item.field}>
              <span className="flex items-center gap-2 flex-wrap">
                <span className="font-bold text-[#1C1917]">{item.label}</span>
                <SensitivityBadge level={item.sensitivity} t={t} />
              </span>
              <span className="block text-[#78716C]">{item.purpose}</span>
            </li>
          ))}
        </ul>
        <p className="text-[12px] text-[#57534E] leading-[1.6] mt-3">{facts.length ? t('consent.sent_optional') : t('consent.sent_none')}</p>
        <p className="text-[12px] text-[#57534E] leading-[1.6] mt-1">{t('consent.not_stored')}</p>
      </Section>

      <Notice tone="warn">{t('consent.search_note')}</Notice>
      <Notice>
        <span className="flex items-start gap-2">
          <ShieldCheck size={15} className="flex-shrink-0 mt-0.5" aria-hidden="true" />
          <span>
            {t('consent.no_authority')} {t('consent.expiry')}
          </span>
        </span>
      </Notice>

      <Button type="button" className={`${PRIMARY} w-full`} onClick={() => state.patchScheme({ consent: true, step: 'eligibility' })} data-testid="consent-accept">
        {t('consent.accept')}
      </Button>
    </div>
  )
}
