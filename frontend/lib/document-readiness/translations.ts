import { CHECK_LABELS, ISSUE_TEXTS, QUALITY_TIPS, RESULT_TEXTS, text, type Dict } from './issue-texts'
import type { DocLang, FieldKey } from './types'

export const DR = {
  issues: ISSUE_TEXTS,
  quality: QUALITY_TIPS,
  checks: CHECK_LABELS,
  result: RESULT_TEXTS,

  common: {
    takePhoto: text('Take Photo', 'फोटो लें', 'फोटो काढा', 'படம் எடு', 'ఫోటో తీయండి', 'ಫೋಟೋ ತೆಗೆಯಿರಿ', 'ഫോട്ടോ എടുക്കുക', 'ছবি তুলুন', 'ફોટો લો', 'ਫੋਟੋ ਲਓ'),
    uploadFile: text('Upload File', 'फ़ाइल अपलोड करें', 'फाईल अपलोड करा', 'கோப்பைப் பதிவேற்று', 'ఫైల్ అప్‌లోడ్ చేయండి', 'ಫೈಲ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ', 'ഫയൽ അപ്‌ലോഡ് ചെയ്യുക', 'ফাইল আপলোড করুন', 'ફાઇલ અપલોડ કરો', 'ਫਾਈਲ ਅੱਪਲੋਡ ਕਰੋ'),
    checkDocument: text('Check document', 'दस्तावेज़ जाँचें', 'कागदपत्र तपासा', 'ஆவணத்தைச் சரிபார்', 'పత్రాన్ని తనిఖీ చేయండి', 'ದಾಖಲೆ ಪರಿಶೀಲಿಸಿ', 'രേഖ പരിശോധിക്കുക', 'নথি পরীক্ষা করুন', 'દસ્તાવેજ તપાસો', 'ਦਸਤਾਵੇਜ਼ ਜਾਂਚੋ'),
    retakePhoto: text('Try another photo', 'दूसरी फोटो लें', 'दुसरा फोटो घ्या', 'வேறு படம் எடு', 'మరో ఫోటో ప్రయత్నించండి', 'ಬೇರೆ ಫೋಟೋ ಪ್ರಯತ್ನಿಸಿ', 'മറ്റൊരു ഫോട്ടോ എടുക്കുക', 'অন্য ছবি তুলুন', 'બીજો ફોટો લો', 'ਹੋਰ ਫੋਟੋ ਲਓ'),
    retry: text('Retry', 'फिर कोशिश करें', 'पुन्हा प्रयत्न करा', 'மீண்டும் முயற்சி', 'మళ్లీ ప్రయత్నించండి', 'ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ', 'വീണ്ടും ശ്രമിക്കുക', 'আবার চেষ্টা করুন', 'ફરી પ્રયાસ કરો', 'ਦੁਬਾਰਾ ਕੋਸ਼ਿਸ਼ ਕਰੋ'),
    privacyNotice: text(
      'Your document is read in this browser. The image is never uploaded to a server.',
      'आपका दस्तावेज़ इसी ब्राउज़र में पढ़ा जाता है। तस्वीर कभी सर्वर पर अपलोड नहीं होती।',
      'तुमचे कागदपत्र याच ब्राउझरमध्ये वाचले जाते. प्रतिमा कधीही सर्व्हरवर अपलोड होत नाही.',
      'உங்கள் ஆவணம் இந்த உலாவியிலேயே படிக்கப்படுகிறது. படம் சர்வருக்கு அனுப்பப்படாது.',
      'మీ పత్రం ఈ బ్రౌజర్‌లోనే చదవబడుతుంది. చిత్రం సర్వర్‌కు పంపబడదు.',
      'ನಿಮ್ಮ ದಾಖಲೆಯನ್ನು ಈ ಬ್ರೌಸರ್‌ನಲ್ಲೇ ಓದಲಾಗುತ್ತದೆ. ಚಿತ್ರವನ್ನು ಸರ್ವರ್‌ಗೆ ಕಳುಹಿಸುವುದಿಲ್ಲ.',
      'നിങ്ങളുടെ രേഖ ഈ ബ്രൗസറിൽ തന്നെയാണ് വായിക്കുന്നത്. ചിത്രം സെർവറിലേക്ക് അയയ്ക്കില്ല.',
      'আপনার নথি এই ব্রাউজারেই পড়া হয়। ছবি কখনো সার্ভারে পাঠানো হয় না।',
      'તમારો દસ્તાવેજ આ બ્રાઉઝરમાં જ વંચાય છે. ફોટો ક્યારેય સર્વર પર મોકલાતો નથી.',
      'ਤੁਹਾਡਾ ਦਸਤਾਵੇਜ਼ ਇਸੇ ਬ੍ਰਾਊਜ਼ਰ ਵਿੱਚ ਪੜ੍ਹਿਆ ਜਾਂਦਾ ਹੈ। ਤਸਵੀਰ ਕਦੇ ਸਰਵਰ ਉੱਤੇ ਨਹੀਂ ਭੇਜੀ ਜਾਂਦੀ।',
    ),
    demoLabel: text('DEMO DATA', 'डेमो डेटा (DEMO DATA)', 'डेमो डेटा (DEMO DATA)'),
    savePending: text('Saving check result…', 'जाँच का परिणाम सहेजा जा रहा है…', 'तपासणीचा निकाल जतन होत आहे…'),
    saveDone: text('Check result saved (no image, masked number only)', 'जाँच का परिणाम सहेजा गया (तस्वीर नहीं, केवल छिपा हुआ नंबर)', 'तपासणीचा निकाल जतन झाला (प्रतिमा नाही, फक्त झाकलेला क्रमांक)'),
    saveFailed: text('Could not save the check result', 'जाँच का परिणाम सहेजा नहीं जा सका', 'तपासणीचा निकाल जतन होऊ शकला नाही'),
    previousData: text('Previous check data found on this device', 'पिछली जाँच का डेटा मिला', 'मागील तपासणीचा डेटा सापडला'),
    title: { 'hi-IN': 'दस्तावेज़ तैयारी जाँच', 'mr-IN': 'कागदपत्र तयारी तपासणी', 'en-IN': 'Document Readiness Check' } as Dict,
    purposeStatement: {
      'hi-IN': 'SuvidhaAI यह जाँच नहीं करता कि दस्तावेज़ असली है या नहीं। यह जाँचता है कि अपलोड किया गया दस्तावेज़ पढ़ने योग्य है और क्या सामान्य समस्याएँ आवेदन अस्वीकृत होने का कारण बन सकती हैं।',
      'mr-IN': 'SuvidhaAI कागदपत्र खरे आहे की नाही हे तपासत नाही. ते तपासते की अपलोड केलेले कागदपत्र वाचनीय आहे का आणि कोणत्या सामान्य समस्यांमुळे अर्ज नाकारला जाऊ शकतो.',
      'en-IN': 'SuvidhaAI does not verify whether a document is genuine. It checks whether the uploaded document is readable and whether common issues may cause an application to be rejected.',
    } as Dict,
    safetyNotice: {
      'hi-IN': 'यह जाँच पढ़ने में कठिनाई और जानकारी की असंगतता जैसी सामान्य समस्याएँ पहचानती है। यह दस्तावेज़ की प्रामाणिकता या योजना की मंज़ूरी की गारंटी नहीं देती।',
      'mr-IN': 'ही तपासणी वाचनीयता आणि माहितीतील विसंगती यांसारख्या सामान्य समस्या ओळखते. ती कागदपत्राची सत्यता किंवा योजनेची मंजुरी हमी देत नाही.',
      'en-IN': 'This check identifies common readability and consistency issues. It does not authenticate documents or guarantee scheme approval.',
    } as Dict,
    disclaimerNote: {
      'hi-IN': 'दस्तावेज़ की आवश्यकताएं राज्य, योजना के संस्करण और आवेदन के तरीके के अनुसार बदल सकती हैं। कृपया आधिकारिक पोर्टल या CSC पर अंतिम सूची की पुष्टि करें।',
      'mr-IN': 'कागदपत्रांच्या गरजा राज्य, योजनेची आवृत्ती आणि अर्ज करण्याच्या पद्धतीनुसार बदलू शकतात. कृपया अधिकृत पोर्टलवर किंवा CSC वर अंतिम यादीची खात्री करा.',
      'en-IN': 'Document requirements may vary by state, scheme version and application channel. Confirm the final list on the official portal or at the CSC.',
    } as Dict,
    checking: { 'hi-IN': 'जाँच हो रही है...', 'mr-IN': 'तपासणी सुरू आहे...', 'en-IN': 'Checking...' } as Dict,
    replaceImage: { 'hi-IN': 'फोटो बदलें', 'mr-IN': 'फोटो बदला', 'en-IN': 'Replace image' } as Dict,
    removeImage: { 'hi-IN': 'फोटो हटाएं', 'mr-IN': 'फोटो काढून टाका', 'en-IN': 'Remove image' } as Dict,
    recheck: { 'hi-IN': 'फिर से जाँचें', 'mr-IN': 'पुन्हा तपासा', 'en-IN': 'Recheck' } as Dict,
    cancel: { 'hi-IN': 'रद्द करें', 'mr-IN': 'रद्द करा', 'en-IN': 'Cancel' } as Dict,
    close: { 'hi-IN': 'बंद करें', 'mr-IN': 'बंद करा', 'en-IN': 'Close' } as Dict,
    listen: { 'hi-IN': 'सुनें', 'mr-IN': 'ऐका', 'en-IN': 'Listen' } as Dict,
    whatWasRead: { 'hi-IN': 'दस्तावेज़ से क्या पढ़ा गया?', 'mr-IN': 'कागदपत्रातून काय वाचले गेले?', 'en-IN': 'What was read from the document?' } as Dict,
    nameReadFromDocument: { 'hi-IN': 'दस्तावेज़ से पढ़ा गया नाम', 'mr-IN': 'कागदपत्रातून वाचलेले नाव', 'en-IN': 'Name read from document' } as Dict,
    correctName: { 'hi-IN': 'नाम ठीक करें', 'mr-IN': 'नाव दुरुस्त करा', 'en-IN': 'Correct name' } as Dict,
    save: { 'hi-IN': 'सहेजें', 'mr-IN': 'जतन करा', 'en-IN': 'Save' } as Dict,
    yourName: { 'hi-IN': 'आपका नाम', 'mr-IN': 'तुमचे नाव', 'en-IN': 'Your name' } as Dict,
    enterYourName: { 'hi-IN': 'कृपया अपना पूरा नाम डालें', 'mr-IN': 'कृपया तुमचे पूर्ण नाव टाका', 'en-IN': 'Please enter your full name' } as Dict,
    required: { 'hi-IN': 'आवश्यक', 'mr-IN': 'आवश्यक', 'en-IN': 'Required' } as Dict,
    optional: { 'hi-IN': 'वैकल्पिक', 'mr-IN': 'ऐच्छिक', 'en-IN': 'Optional' } as Dict,
    clearData: { 'hi-IN': 'दस्तावेज़ जाँच डेटा हटाएं', 'mr-IN': 'कागदपत्र तपासणी डेटा हटवा', 'en-IN': 'Clear document check data' } as Dict,
  },

  stages: {
    preparing_image: { 'hi-IN': 'तस्वीर तैयार हो रही है...', 'mr-IN': 'प्रतिमा तयार होत आहे...', 'en-IN': 'Preparing image...' } as Dict,
    loading_language_model: { 'hi-IN': 'भाषा मॉडल लोड हो रहा है...', 'mr-IN': 'भाषा मॉडेल लोड होत आहे...', 'en-IN': 'Loading language model...' } as Dict,
    reading_document: { 'hi-IN': 'दस्तावेज़ पढ़ा जा रहा है...', 'mr-IN': 'कागदपत्र वाचले जात आहे...', 'en-IN': 'Reading document...' } as Dict,
    extracting_fields: { 'hi-IN': 'जानकारी निकाली जा रही है...', 'mr-IN': 'माहिती काढली जात आहे...', 'en-IN': 'Extracting fields...' } as Dict,
    checking_issues: { 'hi-IN': 'सामान्य समस्याएं जाँची जा रही हैं...', 'mr-IN': 'सामान्य समस्या तपासल्या जात आहेत...', 'en-IN': 'Checking common issues...' } as Dict,
    preparing_result: { 'hi-IN': 'परिणाम तैयार हो रहा है...', 'mr-IN': 'निकाल तयार होत आहे...', 'en-IN': 'Preparing result...' } as Dict,
  },

  errors: {
    invalidFileType: text('Please choose a JPG, PNG, WEBP or PDF file.', 'कृपया JPG, PNG, WEBP या PDF फ़ाइल चुनें।', 'कृपया JPG, PNG, WEBP किंवा PDF फाईल निवडा.'),
    unreadableFile: text('This file could not be opened. It may be damaged.', 'यह फ़ाइल नहीं खुल सकी। शायद यह खराब है।', 'ही फाईल उघडता आली नाही. कदाचित ती खराब आहे.'),
    workerLoadFailed: text('The document reader could not start. Reload the page and try again.', 'दस्तावेज़ पढ़ने वाला टूल शुरू नहीं हो सका। पेज दोबारा लोड करके कोशिश करें।', 'कागदपत्र वाचणारे टूल सुरू झाले नाही. पेज पुन्हा लोड करून प्रयत्न करा.'),
    pdfPasswordNeeded: text('This PDF is protected. Enter its password.', 'यह PDF सुरक्षित है। इसका पासवर्ड डालें।', 'ही PDF संरक्षित आहे. तिचा पासवर्ड टाका.'),
    pdfPasswordWrong: text('That password did not open the PDF. Try again.', 'इस पासवर्ड से PDF नहीं खुली। फिर कोशिश करें।', 'या पासवर्डने PDF उघडली नाही. पुन्हा प्रयत्न करा.'),
    ocrFailed: {
      'hi-IN': 'हम इस तस्वीर को साफ़ तौर पर नहीं पढ़ पाए। अच्छी रोशनी में दोबारा फोटो लें, पूरा दस्तावेज़ फ्रेम में रखें और चमक (glare) से बचें।',
      'mr-IN': 'आम्ही ही प्रतिमा स्पष्टपणे वाचू शकलो नाही. चांगल्या प्रकाशात पुन्हा फोटो काढा, संपूर्ण कागदपत्र फ्रेममध्ये ठेवा आणि चमक टाळा.',
      'en-IN': 'We could not read this image clearly. Retake the photo in good lighting, keep the complete document inside the frame and avoid glare.',
    } as Dict,
    fileTooLarge: { 'hi-IN': 'फ़ाइल का आकार 10 MB से कम होना चाहिए।', 'mr-IN': 'फाईलचा आकार 10 MB पेक्षा कमी असावा.', 'en-IN': 'File size must be under 10 MB.' } as Dict,
  },

  pdf: {
    password: text('PDF password', 'PDF पासवर्ड', 'PDF पासवर्ड'),
    open: text('Open', 'खोलें', 'उघडा'),
    passwordNote: text(
      'The password is used only on this device and is not saved. For an e-Aadhaar it is usually the first 4 letters of your name in capitals and your year of birth.',
      'पासवर्ड केवल इसी डिवाइस पर उपयोग होता है और सहेजा नहीं जाता। ई-आधार के लिए यह आम तौर पर नाम के पहले 4 अक्षर (बड़े अंग्रेज़ी अक्षरों में) और जन्म वर्ष होता है।',
      'पासवर्ड फक्त याच डिव्हाइसवर वापरला जातो आणि जतन केला जात नाही. ई-आधारसाठी तो सहसा नावाची पहिली 4 इंग्रजी कॅपिटल अक्षरे आणि जन्म वर्ष असतो.',
    ),
  },

  /** What a check on the device can say, by LocalCheck. Shown under every result. */
  localChecks: {
    checksum: text(
      'Checked here: the number’s format and checksum. Only the issuing authority can confirm that the document is authentic.',
      'यहाँ जाँचा गया: नंबर का प्रारूप और चेकसम। दस्तावेज़ प्रामाणिक है या नहीं, यह केवल जारी करने वाली संस्था बता सकती है।',
      'येथे तपासले: क्रमांकाचे स्वरूप आणि चेकसम. कागदपत्र अस्सल आहे का हे फक्त जारी करणारी संस्था सांगू शकते.',
    ),
    format: text(
      'Checked here: the number’s format only. There is no public way to confirm the number itself.',
      'यहाँ जाँचा गया: केवल नंबर का प्रारूप। नंबर की पुष्टि का कोई सार्वजनिक तरीका नहीं है।',
      'येथे तपासले: फक्त क्रमांकाचे स्वरूप. क्रमांकाची खात्री करण्याचा सार्वजनिक मार्ग नाही.',
    ),
    text: text(
      'Checked here: whether the expected words, details and dates can be read.',
      'यहाँ जाँचा गया: अपेक्षित शब्द, जानकारी और तारीखें पढ़ी जा सकती हैं या नहीं।',
      'येथे तपासले: अपेक्षित शब्द, माहिती आणि तारखा वाचता येतात का.',
    ),
    photo: text('Checked here: photo quality only. Faces are not compared.', 'यहाँ जाँचा गया: केवल फोटो की गुणवत्ता। चेहरे की तुलना नहीं होती।', 'येथे तपासले: फक्त फोटोची गुणवत्ता. चेहऱ्याची तुलना होत नाही.'),
    none: text('Checked here: whether the text can be read.', 'यहाँ जाँचा गया: पाठ पढ़ा जा सकता है या नहीं।', 'येथे तपासले: मजकूर वाचता येतो का.'),
  },

  fields: {
    full_name: text('Full name', 'पूरा नाम', 'पूर्ण नाव'),
    date_of_birth: text('Date of birth', 'जन्म तिथि', 'जन्मतारीख'),
    gender: text('Gender', 'लिंग', 'लिंग'),
    state: text('State', 'राज्य', 'राज्य'),
    pincode: text('PIN code', 'पिन कोड', 'पिन कोड'),
    father_or_spouse_name: text('Father or spouse', 'पिता या पति/पत्नी', 'वडील किंवा पती/पत्नी'),
    account_holder_name: text('Account holder', 'खाताधारक', 'खातेधारक'),
    ifsc: text('IFSC', 'IFSC', 'IFSC'),
    bank_name: text('Bank', 'बैंक', 'बँक'),
    branch: text('Branch', 'शाखा', 'शाखा'),
    survey_number: text('Survey / gat number', 'सर्वे / खसरा नंबर', 'सर्वे / गट क्रमांक'),
    land_area: text('Land area', 'ज़मीन का क्षेत्र', 'जमिनीचे क्षेत्र'),
    land_owner_name: text('Land owner', 'ज़मीन का मालिक', 'जमीन मालक'),
    category: text('Category', 'वर्ग', 'प्रवर्ग'),
    issuing_authority: text('Issued by', 'जारीकर्ता', 'जारी करणारा अधिकारी'),
    issue_date: text('Issue date', 'जारी तिथि', 'जारी तारीख'),
    expiry_date: text('Valid until', 'वैधता', 'वैधता'),
    annual_income: text('Annual income (₹)', 'वार्षिक आय (₹)', 'वार्षिक उत्पन्न (₹)'),
    disability_percentage: text('Disability (%)', 'दिव्यांगता (%)', 'दिव्यांगत्व (%)'),
  } satisfies Record<FieldKey, Dict>,

  status: {
    not_uploaded: text('Not uploaded', 'अपलोड नहीं किया गया', 'अपलोड केलेले नाही'),
    processing: text('Checking', 'जाँच हो रही है', 'तपासणी सुरू आहे'),
    ready: RESULT_TEXTS.statusReady,
    warning: RESULT_TEXTS.statusWarning,
    unclear: RESULT_TEXTS.statusUnclear,
    error: text('Error', 'त्रुटि', 'त्रुटी'),
    not_checked: text('Not checked', 'जाँचा नहीं गया', 'तपासलेले नाही'),
  },

  reasons: {
    identityProof: text('For identity proof', 'पहचान प्रमाण के लिए', 'ओळख पुराव्यासाठी'),
    directBenefitTransfer: text('For direct benefit transfer', 'सीधे लाभ हस्तांतरण के लिए', 'थेट लाभ हस्तांतरणासाठी'),
    incomeProof: text('For income proof', 'आय प्रमाण के लिए', 'उत्पन्न पुराव्यासाठी'),
    householdProof: text('For household proof', 'परिवार के प्रमाण के लिए', 'कुटुंब पुराव्यासाठी'),
    landOwnershipProof: text('For land ownership proof', 'ज़मीन के स्वामित्व के प्रमाण के लिए', 'जमीन मालकीच्या पुराव्यासाठी'),
    categoryProof: text('For category proof', 'श्रेणी प्रमाण के लिए', 'प्रवर्ग पुराव्यासाठी'),
    residenceProof: text('For residence proof', 'निवास प्रमाण के लिए', 'रहिवासी पुराव्यासाठी'),
    photoRequirement: text('For the application photo', 'फॉर्म पर फोटो के लिए', 'फॉर्मवरील फोटोसाठी'),
    ageProof: text('For age proof', 'आयु प्रमाण के लिए', 'वयाच्या पुराव्यासाठी'),
    disabilityProof: text('For disability proof', 'दिव्यांगता प्रमाण के लिए', 'दिव्यांगत्वाच्या पुराव्यासाठी'),
    familyProof: text('For family status proof', 'पारिवारिक स्थिति के प्रमाण के लिए', 'कौटुंबिक स्थितीच्या पुराव्यासाठी'),
    educationProof: text('For education proof', 'शिक्षा प्रमाण के लिए', 'शिक्षणाच्या पुराव्यासाठी'),
    workProof: text('For work or business proof', 'काम या व्यवसाय के प्रमाण के लिए', 'काम किंवा व्यवसायाच्या पुराव्यासाठी'),
    contactProof: text('To receive OTPs and updates', 'OTP और सूचनाएं पाने के लिए', 'OTP आणि सूचना मिळण्यासाठी'),
    otherRequirement: text('Required by the scheme', 'योजना के लिए आवश्यक', 'योजनेसाठी आवश्यक'),
  },

  nameMatch: {
    label: {
      match: { 'hi-IN': 'मेल खाता है', 'mr-IN': 'जुळते', 'en-IN': 'Match' } as Dict,
      minor_variation: { 'hi-IN': 'थोड़ा अंतर हो सकता है', 'mr-IN': 'थोडा फरक असू शकतो', 'en-IN': 'Possible minor variation' } as Dict,
      mismatch: { 'hi-IN': 'मेल नहीं खाता', 'mr-IN': 'जुळत नाही', 'en-IN': 'Mismatch' } as Dict,
      insufficient: { 'hi-IN': 'पर्याप्त जानकारी नहीं', 'mr-IN': 'पुरेशी माहिती नाही', 'en-IN': 'Not enough information' } as Dict,
    },
    generalCaution: {
      'hi-IN': 'कुछ योजनाओं या CSC प्रक्रियाओं में नाम अलग होने पर दस्तावेज़ अस्वीकृत हो सकता है। आवेदन से पहले नाम जाँचें या ठीक करें।',
      'mr-IN': 'काही योजना किंवा CSC प्रक्रियांमध्ये नाव वेगळे असल्यास कागदपत्र नाकारले जाऊ शकते. अर्ज करण्यापूर्वी नाव तपासा किंवा दुरुस्त करा.',
      'en-IN': 'Some schemes or CSC workflows may reject documents when names differ. Confirm or correct the name before applying.',
    } as Dict,
    simpleFoundDifferent: { 'hi-IN': 'हमें आपके नाम के अलग-अलग रूप मिले', 'mr-IN': 'आम्हाला तुमच्या नावाची वेगवेगळी रूपे आढळली', 'en-IN': 'We found different versions of your name' } as Dict,
    simpleCheckPrompt: { 'hi-IN': 'कृपया जाँचें कि दोनों दस्तावेज़ों पर एक जैसा पूरा नाम है या नहीं।', 'mr-IN': 'कृपया दोन्ही कागदपत्रांवर एकसारखे पूर्ण नाव आहे का ते तपासा.', 'en-IN': 'Please check whether both documents use the same complete name.' } as Dict,
    tableHeaderDocument: { 'hi-IN': 'दस्तावेज़', 'mr-IN': 'कागदपत्र', 'en-IN': 'Document' } as Dict,
    tableHeaderName: { 'hi-IN': 'पढ़ा गया नाम', 'mr-IN': 'वाचलेले नाव', 'en-IN': 'Name read' } as Dict,
    tableHeaderComparison: { 'hi-IN': 'तुलना', 'mr-IN': 'तुलना', 'en-IN': 'Comparison' } as Dict,
    tableHeaderAction: { 'hi-IN': 'कार्रवाई', 'mr-IN': 'कृती', 'en-IN': 'Action' } as Dict,
    crossDocTitle: { 'hi-IN': 'दस्तावेज़ों में नाम की तुलना', 'mr-IN': 'कागदपत्रांमधील नावांची तुलना', 'en-IN': 'Cross-document name comparison' } as Dict,
  },

  score: {
    title: { 'hi-IN': 'तैयारी स्कोर', 'mr-IN': 'तयारी स्कोअर', 'en-IN': 'Readiness score' } as Dict,
    applicationReadiness: { 'hi-IN': 'आवेदन तैयारी', 'mr-IN': 'अर्ज तयारी', 'en-IN': 'Application Readiness' } as Dict,
    readyToProceed: { 'hi-IN': 'आगे बढ़ने के लिए तैयार', 'mr-IN': 'पुढे जाण्यासाठी तयार', 'en-IN': 'Ready to proceed' } as Dict,
    reviewIssues: { 'hi-IN': 'कुछ समस्याओं की समीक्षा करें', 'mr-IN': 'काही समस्यांचे पुनरावलोकन करा', 'en-IN': 'Review a few issues' } as Dict,
    fixIssues: { 'hi-IN': 'CSC जाने से पहले ज़रूरी समस्याएं ठीक करें', 'mr-IN': 'CSC ला जाण्यापूर्वी महत्त्वाच्या समस्या दुरुस्त करा', 'en-IN': 'Fix important issues before visiting the CSC' } as Dict,
    documentsRequired: { 'hi-IN': 'आवश्यक दस्तावेज़', 'mr-IN': 'आवश्यक कागदपत्रे', 'en-IN': 'Documents required' } as Dict,
    documentsChecked: { 'hi-IN': 'जाँचे गए दस्तावेज़', 'mr-IN': 'तपासलेली कागदपत्रे', 'en-IN': 'Documents checked' } as Dict,
    documentsReady: { 'hi-IN': 'तैयार दस्तावेज़', 'mr-IN': 'तयार कागदपत्रे', 'en-IN': 'Documents ready' } as Dict,
    documentsAttention: { 'hi-IN': 'ध्यान चाहिए', 'mr-IN': 'लक्ष हवे', 'en-IN': 'Need attention' } as Dict,
    nextAction: { 'hi-IN': 'अगला ज़रूरी कदम', 'mr-IN': 'पुढील महत्त्वाचे पाऊल', 'en-IN': 'Most important next action' } as Dict,
    nextActionUpload: { 'hi-IN': 'बाकी दस्तावेज़ अपलोड करें', 'mr-IN': 'उरलेली कागदपत्रे अपलोड करा', 'en-IN': 'Upload the remaining documents' } as Dict,
    nextActionFix: { 'hi-IN': 'चिह्नित समस्याओं को ठीक करें', 'mr-IN': 'चिन्हांकित समस्या दुरुस्त करा', 'en-IN': 'Fix the flagged issues' } as Dict,
    nextActionDone: { 'hi-IN': 'आप CSC जाने के लिए तैयार हैं', 'mr-IN': 'तुम्ही CSC ला जाण्यासाठी तयार आहात', 'en-IN': 'You are ready to visit the CSC' } as Dict,
  },

  full: {
    tabTitle: { 'hi-IN': 'दस्तावेज़ तैयारी', 'mr-IN': 'कागदपत्र तयारी', 'en-IN': 'Document Readiness' } as Dict,
    requiredDocuments: { 'hi-IN': 'आवश्यक दस्तावेज़', 'mr-IN': 'आवश्यक कागदपत्रे', 'en-IN': 'Required Documents' } as Dict,
    selectedScheme: { 'hi-IN': 'चुनी गई योजना', 'mr-IN': 'निवडलेली योजना', 'en-IN': 'Selected Scheme' } as Dict,
    extractedFields: { 'hi-IN': 'निकाली गई जानकारी', 'mr-IN': 'काढलेली माहिती', 'en-IN': 'Extracted Fields' } as Dict,
    issuesAndSuggestions: { 'hi-IN': 'समस्याएं और सुझाव', 'mr-IN': 'समस्या आणि सूचना', 'en-IN': 'Issues & Suggestions' } as Dict,
    confidence: { 'hi-IN': 'भरोसे का स्तर', 'mr-IN': 'विश्वासार्हतेची पातळी', 'en-IN': 'Confidence' } as Dict,
    confidenceHigh: { 'hi-IN': 'उच्च', 'mr-IN': 'उच्च', 'en-IN': 'High' } as Dict,
    confidenceMedium: { 'hi-IN': 'मध्यम', 'mr-IN': 'मध्यम', 'en-IN': 'Medium' } as Dict,
    confidenceLow: { 'hi-IN': 'कम', 'mr-IN': 'कमी', 'en-IN': 'Low' } as Dict,
    noProfileNamePrompt: { 'hi-IN': 'नाम तुलना के लिए कृपया अपना नाम डालें।', 'mr-IN': 'नाव तुलनेसाठी कृपया तुमचे नाव टाका.', 'en-IN': 'Please enter your name to run the name comparison.' } as Dict,
    demoSectionTitle: { 'hi-IN': 'प्रदर्शन के लिए (डेमो)', 'mr-IN': 'प्रात्यक्षिकासाठी (डेमो)', 'en-IN': 'For Demonstration' } as Dict,
  },

  demoScenarios: {
    wrongDocument: text('PAN uploaded instead of Aadhaar', 'आधार की जगह पैन कार्ड', 'आधारऐवजी पॅन कार्ड'),
    blurryUnclear: text('Blurred photo', 'धुंधली फोटो', 'अस्पष्ट फोटो'),
    aadhaarReady: { 'hi-IN': 'आधार — तैयार', 'mr-IN': 'आधार — तयार', 'en-IN': 'Aadhaar — Ready' } as Dict,
    bankMissingIfsc: { 'hi-IN': 'बैंक पासबुक — IFSC गुम', 'mr-IN': 'बँक पासबुक — IFSC गहाळ', 'en-IN': 'Bank Passbook — Missing IFSC' } as Dict,
    incomeOutdated: { 'hi-IN': 'आय प्रमाण पत्र — शायद पुराना', 'mr-IN': 'उत्पन्नाचा दाखला — कदाचित जुना', 'en-IN': 'Income Certificate — Potentially Outdated' } as Dict,
    landNameMismatch: { 'hi-IN': 'ज़मीन के कागज़ — नाम में अंतर', 'mr-IN': 'जमिनीचे कागद — नावात फरक', 'en-IN': 'Land Record — Abbreviated Name Mismatch' } as Dict,
  },

  a11y: {
    uploadInputLabel: { 'hi-IN': 'दस्तावेज़ की तस्वीर अपलोड करें', 'mr-IN': 'कागदपत्राचा फोटो अपलोड करा', 'en-IN': 'Upload document photo' } as Dict,
    cameraInputLabel: { 'hi-IN': 'दस्तावेज़ की तस्वीर लें', 'mr-IN': 'कागदपत्राचा फोटो काढा', 'en-IN': 'Take document photo' } as Dict,
    progressLabel: { 'hi-IN': 'दस्तावेज़ जाँच प्रगति', 'mr-IN': 'कागदपत्र तपासणी प्रगती', 'en-IN': 'Document check progress' } as Dict,
    removeImageLabel: { 'hi-IN': 'अपलोड की गई तस्वीर हटाएं', 'mr-IN': 'अपलोड केलेला फोटो काढून टाका', 'en-IN': 'Remove uploaded image' } as Dict,
  },
} as const

/** Text in the user's language, or in English when there is no translation. */
export function drt(dict: Dict, lang: DocLang): string {
  return dict[lang] ?? dict['en-IN']
}

/** Fills {placeholders} in a translated text. */
export function drtf(dict: Dict, lang: DocLang, values: Record<string, string>): string {
  return drt(dict, lang).replace(/\{(\w+)\}/g, (_, key: string) => values[key] ?? '')
}
