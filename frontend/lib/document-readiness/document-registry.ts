/**
 * Everything the app knows about each document type, in one declarative table: names, the words
 * that identify it, how its key details are validated, how its number is masked, and how much of
 * it can be checked on the device. To support a new document, add its id to DOCUMENT_TYPES in
 * types.ts and an entry here; the tests fail until the backend list matches.
 */
import type { Lang } from '@/lib/strings'
import { DOCUMENT_TYPES, type DocumentFields, type DocumentType, type FieldKey, type IdKey, type IssueKey, type TypeMatch, type ValidatorResult } from './types'
import { findBankName } from './field-extraction'
import { editSimilarity } from './name-matching'
import { normalizeOcrDigits } from './text-utils'
import {
  findAadhaar, findAccountNumber, findDrivingLicence, findEshramUan, findIfsc, findJobCard, findPan, findPassport,
  findRationCardNumber, findUdid, findUdyam, findVoterId, isMaskedAadhaar, maskedId, validateAadhaar, validateBankPassbook,
  validateDrivingLicence, validateEshram, validateJobCard, validatePan, validatePassport, validateUdyam, validateVoterId,
} from './validators'

export interface ValidationContext {
  text: string
  fields: DocumentFields
  /** The name from the user's profile, if known. */
  profileName?: string
}

/** What the device can say about this type. Shown to the user as a note (DR.localChecks). */
export type LocalCheck = 'checksum' | 'format' | 'text' | 'photo' | 'none'

export interface DocumentTypeInfo {
  id: DocumentType
  labels: Record<Lang, string>
  /** Phrase and weight. Around 3 points identify a type on their own, so only distinctive titles get that much. */
  keywords: [string, number][]
  /** Phrases that point to a different document. */
  negative: [string, number][]
  /** Extra points when the type's own number or layout is present. */
  pattern?: (text: string) => number
  /** Layout of the printed code, letter (A) or digit (9) by position. Lets OCR settle look-alikes. */
  template?: string
  validate: (ctx: ValidationContext) => ValidatorResult
  /** Formats the last four characters for display. */
  mask: (last4: string) => string
  localCheck: LocalCheck
  /** For a requirement that several documents satisfy. */
  accepts?: DocumentType[]
}

type Labels = [en: string, hi: string, mr: string, ta: string, te: string, kn: string, ml: string, bn: string, gu: string, pa: string]
const LABEL_ORDER: Lang[] = ['en-IN', 'hi-IN', 'mr-IN', 'ta-IN', 'te-IN', 'kn-IN', 'ml-IN', 'bn-IN', 'gu-IN', 'pa-IN']
const labels = (...values: Labels) => Object.fromEntries(LABEL_ORDER.map((lang, i) => [lang, values[i]])) as Record<Lang, string>

const maskWith = (prefix: string) => (last4: string) => `${prefix}${last4}`
const DOTS = maskWith('•••• ')

/**
 * Certificates carry no checkable number. The level only says whether the key detail was read;
 * missing authority or dates are reported but never fail the document.
 */
function certificate(key: FieldKey[], keyMissing: IssueKey, alsoExpected: Partial<Record<FieldKey, IssueKey>> = {}) {
  return ({ fields }: ValidationContext): ValidatorResult => {
    const found = key.some((k) => fields[k])
    const reasons: IssueKey[] = found ? [] : [keyMissing]
    for (const [field, issue] of Object.entries(alsoExpected)) if (!fields[field as FieldKey]) reasons.push(issue)
    return { level: found ? 'format_only' : 'unreadable', extracted: {}, reasons: [...new Set(reasons)] }
  }
}

const noCheck = (): ValidatorResult => ({ level: 'format_only', extracted: {}, reasons: [] })

