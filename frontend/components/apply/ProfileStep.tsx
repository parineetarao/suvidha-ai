'use client'

import { FieldInput, Notice, Section, StepNav, StepTitle, type StepProps } from './parts'

/** Step 3: only the eligibility facts this scheme needs, each with its reason. */
export function ProfileStep({ kit, t, state }: StepProps) {
  return (
    <div className="space-y-3">
      <StepTitle title={t('profile.title')} intro={t('profile.intro')} />
      {kit.profile_fields.length === 0 ? (
        <Notice tone="good">{t('profile.none')}</Notice>
      ) : (
        <Section>
          <div className="space-y-5">
            {kit.profile_fields.map((field) => (
              <FieldInput
                key={field.key}
                field={field}
                t={t}
                value={state.common.facts[field.key] ?? ''}
                skipped={state.scheme.skipped.includes(field.key)}
                onChange={(value) => state.setFact(field.key, value)}
                onSkip={(skip) => state.setSkipped(field.key, skip)}
              />
            ))}
          </div>
        </Section>
      )}
      <Notice>{t('profile.sent_note')}</Notice>
      <StepNav t={t} onBack={() => state.goTo('documents')} onNext={() => state.goTo('questions')} />
    </div>
  )
}
