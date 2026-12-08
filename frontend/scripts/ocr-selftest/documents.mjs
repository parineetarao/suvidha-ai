/**
 * Text of the synthetic documents. Everything is invented: names are "Test User" style, and
 * Aadhaar numbers come from a random prefix plus a computed Verhoeff digit.
 * Each builder returns { lines, page?, id?, fields?, name? }, where id and fields are the truth.
 */
const FIRST = ['Test', 'Sample', 'Demo', 'Dummy', 'Example', 'Specimen']
const LAST = ['User', 'Person', 'Citizen', 'Applicant', 'Resident', 'Kumar']
const HINDI = { Test: 'टेस्ट', Sample: 'सैंपल', Demo: 'डेमो', Dummy: 'डमी', Example: 'उदाहरण', Specimen: 'नमूना', User: 'यूजर', Person: 'पर्सन', Citizen: 'नागरिक', Applicant: 'आवेदक', Resident: 'निवासी', Kumar: 'कुमार' }

const B = { bold: true }
const H = { bold: true, center: true }
const C = { center: true }
const two = (n) => String(n).padStart(2, '0')

function person(r) {
  const first = r.pick(FIRST)
  const last = r.pick(LAST)
  return { first, last, name: `${first} ${last}`, hindi: `${HINDI[first]} ${HINDI[last]}`, father: `${r.pick(FIRST)} ${last}` }
}
const date = (r, from, to, sep = '/') => [two(r.int(1, 28)), two(r.int(1, 12)), r.int(from, to)].join(sep)
const slash = (d) => d.replace(/[-.]/g, '/')
const recent = (r, sep) => date(r, 2025, 2025, sep)
const gender = (r) => r.pick([['Male', 'पुरुष'], ['Female', 'महिला']])
const inr = (n) => n.toLocaleString('en-IN')
const STATES = [['MH', 'Maharashtra', 'महाराष्ट्र', '411028'], ['UP', 'Uttar Pradesh', 'उत्तर प्रदेश', '226001'], ['GJ', 'Gujarat', 'गुजरात', '380001'], ['MP', 'Madhya Pradesh', 'मध्य प्रदेश', '462001']]