const entries: DocumentTypeInfo[] = [
  {
    id: 'aadhaar',
    labels: labels('Aadhaar Card', 'आधार कार्ड', 'आधार कार्ड', 'ஆதார் அட்டை', 'ఆధార్ కార్డు', 'ಆಧಾರ್ ಕಾರ್ಡ್', 'ആധാർ കാർഡ്', 'আধার কার্ড', 'આધાર કાર્ડ', 'ਆਧਾਰ ਕਾਰਡ'),
    keywords: [
      ['unique identification authority of india', 4], ['uidai', 3], ['aadhaar', 2], ['aadhar', 2], ['आधार', 2], ['मेरा आधार मेरी पहचान', 3],
      ['माझे आधार माझी ओळख', 3], ['भारतीय विशिष्ट पहचान प्राधिकरण', 4], ['government of india', 1], ['भारत सरकार', 1], ['year of birth', 1], ['enrolment no', 1],
    ],
    negative: [['income tax department', 4], ['election commission', 4], ['eshram', 4], ['passbook', 3], ['certificate', 1.5], ['ration card', 3]],
    pattern: (t) => (isMaskedAadhaar(t) ? 3 : findAadhaar(t)?.checksum ? 3 : 0),
    validate: ({ text }) => validateAadhaar(text),
    mask: maskWith('XXXX XXXX '),
    localCheck: 'checksum',
  },
  {
    id: 'pan_card',
    labels: labels('PAN Card', 'पैन कार्ड', 'पॅन कार्ड', 'பான் அட்டை', 'పాన్ కార్డు', 'ಪ್ಯಾನ್ ಕಾರ್ಡ್', 'പാൻ കാർഡ്', 'প্যান কার্ড', 'પાન કાર્ડ', 'ਪੈਨ ਕਾਰਡ'),
    keywords: [
      ['income tax department', 4], ['permanent account number', 4], ['आयकर विभाग', 4], ['स्थायी लेखा संख्या', 4], ['govt of india', 1], ['भारत सरकार', 0.5],
    ],
    negative: [['account holder', 2], ['udyam', 3], ['passbook', 3]],
    pattern: (t) => ((findPan(t)?.fixes ?? 9) <= 1 ? 3 : 0),
    template: 'AAAAA9999A',
    validate: ({ text, fields, profileName }) => validatePan(text, [fields.full_name?.value, profileName]),
    mask: maskWith('XXXXXX'),
    localCheck: 'format',
  },
  {
    id: 'voter_id',
    labels: labels('Voter ID Card', 'मतदाता पहचान पत्र', 'मतदार ओळखपत्र', 'வாக்காளர் அடையாள அட்டை', 'ఓటరు గుర్తింపు కార్డు', 'ಮತದಾರರ ಗುರುತಿನ ಚೀಟಿ', 'വോട്ടർ ഐഡി കാർഡ്', 'ভোটার আইডি কার্ড', 'મતદાર ઓળખપત્ર', 'ਵੋਟਰ ਪਛਾਣ ਪੱਤਰ'),
    keywords: [
      ['election commission of india', 4], ['elector photo identity card', 4], ['भारत निर्वाचन आयोग', 4], ['निर्वाचक फोटो पहचान पत्र', 4], ['मतदार फोटो ओळखपत्र', 4],
      ['elector', 1.5], ['electoral registration officer', 3], ['assembly constituency', 2], ['epic no', 2],
    ],
    negative: [],
    pattern: (t) => ((findVoterId(t)?.fixes ?? 9) === 0 ? 1.5 : 0),
    template: 'AAA9999999',
    validate: ({ text }) => validateVoterId(text),
    mask: maskWith('XXXXXX'),
    localCheck: 'format',
  },
  {
    id: 'driving_licence',
    labels: labels('Driving Licence', 'ड्राइविंग लाइसेंस', 'वाहन चालक परवाना', 'ஓட்டுநர் உரிமம்', 'డ్రైవింగ్ లైసెన్స్', 'ಚಾಲನಾ ಪರವಾನಗಿ', 'ഡ്രൈവിംഗ് ലൈസൻസ്', 'ড্রাইভিং লাইসেন্স', 'ડ્રાઇવિંગ લાઇસન્સ', 'ਡਰਾਈਵਿੰਗ ਲਾਇਸੈਂਸ'),
    keywords: [
      ['driving licence', 4], ['driving license', 4], ['union of india', 1], ['licence no', 2], ['transport department', 2], ['motor vehicle', 2], ['cov', 1.5], ['lmv', 1.5],
      ['mcwg', 1.5], ['blood group', 1], ['ड्राइविंग लाइसेंस', 4], ['चालन अनुज्ञप्ति', 4], ['वाहन चालक परवाना', 4], ['valid till', 0.5],
    ],
    negative: [],
    pattern: (t) => (findDrivingLicence(t) ? 2.5 : 0),
    template: 'AA9999999999999',
    validate: ({ text }) => validateDrivingLicence(text),
    mask: maskWith('XXXX-XXXXXXX'),
    localCheck: 'format',
  },
  {
    id: 'passport',
    labels: labels('Passport', 'पासपोर्ट', 'पासपोर्ट', 'பாஸ்போர்ட்', 'పాస్‌పోర్ట్', 'ಪಾಸ್‌ಪೋರ್ಟ್', 'പാസ്‌പോർട്ട്', 'পাসপোর্ট', 'પાસપોર્ટ', 'ਪਾਸਪੋਰਟ'),
    keywords: [
      ['republic of india', 3], ['passport no', 3], ['passport', 1.5], ['भारत गणराज्य', 3], ['पासपोर्ट', 1.5], ['given name', 2], ['surname', 1.5], ['nationality', 1],
      ['place of issue', 1.5], ['country code', 1.5],
    ],
    negative: [['passport size', 3], ['photograph', 1]],
    pattern: (t) => (/P<IND/i.test(t.replace(/\s/g, '')) ? 3 : 0) + (findPassport(t) ? 1 : 0),
    template: 'A9999999',
    validate: ({ text }) => validatePassport(text),
    mask: maskWith('XXXX'),
    localCheck: 'checksum',
  },
  {
    id: 'bank_passbook',
    labels: labels('Bank Passbook or Cancelled Cheque', 'बैंक पासबुक या रद्द चेक', 'बँक पासबुक किंवा रद्द केलेला चेक', 'வங்கி பாஸ்புக் அல்லது ரத்து செய்த காசோலை', 'బ్యాంక్ పాస్‌బుక్ లేదా రద్దు చేసిన చెక్కు', 'ಬ್ಯಾಂಕ್ ಪಾಸ್‌ಬುಕ್ ಅಥವಾ ರದ್ದಾದ ಚೆಕ್', 'ബാങ്ക് പാസ്ബുക്ക് അല്ലെങ്കിൽ റദ്ദാക്കിയ ചെക്ക്', 'ব্যাঙ্ক পাসবুক বা বাতিল চেক', 'બેંક પાસબુક અથવા રદ કરેલો ચેક', 'ਬੈਂਕ ਪਾਸਬੁੱਕ ਜਾਂ ਰੱਦ ਕੀਤਾ ਚੈੱਕ'),
    keywords: [
      ['passbook', 3], ['savings bank', 2], ['account holder', 2], ['ifsc', 2.5], ['micr', 1.5], ['cif no', 2], ['account no', 1.5], ['account number', 0.5], ['a/c no', 2],
      ['or bearer', 3], ['rupees', 1], ['cancelled', 1.5], ['nomination', 1], ['पासबुक', 3], ['बचत खाता', 2], ['खाता संख्या', 2], ['खाते क्रमांक', 2], ['शाखा', 1],
    ],
    negative: [['permanent account number', 3], ['income tax department', 3], ['udyam', 4]],
    pattern: (t) => (findIfsc(t) ? 2 : 0) + (findBankName(t) ? 1 : 0) + (findAccountNumber(t) && findIfsc(t) ? 1 : 0),
    validate: ({ text }) => validateBankPassbook(text),
    mask: DOTS,
    localCheck: 'format',
  },
  {
    id: 'income_certificate',
    labels: labels('Income Certificate', 'आय प्रमाण पत्र', 'उत्पन्नाचा दाखला', 'வருமானச் சான்றிதழ்', 'ఆదాయ ధృవీకరణ పత్రం', 'ಆದಾಯ ಪ್ರಮಾಣಪತ್ರ', 'വരുമാന സർട്ടിഫിക്കറ്റ്', 'আয়ের শংসাপত্র', 'આવકનો દાખલો', 'ਆਮਦਨ ਸਰਟੀਫਿਕੇਟ'),
    keywords: [
      ['income certificate', 4], ['annual income', 3], ['family income', 2.5], ['certificate of income', 4], ['आय प्रमाण पत्र', 4], ['वार्षिक आय', 3], ['उत्पन्नाचा दाखला', 4],
      ['वार्षिक उत्पन्न', 3], ['उत्पन्न', 1.5], ['from all sources', 1.5],
    ],
    negative: [['income tax', 3], ['caste certificate', 2], ['non creamy layer', 2]],
    validate: certificate(['annual_income'], 'incomeAmountNotFound', { issuing_authority: 'issuingAuthorityNotFound', issue_date: 'dateOrRefNotFound' }),
    mask: DOTS,
    localCheck: 'text',
  },
  {
    id: 'caste_certificate',
    labels: labels('Caste Certificate', 'जाति प्रमाण पत्र', 'जात प्रमाणपत्र', 'சாதிச் சான்றிதழ்', 'కుల ధృవీకరణ పత్రం', 'ಜಾತಿ ಪ್ರಮಾಣಪತ್ರ', 'ജാതി സർട്ടിഫിക്കറ്റ്', 'জাতি শংসাপত্র', 'જાતિનો દાખલો', 'ਜਾਤੀ ਸਰਟੀਫਿਕੇਟ'),
    keywords: [
      ['caste certificate', 4], ['community certificate', 4], ['scheduled caste', 2], ['scheduled tribe', 2], ['other backward class', 2], ['non creamy layer', 3],
      ['जाति प्रमाण पत्र', 4], ['जात प्रमाणपत्र', 4], ['जातीचे प्रमाणपत्र', 4], ['अनुसूचित जाति', 2], ['अनुसूचित जमाती', 2], ['इतर मागास', 2], ['अन्य पिछड़ा वर्ग', 2], ['recognised as', 1],
    ],
    negative: [['job card', 3], ['income certificate', 2]],
    validate: certificate(['category'], 'casteCategoryNotFound', { issuing_authority: 'issuingAuthorityNotFound' }),
    mask: DOTS,
    localCheck: 'text',
  },
  {
    id: 'domicile_certificate',
    labels: labels('Domicile or Residence Certificate', 'निवास (अधिवास) प्रमाण पत्र', 'अधिवास प्रमाणपत्र', 'இருப்பிடச் சான்றிதழ்', 'నివాస ధృవీకరణ పత్రం', 'ನಿವಾಸ ಪ್ರಮಾಣಪತ್ರ', 'താമസ സർട്ടിഫിക്കറ്റ്', 'আবাসিক শংসাপত্র', 'રહેઠાણનો દાખલો', 'ਰਿਹਾਇਸ਼ੀ ਸਰਟੀਫਿਕੇਟ'),
    keywords: [
      ['domicile certificate', 4], ['certificate of domicile', 4], ['age nationality and domicile', 4], ['residence certificate', 4], ['nativity certificate', 4], ['domicile', 2.5], ['domiciled', 3],
      ['permanent resident', 2], ['अधिवास प्रमाणपत्र', 4], ['अधिवास', 2.5], ['निवास प्रमाण पत्र', 4], ['मूल निवास', 3], ['रहिवासी दाखला', 4],
    ],
    negative: [['income certificate', 2], ['caste certificate', 2]],
    validate: certificate(['issuing_authority'], 'issuingAuthorityNotFound', { issue_date: 'dateOrRefNotFound' }),
    mask: DOTS,
    localCheck: 'text',
  },
  {
    id: 'ration_card',
    labels: labels('Ration Card', 'राशन कार्ड', 'रेशन कार्ड', 'ரேஷன் அட்டை', 'రేషన్ కార్డు', 'ಪಡಿತರ ಚೀಟಿ', 'റേഷൻ കാർഡ്', 'রেশন কার্ড', 'રેશન કાર્ડ', 'ਰਾਸ਼ਨ ਕਾਰਡ'),
    keywords: [
      ['ration card', 4], ['food and civil supplies', 3], ['food & civil supplies', 3], ['civil supplies', 2], ['fair price shop', 2.5], ['national food security', 2.5], ['antyodaya', 2],
      ['head of family', 1.5], ['राशन कार्ड', 4], ['रेशन कार्ड', 4], ['शिधापत्रिका', 4], ['खाद्य एवं नागरिक आपूर्ति', 3], ['अन्न व नागरी पुरवठा', 3], ['अन्न नागरी पुरवठा', 3],
    ],
    negative: [['job card', 3]],
    validate: ({ text }) => {
      const number = findRationCardNumber(text)
      const family = /member|family|परिवार|सदस्य|कुटुंब/i.test(text)
      const reasons: IssueKey[] = family ? [] : ['familyInfoNotFound']
      if (number) return { level: 'format_only', extracted: maskedId('ration_card', number, 'format_only'), reasons }
      return { level: 'unreadable', extracted: {}, reasons: ['idNotFound', ...reasons] }
    },
    mask: DOTS,
    localCheck: 'text',
  },
  {
    id: 'land_record',
    labels: labels('Land Record (7/12, 8A)', 'ज़मीन के कागज़ (7/12, खसरा-खतौनी)', 'जमिनीचे कागद (7/12, 8अ)', 'நில ஆவணம் (பட்டா)', 'భూమి రికార్డు (పట్టా)', 'ಭೂ ದಾಖಲೆ (ಪಹಣಿ)', 'ഭൂമി രേഖ', 'জমির রেকর্ড', 'જમીન રેકોર્ડ (7/12, 8-અ)', 'ਜ਼ਮੀਨ ਦਾ ਰਿਕਾਰਡ (ਜਮ੍ਹਾਂਬੰਦੀ)'),
    keywords: [
      ['7/12', 2], ['satbara', 3], ['record of rights', 3], ['land record', 3], ['survey number', 2], ['survey no', 2], ['gat no', 2], ['khata no', 1.5], ['khasra', 2.5],
      ['khatauni', 3], ['form 8a', 3], ['सातबारा', 3], ['गाव नमुना', 3], ['अधिकार अभिलेख', 3], ['भूमापन क्रमांक', 2.5], ['भोगवटादार', 2.5], ['गट क्रमांक', 2], ['खसरा', 2.5],
      ['खतौनी', 3], ['भूलेख', 3], ['hectare', 1], ['हेक्टर', 1],
    ],
    negative: [],
    validate: certificate(['survey_number'], 'landIdentifierNotFound'),
    mask: DOTS,
    localCheck: 'text',
  },
  {
    id: 'disability_certificate',
    labels: labels('Disability Certificate or UDID Card', 'दिव्यांगता प्रमाण पत्र या UDID कार्ड', 'दिव्यांग प्रमाणपत्र किंवा UDID कार्ड', 'மாற்றுத்திறனாளி சான்றிதழ் (UDID)', 'వికలాంగ ధృవీకరణ పత్రం (UDID)', 'ಅಂಗವೈಕಲ್ಯ ಪ್ರಮಾಣಪತ್ರ (UDID)', 'ഭിന്നശേഷി സർട്ടിഫിക്കറ്റ് (UDID)', 'প্রতিবন্ধী শংসাপত্র (UDID)', 'દિવ્યાંગતા પ્રમાણપત્ર (UDID)', 'ਅਪੰਗਤਾ ਸਰਟੀਫਿਕੇਟ (UDID)'),
    keywords: [
      ['disability certificate', 4], ['unique disability id', 4], ['udid', 3], ['persons with disabilities', 3], ['percentage of disability', 2.5], ['locomotor disability', 2.5],
      ['disability', 1.5], ['medical authority', 1], ['दिव्यांग', 3], ['दिव्यांगता प्रमाण पत्र', 4], ['दिव्यांगजन सशक्तिकरण', 4], ['अपंग प्रमाणपत्र', 4],
    ],
    negative: [],
    pattern: (t) => (findUdid(t) ? 3 : 0),
    validate: ({ text, fields }) => {
      const udid = findUdid(text)?.value
      const reasons: IssueKey[] = fields.disability_percentage ? [] : ['disabilityPercentNotFound']
      if (udid) return { level: 'format_only', extracted: maskedId('udid', udid, 'format_only'), reasons }
      return { level: fields.disability_percentage ? 'format_only' : 'unreadable', extracted: {}, reasons }
    },
    mask: DOTS,
    localCheck: 'format',
  },
  {
    id: 'birth_certificate',
    labels: labels('Birth Certificate', 'जन्म प्रमाण पत्र', 'जन्म दाखला', 'பிறப்புச் சான்றிதழ்', 'జనన ధృవీకరణ పత్రం', 'ಜನನ ಪ್ರಮಾಣಪತ್ರ', 'ജനന സർട്ടിഫിക്കറ്റ്', 'জন্ম শংসাপত্র', 'જન્મનો દાખલો', 'ਜਨਮ ਸਰਟੀਫਿਕੇਟ'),
    keywords: [
      ['birth certificate', 4], ['certificate of birth', 4], ['registration of births', 1.5], ['place of birth', 1.5], ['जन्म प्रमाण पत्र', 4], ['जन्म दाखला', 4], ['जन्म प्रमाणपत्र', 4],
      ['name of mother', 1], ['name of father', 0.5],
    ],
    negative: [['death certificate', 4], ['certificate of death', 4], ['date of death', 4], ['मृत्यु प्रमाण', 4], ['republic of india', 3]],
    validate: certificate(['date_of_birth'], 'dobNotFound', { issuing_authority: 'issuingAuthorityNotFound' }),
    mask: DOTS,
    localCheck: 'text',
  },
  {
    id: 'death_certificate',
    labels: labels('Death Certificate', 'मृत्यु प्रमाण पत्र', 'मृत्यू दाखला', 'இறப்புச் சான்றிதழ்', 'మరణ ధృవీకరణ పత్రం', 'ಮರಣ ಪ್ರಮಾಣಪತ್ರ', 'മരണ സർട്ടിഫിക്കറ്റ്', 'মৃত্যু শংসাপত্র', 'મરણનો દાખલો', 'ਮੌਤ ਦਾ ਸਰਟੀਫਿਕੇਟ'),
    keywords: [
      ['death certificate', 4], ['certificate of death', 4], ['date of death', 3], ['place of death', 2.5], ['name of deceased', 3], ['मृत्यु प्रमाण पत्र', 4], ['मृत्यू दाखला', 4],
      ['मृत्यू प्रमाणपत्र', 4], ['मृत्यु', 2],
    ],
    negative: [['birth certificate', 2], ['certificate of birth', 2]],
    validate: certificate(['issue_date'], 'dateOrRefNotFound', { issuing_authority: 'issuingAuthorityNotFound' }),
    mask: DOTS,
    localCheck: 'text',
  },
  {
    id: 'marriage_certificate',
    labels: labels('Marriage Certificate', 'विवाह प्रमाण पत्र', 'विवाह प्रमाणपत्र', 'திருமணச் சான்றிதழ்', 'వివాహ ధృవీకరణ పత్రం', 'ವಿವಾಹ ಪ್ರಮಾಣಪತ್ರ', 'വിവാഹ സർട്ടിഫിക്കറ്റ്', 'বিবাহ শংসাপত্র', 'લગ્ન પ્રમાણપત્ર', 'ਵਿਆਹ ਸਰਟੀਫਿਕੇਟ'),
    keywords: [
      ['marriage certificate', 4], ['certificate of marriage', 4], ['registration of marriage', 3], ['date of marriage', 2.5], ['solemnized', 2.5], ['name of husband', 1.5],
      ['name of wife', 1.5], ['bride', 1.5], ['विवाह प्रमाण पत्र', 4], ['विवाह प्रमाणपत्र', 4], ['विवाह नोंदणी', 3], ['विवाह', 2],
    ],
    negative: [],
    validate: certificate(['issue_date'], 'dateOrRefNotFound', { issuing_authority: 'issuingAuthorityNotFound' }),
    mask: DOTS,
    localCheck: 'text',
  },
  {
    id: 'marksheet',
    labels: labels('Marksheet', 'अंकतालिका (मार्कशीट)', 'गुणपत्रिका', 'மதிப்பெண் பட்டியல்', 'మార్కుల జాబితా', 'ಅಂಕಪಟ್ಟಿ', 'മാർക്ക് ലിസ്റ്റ്', 'মার্কশিট', 'ગુણપત્રક', 'ਅੰਕ ਸੂਚੀ'),
    keywords: [
      ['statement of marks', 4], ['marksheet', 4], ['mark sheet', 4], ['marks obtained', 3], ['maximum marks', 2], ['secondary education', 2], ['board of secondary', 2.5], ['seat no', 2],
      ['roll no', 1.5], ['examination', 1], ['grade', 0.5], ['गुणपत्रिका', 4], ['गुणपत्रक', 4], ['अंकतालिका', 4], ['अंक पत्र', 4], ['प्राप्तांक', 3], ['mathematics', 1],
    ],
    negative: [['bonafide', 4]],
    validate: ({ text }) =>
      /marks|grade|total|percentage|गुण|अंक/i.test(text) && /\d{2,3}/.test(normalizeOcrDigits(text))
        ? noCheck()
        : { level: 'unreadable', extracted: {}, reasons: ['typeUnconfirmed'] },
    mask: DOTS,
    localCheck: 'text',
  },
  {
    id: 'bonafide_letter',
    labels: labels('Bonafide Certificate or Admission Letter', 'बोनाफाइड या प्रवेश पत्र', 'बोनाफाईड किंवा प्रवेश पत्र', 'போனஃபைட் அல்லது சேர்க்கைக் கடிதம்', 'బోనఫైడ్ లేదా ప్రవేశ పత్రం', 'ಬೋನಫೈಡ್ ಅಥವಾ ಪ್ರವೇಶ ಪತ್ರ', 'ബോണഫൈഡ് അല്ലെങ്കിൽ പ്രവേശന കത്ത്', 'বোনাফাইড বা ভর্তির চিঠি', 'બોનાફાઇડ અથવા પ્રવેશ પત્ર', 'ਬੋਨਾਫਾਈਡ ਜਾਂ ਦਾਖ਼ਲਾ ਪੱਤਰ'),
    keywords: [
      ['bonafide certificate', 4], ['bonafide student', 4], ['bonafide', 3], ['bona fide', 3], ['admission letter', 4], ['is studying in', 2.5], ['academic year', 1.5], ['principal', 1.5],
      ['headmaster', 1.5], ['बोनाफाइड', 4], ['बोनाफाईड', 4], ['प्रवेश पत्र', 2.5], ['विद्यार्थी', 1.5], ['मुख्याध्यापक', 2], ['admission', 1],
    ],
    negative: [['statement of marks', 3], ['marks obtained', 3]],
    validate: ({ text }) =>
      /school|college|institut|universit|vidyalaya|विद्यालय|महाविद्यालय|शाळा/i.test(text)
        ? noCheck()
        : { level: 'unreadable', extracted: {}, reasons: ['typeUnconfirmed'] },
    mask: DOTS,
    localCheck: 'text',
  },
  {
    id: 'eshram_card',
    labels: labels('e-Shram Card', 'ई-श्रम कार्ड', 'ई-श्रम कार्ड', 'இ-ஷ்ரம் அட்டை', 'ఇ-శ్రమ్ కార్డు', 'ಇ-ಶ್ರಮ್ ಕಾರ್ಡ್', 'ഇ-ശ്രം കാർഡ്', 'ই-শ্রম কার্ড', 'ઈ-શ્રમ કાર્ડ', 'ਈ-ਸ਼੍ਰਮ ਕਾਰਡ'),
    keywords: [
      ['eshram', 4], ['e shram', 4], ['eshram card', 4], ['ministry of labour', 3], ['labour & employment', 2], ['universal account number', 2.5], ['unorganised worker', 3], ['ई-श्रम', 4],
      ['श्रम एवं रोजगार मंत्रालय', 3], ['uan', 1],
    ],
    negative: [],
    pattern: (t) => (findEshramUan(t) ? 1.5 : 0),
    validate: ({ text }) => validateEshram(text),
    mask: maskWith('XXXX XXXX '),
    localCheck: 'format',
  },
  {
    id: 'job_card',
    labels: labels('MGNREGA Job Card', 'मनरेगा जॉब कार्ड', 'मनरेगा जॉब कार्ड', 'மகாத்மா காந்தி வேலை அட்டை', 'ఉపాధి హామీ జాబ్ కార్డు', 'ನರೇಗಾ ಉದ್ಯೋಗ ಚೀಟಿ', 'തൊഴിലുറപ്പ് കാർഡ്', 'মনরেগা জব কার্ড', 'મનરેગા જોબ કાર્ડ', 'ਮਨਰੇਗਾ ਜੌਬ ਕਾਰਡ'),
    keywords: [
      ['job card', 4], ['mgnrega', 4], ['nrega', 3], ['mahatma gandhi national rural employment', 4], ['rural employment guarantee', 4], ['gram panchayat', 1], ['जॉब कार्ड', 4],
      ['मनरेगा', 4], ['रोजगार गारंटी', 3], ['रोजगार हमी', 3],
    ],
    negative: [],
    pattern: (t) => (findJobCard(t) ? 3 : 0),
    validate: ({ text }) => validateJobCard(text),
    mask: DOTS,
    localCheck: 'format',
  },
  {
    id: 'udyam_registration',
    labels: labels('Udyam Registration Certificate', 'उद्यम पंजीकरण प्रमाण पत्र', 'उद्यम नोंदणी प्रमाणपत्र', 'உத்யம் பதிவுச் சான்றிதழ்', 'ఉద్యం రిజిస్ట్రేషన్ పత్రం', 'ಉದ್ಯಮ್ ನೋಂದಣಿ ಪ್ರಮಾಣಪತ್ರ', 'ഉദ്യം രജിസ്ട്രേഷൻ സർട്ടിഫിക്കറ്റ്', 'উদ্যম নিবন্ধন শংসাপত্র', 'ઉદ્યમ નોંધણી પ્રમાણપત્ર', 'ਉਦਯਮ ਰਜਿਸਟ੍ਰੇਸ਼ਨ ਸਰਟੀਫਿਕੇਟ'),
    keywords: [
      ['udyam registration', 4], ['udyam', 2.5], ['micro small and medium enterprises', 3], ['micro small & medium enterprises', 3], ['name of enterprise', 2.5], ['msme', 1.5],
      ['उद्यम पंजीकरण', 4], ['उद्यम', 2],
    ],
    negative: [],
    pattern: (t) => (findUdyam(t) ? 3 : 0),
    validate: ({ text }) => validateUdyam(text),
    mask: maskWith('UDYAM-XX-XX-XXX'),
    localCheck: 'format',
  },
  {
    id: 'passport_photo',
    labels: labels('Passport-size Photo', 'पासपोर्ट आकार की फोटो', 'पासपोर्ट आकाराचा फोटो', 'பாஸ்போர்ட் அளவு புகைப்படம்', 'పాస్‌పోర్ట్ సైజు ఫోటో', 'ಪಾಸ್‌ಪೋರ್ಟ್ ಅಳತೆಯ ಫೋಟೋ', 'പാസ്‌പോർട്ട് സൈസ് ഫോട്ടോ', 'পাসপোর্ট সাইজের ছবি', 'પાસપોર્ટ સાઇઝ ફોટો', 'ਪਾਸਪੋਰਟ ਸਾਈਜ਼ ਫੋਟੋ'),
    keywords: [],
    negative: [],
    // A photo should carry almost no text; analyze.ts checks the picture itself.
    validate: ({ text }) =>
      (text.match(/[A-Za-zऀ-ॿ]{4,}/g) ?? []).length > 12 ? { level: 'invalid', extracted: {}, reasons: ['photoNotSuitable'] } : noCheck(),
    mask: DOTS,
    localCheck: 'photo',
  },
  {
    id: 'age_proof',
    labels: labels('Age Proof', 'आयु प्रमाण', 'वयाचा पुरावा', 'வயதுச் சான்று', 'వయస్సు రుజువు', 'ವಯಸ್ಸಿನ ಪುರಾವೆ', 'പ്രായം തെളിയിക്കുന്ന രേഖ', 'বয়সের প্রমাণ', 'ઉંમરનો પુરાવો', 'ਉਮਰ ਦਾ ਸਬੂਤ'),
    keywords: [],
    negative: [],
    accepts: ['birth_certificate', 'marksheet', 'aadhaar', 'pan_card', 'passport', 'driving_licence', 'voter_id'],
    validate: noCheck,
    mask: DOTS,
    localCheck: 'text',
  },
  {
    id: 'education_certificate',
    labels: labels('Education Certificate', 'शिक्षा प्रमाण पत्र', 'शैक्षणिक प्रमाणपत्र', 'கல்விச் சான்றிதழ்', 'విద్యా ధృవీకరణ పత్రం', 'ಶಿಕ್ಷಣ ಪ್ರಮಾಣಪತ್ರ', 'വിദ്യാഭ്യാസ സർട്ടിഫിക്കറ്റ്', 'শিক্ষাগত শংসাপত্র', 'શિક્ષણ પ્રમાણપત્ર', 'ਸਿੱਖਿਆ ਸਰਟੀਫਿਕੇਟ'),
    keywords: [],
    negative: [],
    accepts: ['marksheet', 'bonafide_letter'],
    validate: noCheck,
    mask: DOTS,
    localCheck: 'text',
  },
  {
    id: 'mobile_linked',
    labels: labels('Mobile number linked to Aadhaar', 'आधार से जुड़ा मोबाइल नंबर', 'आधारशी जोडलेला मोबाईल नंबर', 'ஆதாருடன் இணைந்த மொபைல் எண்', 'ఆధార్‌తో లింక్ అయిన మొబైల్ నంబర్', 'ಆಧಾರ್‌ಗೆ ಜೋಡಿಸಿದ ಮೊಬೈಲ್ ಸಂಖ್ಯೆ', 'ആധാറുമായി ബന്ധിപ്പിച്ച മൊബൈൽ നമ്പർ', 'আধারের সঙ্গে যুক্ত মোবাইল নম্বর', 'આધાર સાથે જોડાયેલ મોબાઇલ નંબર', 'ਆਧਾਰ ਨਾਲ ਜੁੜਿਆ ਮੋਬਾਈਲ ਨੰਬਰ'),
    keywords: [],
    negative: [],
    validate: noCheck,
    mask: DOTS,
    localCheck: 'none',
  },
  {
    id: 'other',
    labels: labels('Other Document', 'अन्य दस्तावेज़', 'इतर कागदपत्र', 'பிற ஆவணம்', 'ఇతర పత్రం', 'ಇತರ ದಾಖಲೆ', 'മറ്റ് രേഖ', 'অন্যান্য নথি', 'અન્ય દસ્તાવેજ', 'ਹੋਰ ਦਸਤਾਵੇਜ਼'),
    keywords: [],
    negative: [],
    validate: noCheck,
    mask: DOTS,
    localCheck: 'none',
  },
]

