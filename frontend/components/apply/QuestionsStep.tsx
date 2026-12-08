'use client'

import { FieldInput, Notice, Section, StepNav, StepTitle, type StepProps } from './parts'

/** Step 4: what this kind of scheme usually asks, and the conditions to confirm. The answers stay on the device. */
export function QuestionsStep({ kit, t, state }: StepProps) {
  const groups = [...new Set(kit.scheme_questions.map((q) => q.group ?? ''))]
  const nothing = kit.scheme_questions.length === 0 && kit.declarations.length === 0
  return (
    <div className="space-y-3">
      <StepTitle title={t('questions.title')} intro={t('questions.intro')} />
      <Notice tone="good">{t('questions.private')}</Notice>
      {nothing && <Notice>{t('questions.none')}</Notice>}

      {groups.map((group) => (
        <Section key={group} title={kit.groups[group] ?? t('questions.group_default')}>
          <div className="space-y-5">
            {kit.scheme_questions
              .filter((q) => (q.group ?? '') === group)
              .map((field) => (
                <FieldInput
                  key={field.key}
                  field={field}
                  t={t}
                  value={state.scheme.answers[field.key] ?? ''}
                  skipped={state.scheme.skipped.includes(field.key)}
                  onChange={(value) => state.setAnswer(field.key, value, field.type === 'text')}
                  onSkip={(skip) => state.setSkipped(field.key, skip)}
                />
              ))}
          </div>
        </Section>
      ))}

      {kit.declarations.length > 0 && (
        <Section title={t('questions.declarations_title')}>
          <p className="text-[12px] text-[#78716C] leading-[1.5] mb-2">{t('questions.declarations_body')}</p>
          <ul className="space-y-2">
            {kit.declarations.map((d) => (
              <li key={d.key}>
                <label className="flex items-start gap-2.5 text-[13px] text-[#1C1917] leading-[1.5] cursor-pointer min-h-[36px]">
                  <input
                    type="checkbox"
                    className="size-[18px] mt-0.5 flex-shrink-0 accent-[#E8690B]"
                    checked={!!state.scheme.confirmations[d.key]}
                    onChange={(e) => state.setConfirmation(d.key, e.target.checked)}
                    data-declaration={d.key}
                  />
                  {d.label}
                </label>
              </li>
            ))}
          </ul>
        </Section>
      )}
      <StepNav t={t} onBack={() => state.goTo('profile')} onNext={() => state.goTo('review')} nextLabel={t('questions.next')} />
    </div>
  )
}