export function makeBuilders({ verhoeffCheckDigit }) {
  const aadhaarNumber = (r) => {
    const prefix = r.int(2, 9) + r.digits(10)
    return prefix + verhoeffCheckDigit(prefix)
  }
  const groups = (s) => s.match(/.{4}/g).join(' ')
  const mrzDigit = (s) => [...s].reduce((sum, c, i) => sum + (c === '<' ? 0 : c >= 'A' ? c.charCodeAt(0) - 55 : +c) * [7, 3, 1][i % 3], 0) % 10

  return {
    aadhaar(r) {
      const p = person(r)
      const id = aadhaarNumber(r)
      const dob = date(r, 1955, 2005)
      const [g, gh] = gender(r)
      return {
        id, name: p.name, fields: { date_of_birth: dob, gender: g.toLowerCase() },
        lines: [['भारत सरकार', 34, C], ['Government of India', 34, H], [p.hindi, 34], [p.name, 34], [`जन्म तिथि / DOB: ${dob}`, 30], [`${gh} / ${g}`, 30],
          ...(r.next() < 0.5 ? [[`VID : ${groups(r.digits(16))}`, 24]] : []), [groups(id), 54, H], ['मेरा आधार, मेरी पहचान', 30, C]],
      }
    },
    pan_card(r) {
      const p = person(r)
      const id = `${r.letters(3)}P${p.last[0]}${r.digits(4)}${r.letters(1)}`
      const dob = date(r, 1955, 2005)
      const old = r.next() < 0.4
      const head = [['आयकर विभाग      भारत सरकार', 32, B], ['INCOME TAX DEPARTMENT   GOVT. OF INDIA', 30, B]]
      return {
        id, name: p.name.toUpperCase(), fields: { date_of_birth: dob },
        lines: old
          ? [...head, [p.name.toUpperCase(), 32], [p.father.toUpperCase(), 32], [dob, 32], ['Permanent Account Number', 28], [id, 44, B], ['Signature', 22]]
          : [...head, ['स्थायी लेखा संख्या कार्ड', 26], ['Permanent Account Number Card', 26], [id, 44, B], ['नाम / Name', 22], [p.name.toUpperCase(), 30],
            ["पिता का नाम / Father's Name", 22], [p.father.toUpperCase(), 30], ['जन्म की तारीख / Date of Birth', 22], [dob, 30]],
      }
    },
    voter_id(r) {
      const p = person(r)
      const id = r.letters(3) + r.digits(7)
      const [g, gh] = gender(r)
      const dob = date(r, 1955, 2005)
      return {
        id, name: p.name, fields: { gender: g.toLowerCase() },
        lines: [['भारत निर्वाचन आयोग', 34, H], ['ELECTION COMMISSION OF INDIA', 34, H], ['Elector Photo Identity Card', 28, C], [id, 40, B], [`निर्वाचक का नाम : ${p.hindi}`, 28],
          [`Elector's Name : ${p.name}`, 28], [`Father's Name : ${p.father}`, 28], [`लिंग / Gender : ${gh} / ${g}`, 28], [`Date of Birth : ${dob}`, 28]],
      }
    },
    driving_licence(r) {
      const p = person(r)
      const [code, state, , pin] = r.pick(STATES)
      const parts = [code + two(r.int(1, 50)), String(r.int(1995, 2023)), r.digits(7)]
      const dob = date(r, 1960, 2000, '-')
      return {
        id: parts.join(''), name: p.name.toUpperCase(), fields: { date_of_birth: slash(dob) },
        lines: [['UNION OF INDIA', 30, H], [`${state.toUpperCase()} STATE MOTOR DRIVING LICENCE`, 32, H], [`DL No ${r.pick([`${parts[0]} ${parts[1]}${parts[2]}`, `${parts[0]}-${parts[1]}${parts[2]}`, `${parts[0]} ${parts[1]} ${parts[2]}`])}`, 36, B],
          [`Valid Till : ${date(r, 2030, 2040, '-')} (NT)`, 28], [`Name : ${p.name.toUpperCase()}`, 28], [`S/O : ${p.father.toUpperCase()}`, 28], [`DOB : ${dob}`, 28], ['COV : LMV  MCWG', 28],
          [`Add : 12 Sample Road, ${state}`, 26], [`PIN : ${pin}`, 26]],
      }
    },
    passport(r) {
      const p = person(r)
      const id = r.pick('ABCDEFGHJKLMNPRSTUVWY'.split('')) + r.int(1, 9) + r.digits(5) + r.int(1, 9)
      const dob = date(r, 1960, 2005)
      const [d, m, y] = dob.split('/')
      const expiry = date(r, 2028, 2034)
      const [ed, em, ey] = expiry.split('/')
      const sex = r.pick(['M', 'F'])
      const born = y.slice(2) + m + d
      const ends = ey.slice(2) + em + ed
      const mrz1 = `P<IND${p.last.toUpperCase()}<<${p.first.toUpperCase()}`.padEnd(44, '<')
      const mrz2 = `${id}<${mrzDigit(`${id}<`)}IND${born}${mrzDigit(born)}${sex}${ends}${mrzDigit(ends)}`.padEnd(42, '<') + '00'
      return {
        id, fields: { date_of_birth: dob },
        lines: [['भारत गणराज्य   REPUBLIC OF INDIA', 32, H], ['Type  P     Country Code  IND     Passport No.', 24], [id, 38, B], ['Surname', 22], [p.last.toUpperCase(), 30],
          ['Given Name(s)', 22], [p.first.toUpperCase(), 30], [`Nationality INDIAN   Sex ${sex}   Date of Birth ${dob}`, 24], ['Place of Issue  SAMPLE CITY', 24],
          [`Date of Expiry ${expiry}`, 24], [mrz1, 30], [mrz2, 30]],
      }
    },
    bank_passbook(r) {
      const p = person(r)
      const [bank, code] = r.pick([['State Bank of India', 'SBIN'], ['Bank of Maharashtra', 'MAHB'], ['Punjab National Bank', 'PUNB'], ['Canara Bank', 'CNRB'], ['HDFC Bank', 'HDFC']])
      const id = r.int(1, 9) + r.digits(r.pick([10, 13, 15]))
      const ifsc = `${code}0${r.digits(6)}`
      const cheque = r.next() < 0.3
      return {
        id, name: cheque ? undefined : p.name.toUpperCase(), page: cheque ? false : true, fields: { ifsc, bank_name: bank },
        lines: cheque
          ? [[bank, 40, B], [`Sample Branch   IFSC : ${ifsc}`, 26], ['Pay ____________________________ or Bearer', 28], ['Rupees _______________________', 28], ['CANCELLED', 70, H], [`A/c No. ${id}`, 36, B], ['Please sign above', 22]]
          : [[bank, 42, H], ['बचत खाता पासबुक / SAVINGS BANK PASSBOOK', 28, C], ['Branch : Sample Nagar', 28], [`IFSC : ${ifsc}`, 30], [`MICR : ${r.digits(9)}`, 26], [`CIF No. : ${r.digits(11)}`, 28],
            [`Account No. : ${id}`, 32, B], [`Name : ${p.name.toUpperCase()}`, 30], [`Mobile : 98${r.digits(8)}`, 26], ['Address : 12 Sample Road', 26], [`Date of Issue : ${recent(r)}`, 26]],
      }
    },
    income_certificate(r) {
      const p = person(r)
      const income = r.int(24, 600) * 1000
      const [, state, sh] = r.pick(STATES)
      const variant = r.pick(['en', 'hi', 'mr'])
      const issued = recent(r)
      const lines = {
        en: [[`GOVERNMENT OF ${state.toUpperCase()}`, 34, H], ['INCOME CERTIFICATE', 40, H], [`Certificate No. : ${r.digits(10)}    Date : ${issued}`, 26], [`This is to certify that Shri ${p.name}, son of`, 28],
          [`Shri ${p.father}, resident of Sample Nagar, has an`, 28], [`annual income of Rs. ${inr(income)}/- from all sources.`, 28], ['This certificate is valid for one year.', 26], ['Tehsildar', 32, B], ['Sample Taluka', 26]],
        hi: [[`${sh} सरकार`, 36, H], ['आय प्रमाण पत्र', 42, H], [`क्रमांक : ${r.digits(10)}   जारी दिनांक : ${issued}`, 28], [`प्रमाणित किया जाता है कि ${p.hindi}, निवासी`, 30],
          ['नमूना नगर, की सभी स्रोतों से कुल', 30], [`वार्षिक आय रु. ${inr(income)} है।`, 32], ['तहसीलदार', 34, B]],
        mr: [['महाराष्ट्र शासन', 36, H], ['उत्पन्नाचा दाखला', 42, H], [`क्रमांक : ${r.digits(10)}   दिनांक : ${issued}`, 28], [`दाखला देण्यात येतो की, श्री. ${p.hindi}, राहणार`, 30],
          ['नमुना नगर, यांच्या कुटुंबाचे सर्व मार्गांनी', 30], [`वार्षिक उत्पन्न रु. ${inr(income)} इतके आहे.`, 32], ['तहसीलदार', 34, B]],
      }[variant]
      return { page: true, name: variant === 'en' ? p.name : undefined, fields: { annual_income: String(income), issue_date: issued }, lines }
    },
    caste_certificate(r) {
      const p = person(r)
      const [id, en, hi] = r.pick([['SC', 'Scheduled Caste', 'अनुसूचित जाति'], ['ST', 'Scheduled Tribe', 'अनुसूचित जनजाति'], ['OBC', 'Other Backward Class', 'अन्य पिछड़ा वर्ग']])
      const [, state, sh] = r.pick(STATES)
      const issued = date(r, 2010, 2024)
      const hindi = r.next() < 0.4
      return {
        page: true, name: hindi ? undefined : p.name, fields: { category: id },
        lines: hindi
          ? [[`${sh} सरकार`, 36, H], ['जाति प्रमाण पत्र', 42, H], [`जारी दिनांक : ${issued}`, 28], [`प्रमाणित किया जाता है कि ${p.hindi}, निवासी नमूना नगर,`, 30], [`${hi} से संबंधित हैं।`, 32], ['तहसीलदार', 34, B]]
          : [[`GOVERNMENT OF ${state.toUpperCase()}`, 34, H], ['CASTE CERTIFICATE', 40, H], [`Certificate No. : ${r.digits(10)}    Date : ${issued}`, 26], [`This is to certify that Shri ${p.name}, son of`, 28],
            [`Shri ${p.father}, resident of Sample Nagar, belongs to`, 28], [`the sample community, which is recognised as a ${en}`, 28], [`in the State of ${state}.`, 28], ['Sub Divisional Officer', 30, B]],
      }
    },
    domicile_certificate(r) {
      const p = person(r)
      const [, state, sh] = r.pick(STATES)
      const issued = date(r, 2015, 2025)
      const hindi = r.next() < 0.4
      return {
        page: true, name: hindi ? undefined : p.name, fields: { issue_date: issued },
        lines: hindi
          ? [[`${sh} सरकार`, 36, H], ['निवास प्रमाण पत्र', 42, H], [`जारी दिनांक : ${issued}`, 28], [`प्रमाणित किया जाता है कि ${p.hindi}, नमूना नगर के`, 30], ['मूल निवासी हैं।', 30], ['तहसीलदार', 34, B]]
          : [[`GOVERNMENT OF ${state.toUpperCase()}`, 34, H], ['CERTIFICATE OF AGE, NATIONALITY AND DOMICILE', 30, H], [`No. : ${r.digits(9)}    Date : ${issued}`, 26], [`This is to certify that Shri ${p.name}, resident of`, 28],
            ['Sample Nagar, is a citizen of India and is domiciled', 28], [`in the State of ${state}.`, 28], ['Tehsildar and Executive Magistrate', 30, B]],
      }
    },
    ration_card(r) {
      const p = person(r)
      const id = r.digits(12).replace(/^0/, '2')
      const [, state, sh] = r.pick(STATES)
      const hindi = r.next() < 0.4
      return {
        page: true, id,
        lines: hindi
          ? [[`${sh} सरकार`, 34, H], ['खाद्य एवं नागरिक आपूर्ति विभाग', 30, H], ['राशन कार्ड', 42, H], [`राशन कार्ड संख्या : ${id}`, 32, B], [`मुखिया का नाम : ${p.hindi}`, 30], ['परिवार के सदस्य : 4', 30], [`जारी दिनांक : ${recent(r)}`, 28]]
          : [[`GOVERNMENT OF ${state.toUpperCase()}`, 32, H], ['Food and Civil Supplies Department', 30, H], ['RATION CARD', 42, H], [`Ration Card No. : ${id}`, 32, B], [`Head of Family : ${p.name}`, 28], ['Family Members : 4', 28],
            ['Fair Price Shop : Sample Store', 28], [`Date of Issue : ${recent(r)}`, 26]],
      }
    },
    land_record(r) {
      const p = person(r)
      const survey = `${r.int(11, 480)}/${r.int(1, 9)}`
      const area = `${r.int(0, 4)}.${two(r.int(10, 99))}`
      const marathi = r.next() < 0.6
      return {
        page: true, name: marathi ? undefined : p.name, fields: { survey_number: survey, land_area: `${area} hectare` },
        lines: marathi
          ? [['महाराष्ट्र शासन', 32, H], ['गाव नमुना सात (अधिकार अभिलेख पत्रक)', 32, H], ['सातबारा उतारा', 36, H], ['गाव : नमुना   तालुका : नमुना', 28], [`गट क्रमांक : ${survey}`, 34, B], [`भोगवटादाराचे नाव : ${p.hindi}`, 30],
            [`क्षेत्र : ${area} हेक्टर`, 32], [`दिनांक : ${recent(r)}`, 28]]
          : [['GOVERNMENT OF MAHARASHTRA', 32, H], ['RECORD OF RIGHTS (7/12 EXTRACT)', 34, H], ['Village : Sample   Taluka : Sample', 28], [`Survey No. : ${survey}`, 34, B], [`Owner Name : ${p.name}`, 30], [`Area : ${area} Hectare`, 32], [`Date : ${recent(r)}`, 28]],
      }
    },
    disability_certificate(r) {
      const p = person(r)
      const id = r.pick(STATES)[0] + r.digits(16)
      const pct = r.int(40, 95)
      return {
        id, name: p.name, fields: { disability_percentage: String(pct) },
        lines: [['दिव्यांगजन सशक्तिकरण विभाग', 28, H], ['Unique Disability ID', 36, H], [`Name : ${p.name}`, 28], [`UDID No. : ${id}`, 32, B], ['Disability Type : Locomotor Disability', 26], [`Percentage of Disability : ${pct}%`, 30],
          [`Date of Birth : ${date(r, 1960, 2010)}`, 26], [`Date of Issue : ${recent(r)}`, 26], ['Issued by Medical Authority', 26]],
      }
    },
    birth_certificate(r) {
      const p = person(r)
      const dob = date(r, 1990, 2024, r.pick(['/', '-']))
      return {
        page: true, name: p.name, fields: { date_of_birth: slash(dob) },
        lines: [[`GOVERNMENT OF ${r.pick(STATES)[1].toUpperCase()}`, 32, H], ['जन्म प्रमाण पत्र', 34, H], ['BIRTH CERTIFICATE', 40, H], [`Name : ${p.name}`, 30], [`Date of Birth : ${dob}`, 30], ['Place of Birth : Sample Hospital', 28],
          [`Name of Father : ${p.father}`, 28], [`Registration No. : ${r.digits(8)}`, 28], [`Date of Issue : ${recent(r)}`, 28], ['Registrar of Births and Deaths', 30, B]],
      }
    },
    death_certificate(r) {
      const p = person(r)
      const issued = recent(r)
      return {
        page: true, fields: { issue_date: issued },
        lines: [[`GOVERNMENT OF ${r.pick(STATES)[1].toUpperCase()}`, 32, H], ['मृत्यु प्रमाण पत्र', 34, H], ['DEATH CERTIFICATE', 40, H], [`Name of Deceased : ${p.name}`, 30], ['Place of Death : Sample Hospital', 28], [`Registration No. : ${r.digits(8)}`, 28],
          [`Date of Issue : ${issued}`, 28], ['Registrar of Births and Deaths', 30, B]],
      }
    },
    marriage_certificate(r) {
      const issued = recent(r)
      return {
        page: true, fields: { issue_date: issued },
        lines: [[`GOVERNMENT OF ${r.pick(STATES)[1].toUpperCase()}`, 32, H], ['विवाह प्रमाण पत्र', 34, H], ['CERTIFICATE OF MARRIAGE', 38, H], [`Name of Husband : ${person(r).name}`, 28], [`Name of Wife : ${person(r).name}`, 28], ['Marriage solemnized at Sample City', 28],
          [`Registration No. : ${r.digits(8)}`, 28], [`Date of Issue : ${issued}`, 28], ['Registrar of Marriages', 30, B]],
      }
    },
    marksheet(r) {
      const p = person(r)
      const subject = (s) => [`${s.padEnd(22)} 100    ${r.int(40, 98)}`, 28]
      return {
        page: true, name: p.name.toUpperCase(),
        lines: [['SAMPLE STATE BOARD OF SECONDARY EDUCATION', 32, H], ['STATEMENT OF MARKS', 38, H], [`Seat No. : ${r.letters(1)}${r.digits(6)}`, 28], [`Candidate Name : ${p.name.toUpperCase()}`, 28], ['Subject   Maximum Marks   Marks Obtained', 28],
          subject('English'), subject('Mathematics'), subject('Science'), [`Total Marks 300   ${r.int(150, 290)}`, 30, B], ['Result : PASS', 30]],
      }
    },
    bonafide_letter(r) {
      const p = person(r)
      return {
        page: true, name: p.name,
        lines: [['SAMPLE JUNIOR COLLEGE', 38, H], ['BONAFIDE CERTIFICATE', 38, H], [`Date : ${recent(r)}`, 28], [`This is to certify that ${p.name} is a bonafide student`, 28], ['of this college and is studying in Class XII', 28], ['during the academic year 2025-26.', 28], ['Principal', 32, B]],
      }
    },
    eshram_card(r) {
      const p = person(r)
      const id = r.int(1, 9) + r.digits(11)
      const dob = date(r, 1965, 2004)
      const [g] = gender(r)
      return {
        id, name: p.name, fields: { date_of_birth: dob },
        lines: [['भारत सरकार   Government of India', 28, C], ['Ministry of Labour & Employment', 30, H], ['eShram Card', 38, H], [`Name : ${p.name}`, 30], [`Date of Birth : ${dob}`, 28], [`Gender : ${g}`, 28], ['Universal Account Number (UAN)', 28], [groups(id), 46, H]],
      }
    },
    job_card(r) {
      const p = person(r)
      const [code, state] = r.pick(STATES)
      const parts = [code, r.digits(2), r.digits(3), r.digits(3), r.digits(3)]
      const family = String(r.int(10, 999))
      return {
        page: true, id: parts.join('') + family,
        lines: [['Mahatma Gandhi National Rural Employment', 30, H], ['Guarantee Act (MGNREGA)', 30, H], ['जॉब कार्ड / JOB CARD', 40, H], [`Job Card No. : ${parts.join('-')}/${family}`, 32, B], [`Name of Head of Household : ${p.name}`, 28], ['Gram Panchayat : Sample', 28], [`State : ${state}`, 28]],
      }
    },
    udyam_registration(r) {
      const id = `UDYAM-${r.pick(STATES)[0]}-${r.digits(2)}-${r.digits(7)}`
      return {
        page: true, id,
        lines: [['भारत सरकार   Government of India', 28, C], ['Ministry of Micro, Small and Medium Enterprises', 30, H], ['UDYAM REGISTRATION CERTIFICATE', 36, H], ['UDYAM REGISTRATION NUMBER', 26], [id, 38, B], ['NAME OF ENTERPRISE : SAMPLE STORES', 28],
          ['TYPE OF ENTERPRISE : MICRO', 28], [`DATE OF UDYAM REGISTRATION : ${recent(r)}`, 28]],
      }
    },
  }
}
