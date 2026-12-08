'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { useParams } from 'next/navigation'
import { ArrowLeft } from 'lucide-react'
import { ApplyFlow } from '@/components/apply/ApplyFlow'
import { useApplyStrings } from '@/lib/apply/ui-strings'
import type { Lang } from '@/lib/strings'
import { loadSavedLanguage, PICKER_LANGUAGES, saveLanguage } from '@/lib/voice'

function ApplyScreen({ code, initialLang }: { code: string; initialLang: Lang }) {
  const [lang, setLang] = useState(initialLang)
  const t = useApplyStrings(lang)
  return (
    <>
      <div className="apply-no-print bg-[#1A6B3C] text-white">
        <div className="max-w-[720px] mx-auto flex items-center justify-between gap-3 px-4 py-2.5">
          <Link href="/full" className="inline-flex items-center gap-1.5 text-[13px] font-bold min-h-[40px]">
            <ArrowLeft size={16} aria-hidden="true" />
            SuvidhaAI
          </Link>
          <select
            value={lang}
            aria-label={t('flow.language')}
            onChange={(e) => {
              const next = e.target.value as Lang
              setLang(next)
              saveLanguage(next)
            }}
            className="bg-white/15 border border-white/30 rounded-[6px] text-[13px] font-semibold px-2 min-h-[36px] [&>option]:text-black"
          >
            {PICKER_LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>{l.label}</option>
            ))}
          </select>
        </div>
      </div>
      <div className="px-3 py-4 sm:px-4">
        <ApplyFlow schemeCode={code} lang={lang} />
      </div>
    </>
  )
}

/**
 * Deep link to the preparation flow of one scheme. The address holds the scheme code and nothing
 * else: the language comes from the saved choice, and the search profile from sessionStorage.
 */
export default function ApplyPage() {
  const { code } = useParams<{ code: string }>()
  // Known only in the browser; nothing is drawn, and no text is fetched, in a language not chosen.
  const [lang, setLang] = useState<Lang | null>(null)
  useEffect(() => setLang(loadSavedLanguage() ?? 'hi-IN'), [])

  return <main className="min-h-screen bg-[#FAF7F2]">{lang && <ApplyScreen code={decodeURIComponent(code ?? '')} initialLang={lang} />}</main>
}
