'use client'

import { useState } from 'react'
import { Trash2 } from 'lucide-react'
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader,
  AlertDialogTitle, AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { loadTracker } from '@/lib/apply/tracker'
import type { Translate } from '@/lib/apply/ui-strings'

/** "Clear my data", shown on every step. Asks once, and offers to delete the saved application notes too. */
export function ClearDataButton({ t, onClear }: { t: Translate; onClear: (alsoTracker: boolean) => void }) {
  const [hasTracker, setHasTracker] = useState(false)
  const [alsoTracker, setAlsoTracker] = useState(false)
  return (
    <AlertDialog
      onOpenChange={(open) => {
        if (!open) return
        setHasTracker(loadTracker().length > 0)
        setAlsoTracker(false)
      }}
    >
      <AlertDialogTrigger asChild>
        <button
          type="button"
          className="apply-no-print inline-flex items-center gap-1.5 text-[12px] font-bold text-[#78716C] border border-[#E7E0D8] bg-white rounded-[8px] px-3 min-h-[40px] hover:border-[#DC2626] hover:text-[#DC2626] transition-colors"
          data-testid="clear-data"
        >
          <Trash2 size={14} aria-hidden="true" />
          {t('clear.button')}
        </button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{t('clear.title')}</AlertDialogTitle>
          <AlertDialogDescription>{t('clear.body')}</AlertDialogDescription>
        </AlertDialogHeader>
        {hasTracker && (
          <label className="flex items-start gap-2 text-[13px] text-[#1C1917] leading-[1.5] cursor-pointer">
            <input type="checkbox" className="size-4 mt-0.5 accent-[#DC2626]" checked={alsoTracker} onChange={(e) => setAlsoTracker(e.target.checked)} data-testid="clear-tracker-too" />
            {t('clear.tracker_too')}
          </label>
        )}
        <AlertDialogFooter>
          <AlertDialogCancel>{t('clear.cancel')}</AlertDialogCancel>
          <AlertDialogAction className="bg-[#DC2626] text-white hover:bg-[#B91C1C]" onClick={() => onClear(alsoTracker)} data-testid="clear-confirm">
            {t('clear.confirm')}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
