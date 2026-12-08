/**
 * Text for the Simple Mode results list, in the 10 app languages. {n}, {total} and {x} are filled in by fill().
 * Scheme names, reasons and missing-information phrases come from the API already translated.
 */
export type ResultsLang = 'hi-IN' | 'mr-IN' | 'en-IN' | 'ta-IN' | 'te-IN' | 'kn-IN' | 'ml-IN' | 'bn-IN' | 'gu-IN' | 'pa-IN'

export type ResultsStrings = {
  likely: string
  check: string
  listen: string
  details: string
  hide: string
  prepare: string
  showing: string // Showing {n} of {total}
  showMore: string // Show {n} more
  added: string // {n} more schemes added. Showing {total}
  madeForYou: string
  mayApply: string
  weNeed: string // We need {x}
  tellMe: string // spoken and shown after tapping a "we need" chip
  noMatches: string
  why: string
  listItems: string // accessible name of the list
}

export const RESULT_STRINGS: Record<ResultsLang, ResultsStrings> = {
  'en-IN': {
    likely: 'Likely for you', check: 'Check eligibility', listen: 'Listen', details: 'Details', hide: 'Hide', prepare: 'Prepare',
    showing: 'Showing {n} of {total}', showMore: 'Show {n} more', added: '{n} more schemes added. Showing {total}',
    madeForYou: 'Made for you', mayApply: 'May also apply', weNeed: 'We need {x}',
    tellMe: 'Please type or say: {x}', noMatches: 'No matching schemes were found. Tell me more about yourself, such as your age, state or work.',
    why: 'Why this scheme', listItems: 'Schemes for you',
  },
  'hi-IN': {
    likely: 'आपके लिए संभव', check: 'पात्रता जाँचें', listen: 'सुनें', details: 'विवरण', hide: 'छिपाएं', prepare: 'तैयारी',
    showing: '{total} में से {n} दिख रही हैं', showMore: '{n} और दिखाएं', added: '{n} और योजनाएं जुड़ीं। {total} दिख रही हैं',
    madeForYou: 'आपके लिए बनी', mayApply: 'ये भी लागू हो सकती हैं', weNeed: 'हमें चाहिए: {x}',
    tellMe: 'कृपया लिखें या बोलें: {x}', noMatches: 'कोई मिलती-जुलती योजना नहीं मिली। अपनी उम्र, राज्य या काम के बारे में और बताएं।',
    why: 'यह योजना क्यों', listItems: 'आपके लिए योजनाएं',
  },
  'mr-IN': {
    likely: 'तुमच्यासाठी शक्य', check: 'पात्रता तपासा', listen: 'ऐका', details: 'तपशील', hide: 'लपवा', prepare: 'तयारी',
    showing: '{total} पैकी {n} दिसत आहेत', showMore: 'आणखी {n} दाखवा', added: 'आणखी {n} योजना जोडल्या. {total} दिसत आहेत',
    madeForYou: 'तुमच्यासाठी बनलेल्या', mayApply: 'या देखील लागू होऊ शकतात', weNeed: 'आम्हाला हवे: {x}',
    tellMe: 'कृपया लिहा किंवा सांगा: {x}', noMatches: 'जुळणारी योजना सापडली नाही. तुमचे वय, राज्य किंवा काम याबद्दल अधिक सांगा.',
    why: 'ही योजना का', listItems: 'तुमच्यासाठी योजना',
  },
  'ta-IN': {
    likely: 'உங்களுக்கு பொருந்தலாம்', check: 'தகுதியை சரிபார்க்கவும்', listen: 'கேளுங்கள்', details: 'விவரங்கள்', hide: 'மறைக்க', prepare: 'தயாராகுங்கள்',
    showing: '{total}-இல் {n} காட்டப்படுகிறது', showMore: 'மேலும் {n} காட்டு', added: 'மேலும் {n} திட்டங்கள் சேர்க்கப்பட்டன. {total} காட்டப்படுகிறது',
    madeForYou: 'உங்களுக்காக உருவானவை', mayApply: 'இவையும் பொருந்தலாம்', weNeed: 'எங்களுக்கு தேவை: {x}',
    tellMe: 'தயவுசெய்து தட்டச்சு செய்யவும் அல்லது சொல்லவும்: {x}', noMatches: 'பொருந்தும் திட்டங்கள் இல்லை. உங்கள் வயது, மாநிலம் அல்லது வேலை பற்றி மேலும் சொல்லுங்கள்.',
    why: 'இந்த திட்டம் ஏன்', listItems: 'உங்களுக்கான திட்டங்கள்',
  },
  'te-IN': {
    likely: 'మీకు సరిపోవచ్చు', check: 'అర్హత చూడండి', listen: 'వినండి', details: 'వివరాలు', hide: 'దాచు', prepare: 'సిద్ధం',
    showing: '{total}లో {n} చూపిస్తున్నాం', showMore: 'మరో {n} చూపించు', added: 'మరో {n} పథకాలు చేరాయి. {total} చూపిస్తున్నాం',
    madeForYou: 'మీ కోసం రూపొందినవి', mayApply: 'ఇవి కూడా వర్తించవచ్చు', weNeed: 'మాకు కావాలి: {x}',
    tellMe: 'దయచేసి టైప్ చేయండి లేదా చెప్పండి: {x}', noMatches: 'సరిపోయే పథకాలు దొరకలేదు. మీ వయసు, రాష్ట్రం లేదా పని గురించి మరింత చెప్పండి.',
    why: 'ఈ పథకం ఎందుకు', listItems: 'మీ కోసం పథకాలు',
  },
  'kn-IN': {
    likely: 'ನಿಮಗೆ ಸಾಧ್ಯ', check: 'ಅರ್ಹತೆ ಪರಿಶೀಲಿಸಿ', listen: 'ಕೇಳಿ', details: 'ವಿವರಗಳು', hide: 'ಮರೆಮಾಡಿ', prepare: 'ಸಿದ್ಧತೆ',
    showing: '{total} ರಲ್ಲಿ {n} ತೋರಿಸಲಾಗಿದೆ', showMore: 'ಇನ್ನಷ್ಟು {n} ತೋರಿಸಿ', added: 'ಇನ್ನಷ್ಟು {n} ಯೋಜನೆಗಳು ಸೇರಿವೆ. {total} ತೋರಿಸಲಾಗಿದೆ',
    madeForYou: 'ನಿಮಗಾಗಿ ರೂಪಿಸಿದವು', mayApply: 'ಇವುಗಳೂ ಅನ್ವಯಿಸಬಹುದು', weNeed: 'ನಮಗೆ ಬೇಕು: {x}',
    tellMe: 'ದಯವಿಟ್ಟು ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಹೇಳಿ: {x}', noMatches: 'ಹೊಂದುವ ಯೋಜನೆಗಳು ಸಿಗಲಿಲ್ಲ. ನಿಮ್ಮ ವಯಸ್ಸು, ರಾಜ್ಯ ಅಥವಾ ಕೆಲಸದ ಬಗ್ಗೆ ಇನ್ನಷ್ಟು ಹೇಳಿ.',
    why: 'ಈ ಯೋಜನೆ ಏಕೆ', listItems: 'ನಿಮಗಾಗಿ ಯೋಜನೆಗಳು',
  },
  'ml-IN': {
    likely: 'നിങ്ങൾക്ക് സാധ്യത', check: 'യോഗ്യത പരിശോധിക്കുക', listen: 'കേൾക്കുക', details: 'വിവരങ്ങൾ', hide: 'മറയ്ക്കുക', prepare: 'തയ്യാറാകുക',
    showing: '{total}-ൽ {n} കാണിക്കുന്നു', showMore: 'ഇനിയും {n} കാണിക്കുക', added: 'ഇനിയും {n} പദ്ധതികൾ ചേർത്തു. {total} കാണിക്കുന്നു',
    madeForYou: 'നിങ്ങൾക്കായി ഉള്ളവ', mayApply: 'ഇവയും ബാധകമായേക്കാം', weNeed: 'ഞങ്ങൾക്ക് വേണം: {x}',
    tellMe: 'ദയവായി ടൈപ്പ് ചെയ്യുക അല്ലെങ്കിൽ പറയുക: {x}', noMatches: 'അനുയോജ്യമായ പദ്ധതികൾ കണ്ടെത്തിയില്ല. നിങ്ങളുടെ പ്രായം, സംസ്ഥാനം, ജോലി എന്നിവയെക്കുറിച്ച് കൂടുതൽ പറയുക.',
    why: 'ഈ പദ്ധതി എന്തുകൊണ്ട്', listItems: 'നിങ്ങൾക്കുള്ള പദ്ധതികൾ',
  },
  'bn-IN': {
    likely: 'আপনার জন্য সম্ভব', check: 'যোগ্যতা দেখুন', listen: 'শুনুন', details: 'বিবরণ', hide: 'লুকান', prepare: 'প্রস্তুতি',
    showing: '{total} এর মধ্যে {n} দেখাচ্ছে', showMore: 'আরও {n} দেখান', added: 'আরও {n} প্রকল্প যোগ হয়েছে। {total} দেখাচ্ছে',
    madeForYou: 'আপনার জন্য তৈরি', mayApply: 'এগুলোও প্রযোজ্য হতে পারে', weNeed: 'আমাদের দরকার: {x}',
    tellMe: 'অনুগ্রহ করে লিখুন বা বলুন: {x}', noMatches: 'মেলে এমন প্রকল্প পাওয়া যায়নি। আপনার বয়স, রাজ্য বা কাজ সম্পর্কে আরও বলুন।',
    why: 'এই প্রকল্প কেন', listItems: 'আপনার জন্য প্রকল্প',
  },
  'gu-IN': {
    likely: 'તમારા માટે શક્ય', check: 'પાત્રતા તપાસો', listen: 'સાંભળો', details: 'વિગતો', hide: 'છુપાવો', prepare: 'તૈયારી',
    showing: '{total} માંથી {n} દેખાય છે', showMore: 'વધુ {n} બતાવો', added: 'વધુ {n} યોજનાઓ ઉમેરાઈ. {total} દેખાય છે',
    madeForYou: 'તમારા માટે બનેલી', mayApply: 'આ પણ લાગુ પડી શકે', weNeed: 'અમને જોઈએ: {x}',
    tellMe: 'કૃપા કરી લખો અથવા બોલો: {x}', noMatches: 'મેળ ખાતી યોજના મળી નથી. તમારી ઉંમર, રાજ્ય અથવા કામ વિશે વધુ કહો.',
    why: 'આ યોજના કેમ', listItems: 'તમારા માટે યોજનાઓ',
  },
  'pa-IN': {
    likely: 'ਤੁਹਾਡੇ ਲਈ ਸੰਭਵ', check: 'ਯੋਗਤਾ ਜਾਂਚੋ', listen: 'ਸੁਣੋ', details: 'ਵੇਰਵੇ', hide: 'ਲੁਕਾਓ', prepare: 'ਤਿਆਰੀ',
    showing: '{total} ਵਿੱਚੋਂ {n} ਦਿਖ ਰਹੀਆਂ ਹਨ', showMore: '{n} ਹੋਰ ਦਿਖਾਓ', added: '{n} ਹੋਰ ਯੋਜਨਾਵਾਂ ਜੁੜੀਆਂ। {total} ਦਿਖ ਰਹੀਆਂ ਹਨ',
    madeForYou: 'ਤੁਹਾਡੇ ਲਈ ਬਣੀਆਂ', mayApply: 'ਇਹ ਵੀ ਲਾਗੂ ਹੋ ਸਕਦੀਆਂ ਹਨ', weNeed: 'ਸਾਨੂੰ ਚਾਹੀਦਾ ਹੈ: {x}',
    tellMe: 'ਕਿਰਪਾ ਕਰਕੇ ਲਿਖੋ ਜਾਂ ਬੋਲੋ: {x}', noMatches: 'ਕੋਈ ਮਿਲਦੀ ਯੋਜਨਾ ਨਹੀਂ ਮਿਲੀ। ਆਪਣੀ ਉਮਰ, ਰਾਜ ਜਾਂ ਕੰਮ ਬਾਰੇ ਹੋਰ ਦੱਸੋ।',
    why: 'ਇਹ ਯੋਜਨਾ ਕਿਉਂ', listItems: 'ਤੁਹਾਡੇ ਲਈ ਯੋਜਨਾਵਾਂ',
  },
}

export function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_, k) => String(values[k] ?? ''))
}

export function resultStrings(lang: string): ResultsStrings {
  return RESULT_STRINGS[lang as ResultsLang] ?? RESULT_STRINGS['en-IN']
}