export const DOCUMENT_REGISTRY = Object.fromEntries(entries.map((e) => [e.id, e])) as Record<DocumentType, DocumentTypeInfo>

export function documentLabel(type: DocumentType, lang: Lang): string {
  return DOCUMENT_REGISTRY[type].labels[lang]
}

const ID_OWNER: Record<IdKey, DocumentType> = {
  aadhaar: 'aadhaar', pan: 'pan_card', voter_id: 'voter_id', driving_licence: 'driving_licence', passport: 'passport', account: 'bank_passbook',
  udid: 'disability_certificate', eshram: 'eshram_card', job_card: 'job_card', udyam: 'udyam_registration', ration_card: 'ration_card',
}

export function displayId(key: IdKey, last4: string): string {
  return DOCUMENT_REGISTRY[ID_OWNER[key]].mask(last4)
}

// --- Type detection ----------------------------------------------------------------------------

const fold = (s: string) =>
  s.toLowerCase().normalize('NFD').replace(/़/g, '').replace(/[^a-z0-9ऀ-ॿ/&]+/g, ' ').trim()

/**
 * How well a phrase is present, 0-1. Whole words only. Phrases of 8 or more characters may contain
 * a few misread letters; short ones must match exactly, or noise would match them.
 */
function phraseHit(words: string[], phrase: string): number {
  const target = fold(phrase)
  const size = target.split(' ').length
  let best = 0
  for (let i = 0; i + 1 <= words.length; i++) {
    // One word more or fewer, because OCR joins and splits words.
    for (let n = Math.max(1, size - 1); n <= size + 1 && i + n <= words.length; n++) {
      const window = words.slice(i, i + n).join(' ')
      if (window === target) return 1
      if (target.length < 8 || Math.abs(window.length - target.length) > 3) continue
      best = Math.max(best, editSimilarity(window.replace(/ /g, ''), target.replace(/ /g, '')))
    }
  }
  return best >= 0.8 ? best : 0
}

