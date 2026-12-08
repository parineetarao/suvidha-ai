import type { Metadata } from 'next'
import Link from 'next/link'

export const metadata: Metadata = {
  title: 'Privacy - SuvidhaAI',
  description: 'What SuvidhaAI collects, where it is kept, and how to have it deleted.',
}

const CONTACT_EMAIL = 'suvidhaaiofficial@gmail.com'
const LAST_UPDATED = '8 December 2026'

// Each statement below describes what the code does today. When the code
// changes what it collects, stores or sends to another company, change this
// page in the same commit.
const SECTIONS: { title: string; points: string[] }[] = [
  {
    title: 'You can use SuvidhaAI without an account',
    points: [
      'Searching for schemes, reading scheme details, checking documents and finding a CSC centre all work without logging in.',
      'Without an account, nothing you type into the application form is sent to us or saved.',
    ],
  },
  {
    title: 'What we keep when you create an account',
    points: [
      'Your email address or mobile number, which we use to send you a one-time login code.',
      'Your name, and a date of birth worked out from the age you enter.',
      'The details you enter in the application form: state, district, occupation, yearly income, gender, family size, land details, and your answers to the questions for the scheme you chose.',
      'Your bank name, IFSC code and the last 4 digits of your account number. Your full account number never leaves your device.',
      'The applications you start, and their status.',
    ],
  },
  {
    title: 'Your documents stay on your device',
    points: [
      'When you check a document, the photo is read inside your browser. The photo and the text on it are not uploaded to us.',
      'If you are logged in, we save only the result: the type of document, which checks passed, and the last 4 characters of its number.',
      'Your browser keeps a short summary of each check so you do not have to repeat it. The "Clear data" button on the document check screen removes it.',
      'We never ask for, and never store, your full Aadhaar number.',
    ],
  },
  {
    title: 'What you type and say',
    points: [
      'The text of your search is sent to our server to find schemes. To understand and translate it, our server passes that text to an AI service run by another company (Groq, Google or Cerebras).',
      'If you use the microphone, your browser may turn your speech into text using its own speech service, run by the company that makes your browser. On browsers without that service, the recording is sent to our server, turned into text there, and not kept.',
      'When you press Listen, the text to be read aloud is sent to our server and on to Google to produce the audio.',
      'Do not say or type your Aadhaar number, bank account number or passwords into the search box.',
    ],
  },
  {
    title: 'Your location',
    points: [
      'We ask for your location only when you look for a CSC centre. It is sent to our server to find centres near you and is not saved.',
      'If you refuse, you can enter a PIN code instead. Maps and directions open in Google Maps, which has its own privacy policy.',
    ],
  },
  {
    title: 'What is stored in your browser',
    points: [
      'A login cookie that keeps you signed in for up to 30 days, and a copy of your name and contact so the page can show who is logged in.',
      'The language you chose, the schemes you starred, and the document check summaries described above.',
      'Logging out removes the login cookie and the copy of your name and contact.',
    ],
  },
  {
    title: 'Who else receives information',
    points: [
      'The companies that deliver your login code by email or SMS receive your email address or mobile number.',
      'The AI, speech and maps services named above receive only what is described there.',
      'Our hosting provider records anonymous visit counts for the website.',
      'We do not sell your information, and we do not show advertisements.',
    ],
  },
  {
    title: 'SuvidhaAI is not a government website',
    points: [
      'SuvidhaAI helps you find schemes and prepare an application. It does not submit your application to any government department, and it does not decide whether you are eligible.',
      'Scheme details come from official sources and can change. Confirm them on the official website or at a CSC centre before you apply.',
    ],
  },
  {
    title: 'Seeing, correcting or deleting your information',
    points: [
      'You can see your contact details, and add a second one, on the Account page. You can replace your application details by filling the application form again.',
      'We keep your account until you ask us to delete it. To have your account and everything saved with it deleted, write to us from the email address or mobile number you registered with.',
    ],
  },
]

export default function PrivacyPage() {
  return (
    <main className="min-h-screen bg-[#FAF7F2] px-5 sm:px-8 py-10">
      <div className="max-w-[720px] mx-auto">
        <Link href="/" className="text-[12px] font-bold text-[#1A6B3C] hover:underline">
          ← SuvidhaAI
        </Link>
        <h1 className="text-[28px] font-bold text-[#1C1917] mt-4" style={{ fontFamily: 'var(--font-libre-baskerville)' }}>
          Privacy
        </h1>
        <p className="text-[12px] text-[#78716C] mt-1">Last updated: {LAST_UPDATED}</p>
        <p className="text-[14px] text-[#57534E] leading-[1.7] mt-4">
          This page says what SuvidhaAI collects when you use it, where that information is kept, who else
          receives it, and how you can have it deleted.
        </p>

        {SECTIONS.map((section) => (
          <section key={section.title} className="mt-7">
            <h2 className="text-[17px] font-bold text-[#1C1917]" style={{ fontFamily: 'var(--font-libre-baskerville)' }}>
              {section.title}
            </h2>
            <ul className="mt-2 space-y-2 list-disc pl-5">
              {section.points.map((point) => (
                <li key={point} className="text-[14px] text-[#44403C] leading-[1.7]">{point}</li>
              ))}
            </ul>
          </section>
        ))}

        <section className="mt-7 bg-white border border-[#E7E0D8] rounded-[10px] p-5">
          <h2 className="text-[17px] font-bold text-[#1C1917]" style={{ fontFamily: 'var(--font-libre-baskerville)' }}>
            Contact
          </h2>
          <p className="text-[14px] text-[#44403C] leading-[1.7] mt-2">
            For any question about your information, or to ask for it to be deleted, write to{' '}
            <a href={`mailto:${CONTACT_EMAIL}`} className="text-[#1A6B3C] font-bold hover:underline">{CONTACT_EMAIL}</a>.
          </p>
        </section>
      </div>
    </main>
  )
}
