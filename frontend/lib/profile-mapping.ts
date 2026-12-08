import type { ProfileData } from "@/app/full/page"

import type { Lang } from "@/lib/strings"

/**
 * States and union territories for the application form's State list.
 * `name` (English) is the value the form keeps; `code` is what the server
 * stores in user_profiles.state_code (2 letters).
 */
export const INDIAN_STATES: { code: string; name: string; hi: string; mr: string; gu: string }[] = [
  { code: "AN", name: "Andaman and Nicobar Islands", hi: "अंडमान और निकोबार द्वीप समूह", mr: "अंदमान आणि निकोबार बेटे", gu: "આંદામાન અને નિકોબાર ટાપુઓ" },
  { code: "AP", name: "Andhra Pradesh", hi: "आंध्र प्रदेश", mr: "आंध्र प्रदेश", gu: "આંધ્ર પ્રદેશ" },
  { code: "AR", name: "Arunachal Pradesh", hi: "अरुणाचल प्रदेश", mr: "अरुणाचल प्रदेश", gu: "અરુણાચલ પ્રદેશ" },
  { code: "AS", name: "Assam", hi: "असम", mr: "आसाम", gu: "આસામ" },
  { code: "BR", name: "Bihar", hi: "बिहार", mr: "बिहार", gu: "બિહાર" },
  { code: "CH", name: "Chandigarh", hi: "चंडीगढ़", mr: "चंदीगड", gu: "ચંદીગઢ" },
  { code: "CG", name: "Chhattisgarh", hi: "छत्तीसगढ़", mr: "छत्तीसगड", gu: "છત્તીસગઢ" },
  { code: "DH", name: "Dadra and Nagar Haveli and Daman and Diu", hi: "दादरा और नगर हवेली और दमन और दीव", mr: "दादरा आणि नगर हवेली आणि दमण आणि दीव", gu: "દાદરા અને નગર હવેલી અને દમણ અને દીવ" },
  { code: "DL", name: "Delhi", hi: "दिल्ली", mr: "दिल्ली", gu: "દિલ્હી" },
  { code: "GA", name: "Goa", hi: "गोवा", mr: "गोवा", gu: "ગોવા" },
  { code: "GJ", name: "Gujarat", hi: "गुजरात", mr: "गुजरात", gu: "ગુજરાત" },
  { code: "HR", name: "Haryana", hi: "हरियाणा", mr: "हरियाणा", gu: "હરિયાણા" },
  { code: "HP", name: "Himachal Pradesh", hi: "हिमाचल प्रदेश", mr: "हिमाचल प्रदेश", gu: "હિમાચલ પ્રદેશ" },
  { code: "JK", name: "Jammu and Kashmir", hi: "जम्मू और कश्मीर", mr: "जम्मू आणि काश्मीर", gu: "જમ્મુ અને કાશ્મીર" },
  { code: "JH", name: "Jharkhand", hi: "झारखंड", mr: "झारखंड", gu: "ઝારખંડ" },
  { code: "KA", name: "Karnataka", hi: "कर्नाटक", mr: "कर्नाटक", gu: "કર્ણાટક" },
  { code: "KL", name: "Kerala", hi: "केरल", mr: "केरळ", gu: "કેરળ" },
  { code: "LA", name: "Ladakh", hi: "लद्दाख", mr: "लडाख", gu: "લદ્દાખ" },
  { code: "LD", name: "Lakshadweep", hi: "लक्षद्वीप", mr: "लक्षद्वीप", gu: "લક્ષદ્વીપ" },
  { code: "MP", name: "Madhya Pradesh", hi: "मध्य प्रदेश", mr: "मध्य प्रदेश", gu: "મધ્ય પ્રદેશ" },
  { code: "MH", name: "Maharashtra", hi: "महाराष्ट्र", mr: "महाराष्ट्र", gu: "મહારાષ્ટ્ર" },
  { code: "MN", name: "Manipur", hi: "मणिपुर", mr: "मणिपूर", gu: "મણિપુર" },
  { code: "ML", name: "Meghalaya", hi: "मेघालय", mr: "मेघालय", gu: "મેઘાલય" },
  { code: "MZ", name: "Mizoram", hi: "मिज़ोरम", mr: "मिझोरम", gu: "મિઝોરમ" },
  { code: "NL", name: "Nagaland", hi: "नागालैंड", mr: "नागालँड", gu: "નાગાલેન્ડ" },
  { code: "OD", name: "Odisha", hi: "ओडिशा", mr: "ओडिशा", gu: "ઓડિશા" },
  { code: "PY", name: "Puducherry", hi: "पुदुचेरी", mr: "पुदुच्चेरी", gu: "પુડુચેરી" },
  { code: "PB", name: "Punjab", hi: "पंजाब", mr: "पंजाब", gu: "પંજાબ" },
  { code: "RJ", name: "Rajasthan", hi: "राजस्थान", mr: "राजस्थान", gu: "રાજસ્થાન" },
  { code: "SK", name: "Sikkim", hi: "सिक्किम", mr: "सिक्कीम", gu: "સિક્કિમ" },
  { code: "TN", name: "Tamil Nadu", hi: "तमिलनाडु", mr: "तमिळनाडू", gu: "તમિલનાડુ" },
  { code: "TG", name: "Telangana", hi: "तेलंगाना", mr: "तेलंगणा", gu: "તેલંગાણા" },
  { code: "TR", name: "Tripura", hi: "त्रिपुरा", mr: "त्रिपुरा", gu: "ત્રિપુરા" },
  { code: "UP", name: "Uttar Pradesh", hi: "उत्तर प्रदेश", mr: "उत्तर प्रदेश", gu: "ઉત્તર પ્રદેશ" },
  { code: "UK", name: "Uttarakhand", hi: "उत्तराखंड", mr: "उत्तराखंड", gu: "ઉત્તરાખંડ" },
  { code: "WB", name: "West Bengal", hi: "पश्चिम बंगाल", mr: "पश्चिम बंगाल", gu: "પશ્ચિમ બંગાળ" },
]