/** Points needed to name a type, and the lead needed to contradict what the user asked for. */
const DETECT_MIN = 3
const MISMATCH_LEAD = 1.5

export interface Detection {
  detectedType?: DocumentType
  typeMatch: TypeMatch
  score: number
}

const DETECTABLE = DOCUMENT_TYPES.filter((t) => DOCUMENT_REGISTRY[t].keywords.length > 0)

export function scoreTypes(text: string): Partial<Record<DocumentType, number>> {
  const words = fold(normalizeOcrDigits(text)).split(' ').filter(Boolean)
  const sum = (list: [string, number][]) => list.reduce((acc, [phrase, weight]) => acc + phraseHit(words, phrase) * weight, 0)
  const scores: Partial<Record<DocumentType, number>> = {}
  for (const type of DETECTABLE) {
    const info = DOCUMENT_REGISTRY[type]
    const positive = sum(info.keywords) + (info.pattern?.(text) ?? 0)
    scores[type] = positive > 0 ? positive - sum(info.negative) : 0
  }
  return scores
}

/** Names the document the text looks like, and whether that fits what was expected. */
export function detectDocumentType(text: string, expected: DocumentType): Detection {
  const scores = scoreTypes(text)
  const ranked = DETECTABLE.map((type) => ({ type, score: scores[type] ?? 0 })).sort((a, b) => b.score - a.score)
  const best = ranked[0]
  const accepted = DOCUMENT_REGISTRY[expected].accepts ?? [expected]
  const bestAccepted = ranked.find((r) => accepted.includes(r.type))

  if (bestAccepted && bestAccepted.score >= DETECT_MIN && best.score - bestAccepted.score < MISMATCH_LEAD) {
    return { detectedType: bestAccepted.type, typeMatch: 'match', score: bestAccepted.score }
  }
  if (best.score < DETECT_MIN || best.score - (bestAccepted?.score ?? 0) < MISMATCH_LEAD) return { typeMatch: 'unknown', score: best.score }
  return { detectedType: best.type, typeMatch: expected === 'other' ? 'unknown' : 'mismatch', score: best.score }
}

/** Type for a free-text requirement such as "Caste certificate (if applicable)". Mirrors classify_doc in scheme_kit.py. */
const LABEL_PATTERNS: [DocumentType, RegExp][] = [
  ['bank_passbook', /passbook|ifsc|cancel+ed cheque|bank\s*(?:account|statement|details|pass)/i],
  ['udyam_registration', /udyam|udyog\s*aadhaar|msme\s*(?:registration|certificate)/i],
  ['aadhaar', /aadhaar|aadhar|\buid\b/i],
  ['pan_card', /\bpan\b/i],
  ['income_certificate', /income\s*(?:certificate|proof)|salary\s*(?:certificate|slip)/i],
  ['caste_certificate', /caste|scheduled\s*(?:caste|tribe)|\bsc\b|\bst\b|\bobc\b|tribe\s*certificate/i],
  ['domicile_certificate', /domicile|residen|nativity|native\s*certificate/i],
  ['job_card', /job\s*card|nrega/i],
  ['eshram_card', /e[\s-]?shram/i],
  ['ration_card', /ration|\bbpl\b|antyodaya/i],
  ['birth_certificate', /birth\s*certificate/i],
  ['age_proof', /age\s*proof|date\s*of\s*birth|school\s*leaving/i],
  ['land_record', /\bland\b|7\/12|khasra|khatauni|patta|survey\s*number/i],
  ['disability_certificate', /disab|udid|divyang|handicap/i],
  ['death_certificate', /death\s*certificate|husband.*death/i],
  ['marriage_certificate', /marriage|wedding/i],
  ['marksheet', /mark\s*-?\s*sheet|statement\s*of\s*marks/i],
  ['bonafide_letter', /bona\s*-?\s*fide|admission\s*(?:letter|proof)/i],
  ['education_certificate', /result|degree|admission|enrol|school|college|fee\s*receipt/i],
  ['voter_id', /voter/i],
  ['driving_licence', /driving\s*licen[cs]e/i],
  ['passport', /passport(?![\s-]*(?:size|photo))/i],
  ['passport_photo', /photo/i],
  ['mobile_linked', /mobile\s*number|phone\s*number/i],
]

export function classifyLabel(label: string): DocumentType {
  return LABEL_PATTERNS.find(([, re]) => re.test(label))?.[0] ?? 'other'
}