/** The State list's options: the value is the English name, the label is in the user's language. */
export function stateOptions(lang: Lang): { value: string; label: string }[] {
  const key = lang === "hi-IN" ? "hi" : lang === "mr-IN" ? "mr" : lang === "gu-IN" ? "gu" : "name"
  return INDIAN_STATES.map((s) => ({ value: s.name, label: s[key] }))
}

/**
 * The 2-letter code for a state, whatever way it was written: "Maharashtra",
 * "maharashtra", "महाराष्ट्र" or "MH" all give "MH". The form now offers a
 * list, but a profile typed before that may hold any of these.
 */
export function stateCodeFor(state: string): string | undefined {
  const wanted = state.trim().toLowerCase()
  if (!wanted) return undefined
  const found = INDIAN_STATES.find((s) =>
    [s.name, s.hi, s.mr, s.gu, s.code].some((form) => form.toLowerCase() === wanted),
  )
  return found?.code
}

function toIntOrUndefined(value: string): number | undefined {
  const n = parseInt(value.replace(/[^\d]/g, ""), 10)
  return Number.isFinite(n) ? n : undefined
}

function toFloatOrUndefined(value: string): number | undefined {
  const n = parseFloat(value.replace(/[^\d.]/g, ""))
  return Number.isFinite(n) ? n : undefined
}

/** Approximates a date of birth from an age in years — the frontend
 * collects age, but the backend stores an actual birthdate. Jan 1 of the
 * implied birth year is a reasonable, honestly-approximate stand-in;
 * exact DOB was never actually collected by this form. */
export function ageToApproxDateOfBirth(age: string): string | undefined {
  const ageNum = parseInt(age, 10)
  if (!Number.isFinite(ageNum) || ageNum <= 0) return undefined
  const birthYear = new Date().getFullYear() - ageNum
  return `${birthYear}-01-01`
}

export function toUserPatchPayload(data: ProfileData) {
  return {
    full_name: data.fullName || undefined,
    date_of_birth: ageToApproxDateOfBirth(data.age),
  }
}

export function toProfilePutPayload(data: ProfileData) {
  return {
    state_code: stateCodeFor(data.state),
    district: data.district || undefined,
    occupation: data.occupation || undefined,
    annual_income_inr: toIntOrUndefined(data.income),
    gender: data.gender || undefined,
    family_size: toIntOrUndefined(data.familySize),
    land_area_acres: toFloatOrUndefined(data.landArea),
    land_ownership: data.landOwnership || undefined,
    bank_name: data.bankName || undefined,
    ifsc: data.ifscCode || undefined,
    // Only ever the last 4 digits — never the full account number, matching
    // the backend's account_last_four column design.
    account_last_four: data.accountNumber ? data.accountNumber.slice(-4) : undefined,
    extra_attrs: {
      land: data.land || undefined,
      aadhaarBankLinked: data.aadhaarBankLinked || undefined,
      currentHouse: data.currentHouse || undefined,
      bplCard: data.bplCard || undefined,
      rationCardType: data.rationCardType || undefined,
      businessType: data.businessType || undefined,
      businessAge: data.businessAge || undefined,
      existingLoan: data.existingLoan || undefined,
      maritalStatus: data.maritalStatus || undefined,
      lpgConnection: data.lpgConnection || undefined,
      girlChildAge: data.girlChildAge || undefined,
      qualification: data.qualification || undefined,
      institutionName: data.institutionName || undefined,
      farmerCategory: data.farmerCategory || undefined,
      surveyNumber: data.surveyNumber || undefined,
      course: data.course || undefined,
      yearOfStudy: data.yearOfStudy || undefined,
      marksOrPercentage: data.marksOrPercentage || undefined,
    },
  }
}