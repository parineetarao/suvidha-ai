"""
Word lists for rule_profile: English, the nine Indian languages, and Hindi/Marathi typed in Latin letters. Data only.

Lists are comma-separated. A word matches as a whole; a trailing * allows any ending, which Marathi and the southern
languages need (தமிழ்நாடு, தமிழ்நாட்டில்). Upper case, nukta (ड़ / ड), ँ / ं and invisible joiners do not matter.
Every entry is written in one script; tests/test_rule_profile.py checks that.
"""

# ---- people ----
FEMALE = """mother of, woman, women, female, lady, girl, housewife, house wife, homemaker, pregnant, mahila, aurat, stri, ladki, ladaki,
 larki, mulgi, yuvati, taruni, vidyarthini, grihini, gruhini, garbhvati, garbhavati,
 महिला*, औरत*, स्त्री*, नारी, लड़की, बालिका, युवती, मुलगी, तरुणी, छात्रा, विद्यार्थिनी*, गृहिणी, गर्भवती, गरोदर,
 பெண், பெண்*, சிறுமி, மாணவி*, இல்லத்தரசி*, கர்ப்பிணி*,
 మహిళ*, స్త్రీ*, అమ్మాయి*, యువతి*, గృహిణి*, గర్భిణి*, గర్భవతి*,
 ಮಹಿಳೆ*, ಹೆಣ್ಣು*, ಹುಡುಗಿ*, ಯುವತಿ*, ವಿದ್ಯಾರ್ಥಿನಿ*, ಗೃಹಿಣಿ*, ಗರ್ಭಿಣಿ*,
 സ്ത്രീ*, പെൺകുട്ടി*, യുവതി*, വിദ്യാർത്ഥിനി*, വിദ്യാർഥിനി*, വീട്ടമ്മ*, ഗർഭിണി*,
 মহিলা*, নারী, মেয়ে, তরুণী, ছাত্রী*, গৃহিণী, গৃহবধূ, গর্ভবতী,
 મહિલા*, સ્ત્રી*, છોકરી, યુવતી, વિદ્યાર્થિની*, ગૃહિણી, ગર્ભવતી, સગર્ભા,
 ਔਰਤ*, ਮਹਿਲਾ*, ਕੁੜੀ, ਲੜਕੀ, ਇਸਤਰੀ, ਵਿਦਿਆਰਥਣ, ਗਰਭਵਤੀ"""
MALE = """father of, man, male, boy, gentleman, purush, aadmi, admi, ladka, ladaka, larka, mulga, yuvak, tarun,
 पुरुष*, आदमी, लड़का, युवक, मुलगा, तरुण, माणूस, ஆண், சிறுவன்*, இளைஞன்*, மாணவன்*, పురుషు*, మగవాడు, అబ్బాయి*, యువకు*,
 ಪುರುಷ*, ಗಂಡಸು, ಹುಡುಗ, ಯುವಕ*, പുരുഷ*, ആൺകുട്ടി*, യുവാവ്*, যুবক, পুরুষ, ছেলে, પુરુષ, છોકરો, યુવક, ਆਦਮੀ, ਮਰਦ, ਪੁਰਸ਼, ਮੁੰਡਾ, ਲੜਕਾ"""
TRANSGENDER = """transgender*, trans gender, trans woman, trans man, transwoman, transman, hijra, hijda, kinnar, third gender,
 eunuch, tritiyapanthi, किन्नर*, हिजड़ा, हिजड़े, ट्रांसजेंडर*, ट्रान्सजेंडर*, तृतीयपंथी*, तृतीय लिंग*, திருநங்கை*, திருநம்பி*,
 மூன்றாம் பாலின*, ట్రాన్స్‌జెండర్*, హిజ్రా*, ಟ್ರಾನ್ಸ್‌ಜೆಂಡರ್*, ತೃತೀಯ ಲಿಂಗ*, ಮಂಗಳಮುಖಿ*, ട്രാൻസ്ജെൻഡർ*, ট্রান্সজেন্ডার*,
 রূপান্তরকামী*, হিজড়া*, তৃতীয় লিঙ্গ*, ટ્રાન્સજેન્ડર*, કિન્નર*, ਟਰਾਂਸਜੈਂਡਰ*, ਟ੍ਰਾਂਸਜੈਂਡਰ*, ਕਿੰਨਰ*"""
YOUNG = """girl, boy, teenager, teen, youth, young man, young woman, ladki, ladaki, larki, ladka, ladaka, larka, mulgi, mulga, yuva,
 tarun, taruni, लड़की, लड़का, युवा, युवक, युवती, मुलगी, मुलगा, तरुण, तरुणी, சிறுமி, சிறுவன்*, இளைஞ*, అమ్మాయి*, అబ్బాయి*, యువకు*,
 యువతి*, ಹುಡುಗಿ*, ಹುಡುಗ, ಯುವಕ*, ಯುವತಿ*, പെൺകുട്ടി*, ആൺകുട്ടി*, യുവാവ്*, യുവതി*, মেয়ে, ছেলে, তরুণ*, যুবক, છોકરી, છોકરો, યુવાન, યુવક,
 યુવતી, ਕੁੜੀ, ਮੁੰਡਾ, ਲੜਕੀ, ਲੜਕਾ, ਨੌਜਵਾਨ"""
CHILD = """kid, kids, toddler, infant, small child, baccha, bachcha, bachchi, बच्चा, बच्ची, बालक, बालिका, குழந்தை*, పిల్లవాడు, ಮಗು,
 കുഞ്ഞ്*, শিশু, বাচ্চা, બાળક, ਬੱਚਾ, ਬੱਚੀ"""
SENIOR = """elderly, senior citizen, senior citizens, retired, retiree, old man, old woman, old person, old people, old age, aged person,
 buzurg, bujurg, budha, budhe, budhi, boodha, boodhe, boodhi, vriddh, vruddh, mhatare, mhatara, mhatari, बुजुर्ग*, बूढ़*, बुढ़*, वृद्ध*,
 वरिष्ठ नागरिक, ज्येष्ठ नागरिक, म्हातार*, सेवानिवृत्त, முதியவ*, முதியோர்*, வயதான*, மூத்த குடி*, వృద్ధ*, ముసలి*, ವೃದ್ಧ*, ವಯಸ್ಸಾದ*, ಹಿರಿಯ ನಾಗರಿಕ*,
 വൃദ്ധ*, വയോധിക*, പ്രായമായ*, മുതിർന്ന പൗര*, বৃদ্ধ*, বয়স্ক*, প্রবীণ*, વૃદ્ધ*, ઘરડા*, વરિષ્ઠ નાગરિક*, ਬਜ਼ੁਰਗ*, ਬੁੱਢ*, ਬਿਰਧ*"""
WIDOW = """widow, widowed, vidhwa, vidhva, vidhawa, vidwa, विधवा*, विधवे*, விதவை*, వితంతు*, విధవ*, ವಿಧವೆ*, ವಿಧವಾ*, വിധവ*, বিধবা*, વિધવા*, ਵਿਧਵਾ*"""
HUSBAND = """husband, pati, navra, पति, पती, नवरा, नवऱ्या*, கணவ*, భర్త*, ಗಂಡ*, ಪತಿ*, ഭർത്താവ്*, ഭർത്താവി*, স্বামী*, પતિ*, ਪਤੀ"""
DIED = """died, dead, death, passed away, expired, no more, guzar ga*, mar ga*, mrityu, dehant, varle, मृत्यु, मृत्यू, देहांत, निधन, गुजर ग*, मर ग*,
 नहीं रहे, वारले, इस दुनिया में नहीं, இறந்த*, காலமா*, చనిపో*, మరణి*, ನಿಧನ*, ತೀರಿ*, മരിച്ചു*, മരിച്ചുപോയി, മരണ*, মারা গে*, মৃত*, মারা গিয়ে*, મૃત્યુ, અવસાન, ગુજરી ગ*,
 ਮੌਤ, ਗੁਜ਼ਰ ਗ*, ਦੇਹਾਂਤ"""
DISABLED = """cannot see, can't see, cannot hear, can't hear, cannot walk, can't walk, दिखाई नहीं देता, दिखाई नहीं देती, सुनाई नहीं देता, सुनाई नहीं देती, चल नहीं सकता, चल नहीं सकती, दिसत नाही, ऐकू येत नाही, चालता येत नाही, கண் தெரியாது, காது கேட்காது, కళ్ళు కనిపించవు, చెవులు వినపడవు, ಕಣ್ಣು ಕಾಣಿಸುವುದಿಲ್ಲ, ಕಿವಿ ಕೇಳಿಸುವುದಿಲ್ಲ, കണ്ണ് കാണില്ല, ചെവി കേൾക്കില്ല, চোখে দেখে না, চোখে দেখেন না, কানে শোনে না, કાને સંભળાતું નથી, આંખે દેખાતું નથી, ਦਿਖਾਈ ਨਹੀਂ ਦਿੰਦਾ, ਸੁਣਾਈ ਨਹੀਂ ਦਿੰਦਾ, disabled, disability, disabilities, handicapped, handicap, differently abled, physically challenged, blind, deaf, wheelchair, divyang,
 divyaang, viklang, vikalang, apang, दिव्यांग*, विकलांग*, अपंग*, दृष्टिहीन, नेत्रहीन, மாற்றுத்திறனாளி*, மாற்றுத் திறனாளி*, ஊனமுற்ற*, பார்வையற்ற*,
 వికలాంగ*, దివ్యాంగ*, అంధు*, ಅಂಗವಿಕಲ*, ವಿಕಲಚೇತನ*, ಅಂಧ*, ഭിന്നശേഷി*, വികലാംഗ*, അന്ധ*, প্রতিবন্ধী*, দৃষ্টিহীন, દિવ્યાંગ*, વિકલાંગ*, અપંગ*, અંધ,
 ਅਪਾਹਜ*, ਅੰਗਹੀਣ*, ਦਿਵਿਆਂਗ*, ਨੇਤਰਹੀਣ"""
BPL = """bpl, below poverty line, below the poverty line, garibi rekha, gareebi rekha, antyodaya, बीपीएल, गरीबी रेखा, दारिद्र्य*, अंत्योदय*, வறுமைக் கோட்*,
 வறுமைக்கோட்*, வறுமை கோட்*, பிபிஎல், దారిద్ర్య*, బిపిఎల్, బీపీఎల్, ಬಡತನ ರೇಖೆ*, ಬಿಪಿಎಲ್, ദാരിദ്ര്യ*, ബിപിഎൽ, দারিদ্র্য*, দারিদ্রসীমা*, বিপিএল,
 ગરીબી રેખા*, બીપીએલ, ਗਰੀਬੀ ਰੇਖਾ, ਬੀਪੀਐਲ"""

CATEGORIES = {
    "PVTG": "pvtg, particularly vulnerable tribal",
    "ST": """st, sts, scheduled tribe, scheduled tribes, tribal, tribals, adivasi, aadivasi, anusuchit janjati, अनुसूचित जनजाति*, अनुसूचित जमाती*,
     आदिवासी*, एसटी, பழங்குடி*, ஆதிவாசி*, எஸ்டி, ఎస్టీ, ఎస్టి, గిరిజన*, షెడ్యూల్డ్ తెగ*, ಪರಿಶಿಷ್ಟ ಪಂಗಡ*, ಬುಡಕಟ್ಟು*, ಆದಿವಾಸಿ*, ಎಸ್ಟಿ, പട്ടികവർഗ*,
     പട്ടിക വർഗ*, ആദിവാസി*, എസ്ടി, তফসিলি উপজাতি*, তপশিলি উপজাতি*, তফশিলি উপজাতি*, আদিবাসী*, এসটি, અનુસૂચિત જનજાતિ*, આદિવાસી*, એસટી, ਅਨੁਸੂਚਿਤ ਕਬੀਲ*,
     ਆਦਿਵਾਸੀ*, ਐਸਟੀ""",
    "SC": """sc, scs, scheduled caste, scheduled castes, dalit, anusuchit jati, anusuchit jaati, अनुसूचित जाति*, अनुसूचित जाती*, दलित*, एससी, பட்டியல் சாதி*,
     பட்டியலின*, ஆதிதிராவிட*, தலித்*, எஸ்சி, ఎస్సీ, ఎస్సి, దళిత*, షెడ్యూల్డ్ కుల*, ಪರಿಶಿಷ್ಟ ಜಾತಿ*, ದಲಿತ*, ಎಸ್ಸಿ, പട്ടികജാതി*, പട്ടിക ജാതി*, ദളിത*, ദലിത*, എസ്സി,
     তফসিলি জাতি*, তপশিলি জাতি*, তফশিলি জাতি*, দলিত*, এসসি, અનુસૂચિત જાતિ*, દલિત*, એસસી, ਅਨੁਸੂਚਿਤ ਜਾਤੀ*, ਦਲਿਤ*, ਐਸਸੀ""",
    "OBC": """बीसी, బీసీ, బిసి, obc, obcs, other backward class, other backward classes, backward class, backward classes, pichda varg, pichhda varg, ओबीसी, पिछड़ा वर्ग, पिछड़े वर्ग,
     पिछड़ी जाति, इतर मागास*, பிற்படுத்தப்பட்ட*, ஓபிசி, ఓబీసీ, ఓబిసి, వెనుకబడిన తరగతు*, ಒಬಿಸಿ, ಹಿಂದುಳಿದ ವರ್ಗ*, ഒബിസി, പിന്നാക്ക*, ওবিসি, অনগ্রসর শ্রেণি*,
     ઓબીસી, પછાત વર્ગ*, ਓਬੀਸੀ, ਪਛੜੀ ਸ਼੍ਰੇਣੀ*, ਪਛੜੀਆਂ ਸ਼੍ਰੇਣੀ*""",
    "General": "general category, general caste, open category, unreserved category, सामान्य वर्ग, सामान्य श्रेणी, खुला प्रवर्ग, खुल्या प्रवर्ग*",
    "Minority": """minority, minorities, alpsankhyak, अल्पसंख्य*, சிறுபான்மை*, మైనారిటీ*, మైనార్టీ*, ಅಲ್ಪಸಂಖ್ಯಾತ*, ന്യൂനപക്ഷ*, সংখ্যালঘু*, લઘુમતી*, ਘੱਟ ਗਿਣਤੀ*""",
}
RELIGIONS = {
    "muslim": """muslim, muslims, musalman, musalmaan, मुस्लिम*, मुसलमान*, முஸ்லி*, இஸ்லாமிய*, ముస్లిం*, ముస్లిమ్*, ಮುಸ್ಲಿಂ*, ಮುಸ್ಲಿಮ*, മുസ്ലിം*, മുസ്ലീം*,
     মুসলিম*, মুসলমান*, મુસ્લિમ*, મુસલમાન*, ਮੁਸਲਿਮ*, ਮੁਸਲਮਾਨ*""",
    "christian": """christian, christians, isai, ईसाई, इसाई, ख्रिश्चन, ख्रिस्ती, கிறிஸ்தவ*, கிறித்தவ*, క్రైస్తవ*, క్రిస్టియన్*, ಕ್ರೈಸ್ತ*, ಕ್ರಿಶ್ಚಿಯನ್*, ക്രിസ്ത്യ*,
     ക്രൈസ്തവ*, খ্রিস্টান*, খ্রিষ্টান*, ખ્રિસ્તી*, ਈਸਾਈ*, ਇਸਾਈ*""",
    "sikh": "sikh, sikhs, सिख, सिक्ख, शीख, சீக்கிய*, సిక్కు, సిక్కులు, ಸಿಖ್, സിഖ്*, শিখ, શીખ, ਸਿੱਖ",
    "buddhist": "bauddha, buddhist, buddhists, bauddh, बौद्ध*, பௌத்த*, బౌద్ధ*, ಬೌದ್ಧ*, ബുദ്ധമത*, বৌদ্ধ*, બૌદ્ધ*, ਬੋਧੀ",
    "jain": "jain, jains, जैन, சமண*, ஜைன*, జైన*, ಜೈನ*, ജൈന*, জৈন, જૈન, ਜੈਨ",
    "parsi": "parsi, parsis, zoroastrian, पारसी, பார்சி, పార్సీ, ಪಾರ್ಸಿ, പാഴ്സി, পারসি, પારસી, ਪਾਰਸੀ",
    "hindu": "hindu, hindus, हिंदू, हिन्दू, हिंदु, இந்து, హిందూ*, ಹಿಂದೂ, ഹിന്ദു*, হিন্দু, હિન્દુ, હિંદુ, ਹਿੰਦੂ",
}

# ---- work and study ----
STUDENT = """student, studying, studies in, i study, pursuing, chhatra, chatra, chhatr, vidyarthi*, padh raha, padh rahi, padh rahe, padhta, padhti, padhte,
 padhai kar*, shikto, shikte, shikat, छात्र, छात्रा, विद्यार्थी*, विद्यार्थिनी*, पढ़ रह*, पढ़ता, पढ़ती, पढ़ते, पढ़ाई कर*, शिकतो, शिकते, शिकत, மாணவ*, படிக்கிற*,
 విద్యార్థి, విద్యార్థిని*, చదువుతు*, ವಿದ್ಯಾರ್ಥಿ, ವಿದ್ಯಾರ್ಥಿನಿ*, ಓದುತ್ತ*, വിദ്യാർത്ഥി*, വിദ്യാർഥി*, പഠിക്കുന്ന*, ছাত্র, ছাত্রী, শিক্ষার্থী*, পড়ছি, পড়ছে, পড়ে, পড়ি,
 পড়াশোনা*, વિદ્યાર્થી*, વિદ્યાર્થિની*, ભણું, ભણે, ભણતો, ભણતી, અભ્યાસ કર*, ਵਿਦਿਆਰਥੀ*, ਵਿਦਿਆਰਥਣ*, ਪੜ੍ਹ ਰਿਹਾ, ਪੜ੍ਹ ਰਹੀ, ਪੜ੍ਹਦਾ, ਪੜ੍ਹਦੀ"""
# occupation group -> (what to call the occupation, words). The first group that matches wins.
OCCUPATIONS = {
    "fisherman": ("fisherman", """catch fish, fishing, मछली पकड़*, मासेमारी*, மீன் பிடி*, చేపలు పట్ట*, ಮೀನು ಹಿಡಿ*, മീൻ പിടി*, മത്സ്യബന്ധന*, মাছ ধরি, মাছ ধরে, માછલી પકડ*, ਮੱਛੀ ਫੜ*, fisherman, fishermen, fisherwoman, fisher, fish farmer, machhuara, machuara, machhimar, मछुआर*, मच्छीमार*, மீனவ*, మత్స్యకారు*, జాలరి*,
     ಮೀನುಗಾರ*, മത്സ്യത്തൊഴിലാളി*, മത്സ്യ തൊഴിലാളി*, মৎস্যজীবী*, জেলে, માછીમાર*, ਮਛੇਰਾ, ਮਛੇਰੇ"""),
    "agricultural_laborer": ("agricultural labourer", """दूसरों के खेत*, दुसऱ्याच्या शेतात, ਦੂਜਿਆਂ ਦੇ ਖੇਤ*, অন্যের জমিতে*, agricultural labourer, agricultural laborer, farm labourer, farm laborer, farm worker, khet mazdoor, khet majdoor,
     खेत मजदूर*, खेतिहर मजदूर*, शेतमजूर*, விவசாயக் கூலி*, వ్యవసాయ కూలీ*, ಕೃಷಿ ಕಾರ್ಮಿಕ*, കർഷക തൊഴിലാളി*, কৃষি শ্রমিক*, ખેતમજૂર*, ਖੇਤ ਮਜ਼ਦੂਰ*"""),
    "farmer": ("farmer", """i farm, our farm, my farm, kheti karta, kheti karti, शेतात, शेतकाम, চাষবাস*, চাষ করি, ખેતી, ਖੇਤੀ*, వ్యవసాయం, ಕೃಷಿ, കൃഷി, farmer, farmers, farming, cultivator, kisan, kisaan, kheti, shetkari, sheti, किसान*, कृषक*, खेती, शेतकरी, शेतकऱ्य*, शेती, விவசாயி*, உழவ*,
     రైతు*, ರೈತ*, ಕೃಷಿಕ*, കർഷക*, കൃഷിക്കാര*, কৃষক*, চাষি*, চাষী*, ખેડૂત*, ਕਿਸਾਨ*"""),
    "construction_worker": ("construction worker", """construction work, கட்டிட வேலை*, கட்டட வேலை*, నిర్మాణ పని*, ಕಟ್ಟಡ ಕೆಲಸ*, കെട്ടിടം പണി*, राजमिस्त्री का काम, construction worker, construction labourer, construction laborer, mason, building worker, rajmistri, raj mistri, निर्माण मजदूर*,
     निर्माण श्रमिक*, राजमिस्त्री, बांधकाम कामगार*, गवंडी, கட்டிடத் தொழிலாளி*, கட்டுமானத் தொழிலாளி*, భవన నిర్మాణ కార్మి*, ಕಟ್ಟಡ ಕಾರ್ಮಿಕ*, നിർമ്മാണ തൊഴിലാളി*, নির্মাণ শ্রমিক*,
     રાજમિસ્ત્રી, કડિયા, બાંધકામ શ્રમિક*, ਉਸਾਰੀ ਮਜ਼ਦੂਰ*, ਰਾਜ ਮਿਸਤਰੀ"""),
    "artisan_craftsperson": ("artisan", """stitching, tailoring, embroidery, pottery, weaving, silai kar*, सिलाई कर*, सिलाई का काम कर*, कढ़ाई कर*, भरतकाम, शिवणकाम, చేనేత*, ಕಸೂತಿ, ભરતકામ, সেলাই করি, সেলাইয়ের কাজ, ਸਿਲਾਈ ਕਰ*, ਕਢਾਈ ਕਰ*, artisan, weaver, potter, carpenter, blacksmith, craftsman, craftsperson, cobbler, tailor, darzi, bunkar, kumhar, badhai, sutar, बुनकर*, कुम्हार*, बढ़ई*,
     लोहार*, कारीगर*, दर्जी*, शिंपी, सुतार*, நெசவாள*, தச்ச*, குயவ*, தையல்காரர்*, నేత కార్మి*, వడ్రంగి*, కుమ్మరి*, దర్జీ*, ನೇಕಾರ*, ಬಡಗಿ*, ಕುಂಬಾರ*, ದರ್ಜಿ*, നെയ്ത്തുകാര*,
     മരപ്പണിക്കാര*, তাঁতি*, কুমোর*, ছুতোর*, দর্জি, কারিগর*, વણકર*, કુંભાર*, સુથાર*, દરજી*, કારીગર*, ਕਾਰੀਗਰ*, ਤਰਖਾਣ*, ਦਰਜ਼ੀ*"""),
    "self_employed": ("street vendor or shopkeeper", """sell vegetables, sell fruits, sabzi bech*, सब्जी बेच*, भाजी विक*, காய்கறி விற்*, కూరగాయలు అమ్ము*, ತರಕಾರಿ ಮಾರು*, പച്ചക്കറി വിൽ*, সবজি বিক্রি*, সব্জি বিক্রি*, શાકભાજી વેચ*, ਸਬਜ਼ੀ ਵੇਚ*, street vendor, vendor, hawker, shopkeeper, shop owner, self employed, self-employed, dukandar, dukaandar, rehdi, thela, feriwala, रेहड़ी*,
     ठेला*, ठेले*, फेरीवाल*, दुकानदार*, தெருவோர வியாபாரி*, கடைக்காரர்*, వీధి వ్యాపారి*, దుకాణదారు*, ಬೀದಿ ವ್ಯಾಪಾರಿ*, തെരുവ് കച്ചവട*, হকার*, দোকানদার*, ફેરિયા*, દુકાનદાર*, ਰੇਹੜੀ*, ਦੁਕਾਨਦਾਰ*"""),
    "entrepreneur": ("business owner", "entrepreneur, businessman, businesswoman, business owner, उद्यमी, उद्योजक, व्यापारी, தொழில்முனைவோர், పారిశ్రామికవేత్త, ಉದ್ಯಮಿ, സംരംഭക*, উদ্যোক্তা, ઉદ્યોગસાહસિક, ਉੱਦਮੀ"),
    "teacher_faculty": ("teacher", """teacher, professor, lecturer, shikshak, adhyapak, शिक्षक, शिक्षिका, अध्यापक, अध्यापिका, प्राध्यापक, प्रोफेसर, ஆசிரிய*, ఉపాధ్యాయు*, టీచర్*, ಶಿಕ್ಷಕ*, അധ്യാപക*,
     അധ്യാപിക*, শিক্ষক, শিক্ষিকা, શિક્ષક, શિક્ષિકા, ਅਧਿਆਪਕ*"""),
    "health_worker": ("health worker", """nurse, doctor, asha worker, anganwadi worker, health worker, नर्स, डॉक्टर, आशा कार्यकर्ता, आंगनवाड़ी कार्यकर्ता, अंगणवाडी सेविका, செவிலிய*, மருத்துவர், నర్సు*,
     ನರ್ಸ್, നഴ്സ്*, নার্স, નર્સ, ਨਰਸ"""),
    "engineer_scientist": ("engineer", "software engineer, engineer, scientist, इंजीनियर, अभियंता, वैज्ञानिक, பொறியாளர், ఇంజనీర్, ಇಂಜಿನಿಯರ್, എൻജിനീയർ, ইঞ্জিনিয়ার, એન્જિનિયર, ਇੰਜੀਨੀਅਰ"),
    "ex_serviceman": ("ex-serviceman", """ex serviceman, ex-serviceman, ex servicemen, ex army, ex-army, retired soldier, veteran, purv sainik, पूर्व सैनिक*, भूतपूर्व सैनिक*, माजी सैनिक*,
     முன்னாள் படைவீர*, முன்னாள் ராணுவ*, మాజీ సైనికు*, ಮಾಜಿ ಸೈನಿಕ*, വിമുക്തഭട*, প্রাক্তন সৈনিক*, પૂર્વ સૈનિક*, માજી સૈનિક*, ਸਾਬਕਾ ਫੌਜੀ*, ਸਾਬਕਾ ਸੈਨਿਕ*"""),
    "government_employee": ("government employee", """government employee, govt employee, government servant, sarkari karmchari, सरकारी कर्मचारी*, शासकीय कर्मचारी*, அரசு ஊழிய*, ప్రభుత్వ ఉద్యోగి*, ಸರ್ಕಾರಿ ನೌಕರ*,
     സർക്കാർ ജീവനക്കാര*, সরকারি কর্মচারী*, સરકારી કર્મચારી*, ਸਰਕਾਰੀ ਮੁਲਾਜ਼ਮ*"""),
    "homemaker": ("homemaker", "housewife, house wife, homemaker, home maker, grihini, gruhini, गृहिणी, இல்லத்தரசி*, గృహిణి*, ಗೃಹಿಣಿ*, വീട്ടമ്മ*, গৃহিণী, গৃহবধূ, ગૃહિણી, ਘਰੇਲੂ ਔਰਤ"),
    "unemployed": ("unemployed", """lost job, job chhoot gayi, job chhut gayi, naukri chhoot gayi, naukri chali gayi, नौकरी छूट ग*, नौकरी चली गई, नोकरी गेली, বেকার, બેકાર, ਵਿਹਲਾ, unemployed, jobless, no job, lost my job, without a job, without job, berojgar*, berozgar*, बेरोजगार*, வேலையில்லா*, வேலை இல்லை, வேலை இல்லாத*, నిరుద్యోగి*,
     నిరుద్యోగు*, ఉద్యోగం లేదు, ನಿರುದ್ಯೋಗಿ*, ಕೆಲಸ ಇಲ್ಲ, ಕೆಲಸವಿಲ್ಲ, തൊഴിൽരഹിത*, തൊഴിലില്ലാ*, ജോലി ഇല്ല, ജോലിയില്ല, বেকার, চাকরি নেই, બેરોજગાર*, નોકરી નથી, ਬੇਰੁਜ਼ਗਾਰ*, ਬੇਰੋਜ਼ਗਾਰ*"""),
    "artist_performer": ("artist", "artist, musician, singer, dancer, kalakar, कलाकार, कलावंत, கலைஞ*, కళాకారు*, ಕಲಾವಿದ*, കലാകാര*, শিল্পী, કલાકાર, ਕਲਾਕਾਰ"),
    "unorganised_worker": ("labourer", """drive an auto, drive auto, drive a taxi, drive a truck, drive a cab, house maid, auto chalata, dihadi, मजदूरी, दिहाड़ी*, ऑटो चलाता, रिक्शा चलाता, रिक्षा चालवतो, धुणीभांडी, झाड़ू पोंछा, बर्तन मांज*, ஆட்டோ ஓட்டு*, ఆటో నడుపు*, ಆಟೋ ಓಡಿಸು*, ഓട്ടോ ഓടിക്കു*, টোটো চালাই, রিকশা চালাই, অটো চালাই, રિક્ષા ચલાવું, ਦਿਹਾੜੀ*, ਰਿਕਸ਼ਾ ਚਲਾ*, labourer, laborer, daily wage, daily wager, domestic worker, maid, driver, coolie, mazdoor, majdoor, majdur, kamgar, मजदूर*, श्रमिक, कामगार, मजूर, ड्राइवर, चालक,
     கூலி*, ஓட்டுநர்*, కూలీ*, డ్రైవర్*, కార్మికు*, ಕೂಲಿ*, ಕಾರ್ಮಿಕ*, ಚಾಲಕ*, കൂലിപ്പണി*, ഡ്രൈവർ*, শ্রমিক, দিনমজুর*, ড্রাইভার, મજૂર*, ડ્રાઇવર, શ્રમિક, ਮਜ਼ਦੂਰ*, ਡਰਾਈਵਰ*"""),
}
GRADE = """class, grade, std, standard, kaksha, iyatta, कक्षा, क्लास, इयत्ता, வகுப்பு*, తరగతి*, ತರಗತಿ*, ക്ലാസ്*, ക്ലാസി*, শ্রেণি*, শ্রেণী*, ক্লাস, ધોરણ*, ਜਮਾਤ*, ਕਲਾਸ"""
GRADES_IN_WORDS = {
    1: "ஒன்றாம் வகுப்பு*, ഒന്നാം ക്ലാസ*, ఒకటో తరగతి*, ಒಂದನೇ ತರಗತಿ*, પહેલા ધોરણ*, ਪਹਿਲੀ ਜਮਾਤ*", 2: "இரண்டாம் வகுப்பு*, രണ്ടാം ക്ലാസ*, రెండో తరగతి*, ಎರಡನೇ ತರಗತಿ*, બીજા ધોરણ*, ਦੂਜੀ ਜਮਾਤ*",
    3: "மூன்றாம் வகுப்பு*, മൂന്നാം ക്ലാസ*, మూడో తరగతి*, ಮೂರನೇ ತರಗತಿ*, ત્રીજા ધોરણ*, ਤੀਜੀ ਜਮਾਤ*", 4: "நான்காம் வகுப்பு*, നാലാം ക്ലാസ*, నాలుగో తరగతి*, ನಾಲ್ಕನೇ ತರಗತಿ*, ચોથા ધોરણ*, ਚੌਥੀ ਜਮਾਤ*",
    5: "ஐந்தாம் வகுப்பு*, അഞ്ചാം ക്ലാസ*, ఐదో తరగతి*, ಐದನೇ ತರಗತಿ*, પાંચમા ધોરણ*, ਪੰਜਵੀਂ*, पांचवीं, पाचवी*, paanchvi, panchvi, ক্লাস ফাইভ*", 6: "ஆறாம் வகுப்பு*, ആറാം ക്ലാസ*, ఆరో తరగతి*, ಆರನೇ ತರಗತಿ*, છઠ્ઠા ધોરણ*, ਛੇਵੀਂ*, छठी, छठवीं, सहावी*, chhathi, ক্লাস সিক্স*", 7: "ஏழாம் வகுப்பு*, ഏഴാം ക്ലാസ*, ఏడో తరగతి*, ಏಳನೇ ತರಗತಿ*, સાતમા ધોરણ*, ਸੱਤਵੀਂ*, सातवीं, सातवी*, saatvi, satvi, ক্লাস সেভেন*",
    8: "எட்டாம் வகுப்பு*, എട്ടാം ക്ലാസ*, ఎనిమిదో తరగతి*, ಎಂಟನೇ ತರಗತಿ*, આઠમા ધોરણ*, ਅੱਠਵੀਂ*, आठवीं, आठवी*, aathvi, ক্লাস এইট*", 9: "ஒன்பதாம் வகுப்பு*, ഒമ്പതാം ക്ലാസ*, తొమ్మిదో తరగతి*, ಒಂಬತ್ತನೇ ತರಗತಿ*, નવમા ધોરણ*, ਨੌਵੀਂ*, नौवीं, नववी*, nauvi, ক্লাস নাইন*", 10: "பத்தாம் வகுப்பு*, പത്താം ക്ലാസ*, పదో తరగతి*, ಹತ್ತನೇ ತರಗತಿ*, દસમા ધોરણ*, ਦਸਵੀਂ*, दसवीं, दहावी*, dasvi, dasvin, dahavi, মাধ্যমিক, ক্লাস টেন*, matric",
    11: "பதினொன்றாம் வகுப்பு*, പതിനൊന്നാം ക്ലാസ*, పదకొండో తరగతి*, ಹನ್ನೊಂದನೇ ತರಗತಿ*, અગિયારમા ધોરણ*, ਗਿਆਰਵੀਂ*, ਗਿਆਰ੍ਹਵੀਂ*, ग्यारहवीं, अकरावी*, gyarahvi, akravi, ক্লাস ইলেভেন*", 12: "பன்னிரண்டாம் வகுப்பு*, പന്ത്രണ്ടാം ക്ലാസ*, పన్నెండో తరగతి*, ಹನ್ನೆರಡನೇ ತರಗತಿ*, બારમા ધોરણ*, ਬਾਰਵੀਂ*, ਬਾਰ੍ਹਵੀਂ*, बारहवीं, बारावी*, barahvi, baravi, উচ্চ মাধ্যমিক, ক্লাস টুয়েলভ*",
}
PASSED = "pass, passed, completed, finished, पास, उत्तीर्ण, பாஸ், పాస్, ಪಾಸ್, പാസ്, পাশ, પાસ, ਪਾਸ"
DOING = "doing, pursuing, studying, in, kar raha, kar rahi, कर रह*, करत"
# words, field of study, level; every match adds what is still unknown
COURSES = [
    ("phd, doctorate, doctoral, research scholar, mphil, पीएचडी, முனைவர், పీహెచ్‌డీ, ಪಿಎಚ್‌ಡಿ, പിഎച്ച്ഡി, পিএইচডি, પીએચડી, ਪੀਐਚਡੀ", None, "doctoral"),
    ("iti, आईटीआई, आयटीआय, ஐடிஐ, ఐటీఐ, ಐಟಿಐ, ഐടിഐ, আইটিআই, આઈટીઆઈ, ਆਈਟੀਆਈ", "vocational", "diploma_iti"),
    ("diploma, polytechnic, डिप्लोमा, पॉलिटेक्निक, டிப்ளமோ, డిప్లొమా, ಡಿಪ್ಲೊಮಾ, ഡിപ്ലോമ, ডিপ্লোমা, ડિપ્લોમા, ਡਿਪਲੋਮਾ", None, "diploma_iti"),
    ("btech, बीटेक, பிடெக், బీటెక్, ಬಿಟೆಕ್, ബിടെക്, বিটেক, બીટેક, ਬੀਟੈਕ", "engineering", "undergraduate"),
    ("mtech, एमटेक", "engineering", "postgraduate"),
    ("""engineering, इंजीनियरिंग, इंजिनिअरिंग, अभियांत्रिकी, பொறியியல், இன்ஜினியரிங், ఇంజనీరింగ్, ఇంజినీరింగ్, ಇಂಜಿನಿಯರಿಂಗ್, ಎಂಜಿನಿಯರಿಂಗ್, എൻജിനീയറിംഗ്, എഞ്ചിനീയറിംഗ്,
     ইঞ্জিনিয়ারিং, એન્જિનિયરિંગ, એન્જિનિયરીંગ, ਇੰਜੀਨੀਅਰਿੰਗ""", "engineering", None),
    ("mbbs, bds, एमबीबीएस, எம்பிபிஎஸ், ఎంబీబీఎస్, ಎಂಬಿಬಿಎಸ್, എംബിബിഎസ്, এমবিবিএস, એમબીબીએસ, ਐਮਬੀਬੀਐਸ", "medical", "undergraduate"),
    ("nursing, medical student, medical college, pharmacy, नर्सिंग, நர்சிங், నర్సింగ్, ನರ್ಸಿಂಗ್, നഴ്സിംഗ്, নার্সিং, નર્સિંગ, ਨਰਸਿੰਗ", "medical", None),
    ("llb, law student, एलएलबी, वकालत की पढ़ाई", "law", "undergraduate"),
    ("llm", "law", "postgraduate"),
    ("mba, एमबीए, எம்பிஏ, ఎంబీఏ, ಎಂಬಿಎ, എംബിഎ, এমবিএ, એમબીએ, ਐਮਬੀਏ", "management", "postgraduate"),
    ("bba", "management", "undergraduate"),
    ("bachelor-of-education, बीएड, பிஎட், బీఈడీ, ಬಿಎಡ್, ബിഎഡ്, বিএড, બીએડ, ਬੀਐਡ, ਬੀਐੱਡ", "teaching", "undergraduate"),
    ("bsc agriculture, agriculture degree, बीएससी कृषि", "agriculture", "undergraduate"),
    ("bsc, bca, बीएससी, பிஎஸ்சி, బీఎస్సీ, ബിഎസ്‌സി, বিএসসি, બીએસસી, ਬੀਐਸਸੀ", "science", "undergraduate"),
    ("msc, mca, एमएससी", "science", "postgraduate"),
    ("ba, बीए, பிஏ, బీఏ, ಬಿಎ, ബിഎ, বিএ, બીએ, ਬੀਏ", "arts", "undergraduate"),
    ("एमए, எம்ஏ, ఎంఏ, എംഎ, এমএ, એમએ, ਐਮਏ", "arts", "postgraduate"),
    ("bcom, undergraduate, under graduate, bachelors, bachelor's, बीकॉम, स्नातक", None, "undergraduate"),
    ("mcom, masters, master's, postgraduate, post graduate, post graduation, स्नातकोत्तर", None, "postgraduate"),
]

# ---- illness and special groups ----
CONDITIONS = {
    "cancer": """cancer, tumour, tumor, chemotherapy, कैंसर*, कर्करोग*, कॅन्सर*, कैन्सर*, புற்றுநோய்*, புற்று நோய்*, కేన్సర్*, క్యాన్సర్*, ಕ್ಯಾನ್ಸರ್*, കാൻസർ*, ക്യാൻസർ*, അർബുദ*,
     ক্যান্সার*, ক্যানসার*, કેન્સર*, કૅન્સર*, ਕੈਂਸਰ*""",
    "kidney_disease": """kidney, dialysis, gurda, gurde, किडनी*, गुर्दे, डायलिसिस, मूत्रपिंड*, சிறுநீரக*, டயாலிசிஸ், కిడ్నీ*, డయాలసిస్, మూత్రపిండ*, ಕಿಡ್ನಿ*, ಮೂತ್ರಪಿಂಡ*, ಡಯಾಲಿಸಿಸ್,
     കിഡ്നി*, വൃക്ക*, ഡയാലിസിസ്, কিডনি*, ডায়ালিসিস, કિડની*, ડાયાલિસિસ, ਗੁਰਦ*, ਕਿਡਨੀ*""",
    "heart_disease": """heart disease, heart patient, heart problem, heart attack, heart surgery, heart operation, dil ki bimari, हृदय*, दिल की बीमारी, दिल का दौरा, இதய நோய்*,
     இருதய நோய்*, గుండె*, ಹೃದ್ರೋಗ*, ಹೃದಯ ರೋಗ*, ഹൃദ്രോഗ*, হৃদরোগ*, હૃદય રોગ*, હૃદયરોગ*, ਦਿਲ ਦੀ ਬਿਮਾਰੀ""",
    "hiv": "hiv, aids, एचआईवी, एचआयव्ही, एड्स, எச்ஐவி, எய்ட்ஸ், హెచ్‌ఐవీ, ఎయిడ్స్, ಎಚ್‌ಐವಿ, ಏಡ್ಸ್, എച്ച്ഐവി, എയ്ഡ്സ്, এইচআইভি, এইডস, એચઆઈવી, એઇડ્સ, ਐਚਆਈਵੀ, ਏਡਜ਼",
    "tuberculosis": "tb, tuberculosis, टीबी, क्षयरोग*, காசநோய்*, టీబీ, క్షయ*, ಕ್ಷಯ*, ಟಿಬಿ, ക്ഷയരോഗ*, ടിബി, যক্ষ্মা*, টিবি, ટીબી, ક્ષય*, ਟੀਬੀ",
}
CONDITIONS |= {
    "mental_illness": "depression, mental illness, mental health, schizophrenia, bipolar, अवसाद, डिप्रेशन, मानसिक रोग*, मानसिक बीमारी, मानसिक आजार, மனநோய்*, மன அழுத்த*, మానసిక వ్యాధి*, ಮಾನಸಿಕ ಕಾಯಿಲೆ*, മാനസിക രോഗ*, മാനസികരോഗ*, মানসিক রোগ*, માનસિક બીમારી, ਮਾਨਸਿਕ ਰੋਗ*",
    "blood_disorder": "thalassemia, thalassaemia, sickle cell, haemophilia, hemophilia, थैलेसीमिया*, थॅलेसेमिया*, सिकल सेल, தலசீமியா*, తలసేమియా*, ಥಲಸ್ಸೆಮಿಯಾ*, തലാസീമിയ*, থ্যালাসেমিয়া*, થેલેસેમિયા*, ਥੈਲੇਸੀਮੀਆ*",
}
# besides the English and Hindi patterns in vocab
GROUPS = {
    "ex_serviceman_family": "fauj me the, fauj mein the, फौज में थे, सेना में थे, shaheed, शहीद*, தியாகி ராணுவ*, শহীদ সৈনিক*, ਫੌਜ ਵਿੱਚ*, ਸ਼ਹੀਦ*",
    "freedom_fighter_family": "swatantrata senani, சுதந்திரப் போராட்ட வீர*, స్వాతంత్ర్య సమరయోధు*, ಸ್ವಾತಂತ್ರ್ಯ ಹೋರಾಟಗಾರ*, സ്വാതന്ത്ര്യ സമര സേനാനി*, স্বাধীনতা সংগ্রামী*, સ્વાતંત્ર્ય સેનાની*, ਆਜ਼ਾਦੀ ਘੁਲਾਟੀ*",
    "acid_attack_survivor": "ஆசிட்*, యాసిడ్*, ಆಸಿಡ್*, ആസിഡ്*, অ্যাসিড*, એસિડ*, ਤੇਜ਼ਾਬ*",
    "domestic_violence_survivor": "beats me, hits me, mujhe marta, mujhe maarta, मुझे मारता, मुझे पीटता, मारहाण*, அடிக்கிறார், கொடுமை*, కొడుతున్నా*, ಹೊಡೆಯುತ್ತಾ*, തല്ലുന്നു, আমাকে মারে, মারধর*, મને મારે છે, ਮੈਨੂੰ ਮਾਰਦਾ",
    "nomadic_tribe": "भटक्या*, विमुक्त*, nomadic tribe, denotified tribe",
    "orphan": """lost both parents, parents died, parents are dead, no parents, मां बाप नहीं, माता पिता नहीं, आई वडील नाहीत, அனாதை*, అనాథ*, ಅನಾಥ*, അനാഥ*, അച്ഛനും അമ്മയും മരിച്ച*, অনাথ*, અનાથ*, ਅਨਾਥ*, ਯਤੀਮ*,
     anath, अनाथ*""",
    "single_woman": "husband left me, left by my husband, deserted by my husband, pati ne chhod*, पति ने छोड़*, नवऱ्याने सोड*, கணவர் கைவிட்ட*, স্বামী আমাকে ছেড়ে*, স্বামী ছেড়ে*, પતિએ છોડી*, ਪਤੀ ਨੇ ਛੱਡ*",
}

# ---- what they ask for ----
WANT = """need, needs, want, wants, looking for, searching for, search for, require, requires, find, get, apply for, build, buy, chahiye, chaiye, chahie, chahta, chahti, hava, havi,
 pahije, banana hai, चाहिए, चाहिये, चाहता, चाहती, चाहते, तलाश, जरूरत, बनाना, बनवाना, ढूंढ*, हवा, हवी, हवे, हवं, पाहिजे, बांधाय*, शोध*, வேண்டும், வேணும், தேவை*, தேடு*, కావాలి, అవసరం, వెతుకు*,
 ಬೇಕು, ಬೇಕಾಗ*, ಬೇಕಿದೆ, ಹುಡುಕು*, വേണം, ആവശ്യ*, അന്വേഷ*, চাই, দরকার, লাগবে, প্রয়োজন, খুঁজছি, જોઈએ, જોઇએ, જરૂર*, શોધ*, ਚਾਹੀਦ*, ਲੋੜ*, ਲੱਭ*"""
TOPICS = {          # named outright
    "scholarship": "scholarship, scholarships, chhatravritti, chatravritti, chhatravriti, shishyavrutti, shishyavrutti*, vajifa, wazifa",
    "loan": "loan, loans, karz, karza, karj, karja, rin, రుణం, అప్పు, ಸಾಲ, വായ്പ*, ধার, ધિરાણ",
    "pension": "pensan, pention, pensn, pension, penshan",
    "insurance": "insurance, bima, beema, vima",
    "health": """therapy, ಆಪರೇಷನ್*, ಶಸ್ತ್ರಚಿಕಿತ್ಸೆ*, ഓപ്പറേഷൻ*, ilaj, ilaaj, upchar, upchaar, operation, surgery, treatment, medical help, medical expenses, hospital, उपचार*, ऑपरेशन, शस्त्रक्रिया, अस्पताल*, மருத்துவ உதவி,
     அறுவை சிகிச்சை*, వైద్యం, వైద్య సహాయం, ఆపరేషన్, ವೈದ್ಯಕೀಯ*, ശസ്ത്രക്രിയ*, অপারেশন, ઈલાજ, ઇલાજ, ઓપરેશન, ਆਪਰੇਸ਼ਨ""",
    "employment": """livelihood, employment, rojgar, rozgar, ajivika, aajeevika, रोजगार, आजीविका, उपजीविका, வாழ்வாதார*, வேலைவாய்ப்பு*, జీవనోపాధి*, ఉపాధి*, ಜೀವನೋಪಾಯ*, ഉപജീവന*,
     জীবিকা*, কর্মসংস্থান*, રોજગાર*, આજીવિકા, ਰੁਜ਼ਗਾਰ*""",
    "skill_training": "want to learn, seekhna chaht*, sikhna chaht*, सीखना चाहत*, शिकायचे आहे, शिकायची आहे, shikaychi aahe, shikayche aahe, கற்றுக்கொள்ள*, నేర్చుకోవాలి*, ಕಲಿಯಬೇಕು*, പഠിക്കണം, শিখতে চাই, શીખવું છે, શીખવા, ਸਿੱਖਣਾ ਚਾਹੁੰਦ*, skill training, skill development, vocational training, kaushal, prashikshan",
    "internship": "apprentice, अप्रेंटिस*, ஆப்ரெண்டிஸ்*, అప్రెంటిస్*, ಅಪ್ರೆಂಟಿಸ್*, അപ്രന്റിസ്*, অ্যাপ্রেন্টিস*, એપ્રેન્ટિસ*, ਅਪ੍ਰੈਂਟਿਸ*, internship, internships, apprenticeship",
    "housing": "housing, awas, aawas, awaas, gharkul, आवास*, घरकुल*, ವಸತಿ ಯೋಜನೆ*, ভবন নির্মাণ, আবাস*, આવાસ*, ਆਵਾਸ",
    "marriage": "marriage, wedding, shaadi, shadi, vivah, lagna, शादी, विवाह*, लग्न*, திருமண*, పెళ్లి*, వివాహ*, ಮದುವೆ*, ವಿವಾಹ*, വിവാഹ*, കല്യാണ*, বিয়ে*, বিবাহ*, લગ્ન*, ਵਿਆਹ*",
    "maternity": """pregnant, pregnancy, maternity, delivery, garbhvati, garbhavati, गर्भवती, गरोदर*, प्रसूति, प्रसूती, கர்ப்பிணி*, கர்ப்ப*, గర్భిణి*, గర్భవతి*, ప్రసూతి*, ಗರ್ಭಿಣಿ*, ಹೆರಿಗೆ*,
     ഗർഭിണി*, പ്രസവ*, গর্ভবতী, ગર્ભવતી, સગર્ભા, પ્રસૂતિ*, ਗਰਭਵਤੀ""",
    "agriculture": """well for irrigation, borewell, विहीर*, कुआं*, बोरवेल*, ধানের বীজ, বীজ, સિંચાઈ, ਟਿਊਬਵੈੱਲ*, crop, crops, seeds, fertiliser, fertilizer, tractor, irrigation, fasal, फसल*, बीज, ट्रैक्टर, सिंचाई, ट्रॅक्टर, सिंचन, பயிர்*, உரம், పంట*, ఎరువు*, ట్రాక్టర్, ರಸಗೊಬ್ಬರ,
     ಟ್ರ್ಯಾಕ್ಟರ್, ട്രാക്ടർ, ফসল*, ট্রাক্টর, ટ્રેક્ટર, ਫ਼ਸਲ*, ਟਰੈਕਟਰ""",
    "cash_assistance": """financial help, financial assistance, financial support, financial aid, arthik madad, aarthik madad, aarthik sahayata, आर्थिक मदद, आर्थिक सहायता, आर्थिक मदत, பண உதவி,
     நிதி உதவி, நிதியுதவி, ఆర్థిక సహాయం, ಆರ್ಥಿಕ ನೆರವು, സാമ്പത്തിക സഹായം, আর্থিক সাহায্য, আর্থিক সহায়তা, આર્થિક મદદ, આર્થિક સહાય, ਆਰਥਿਕ ਮਦਦ, ਵਿੱਤੀ ਸਹਾਇਤਾ""",
    "education": "fees, fee, school books, textbooks, notebooks, padhai ke liye, फीस*, पढ़ाई के लिए, पुस्तकांसाठी, किताबों के लिए, கட்டணம், ఫీజు*, ಶುಲ್ಕ*, ഫീസ്*, পড়ার খরচ*, ফি, ફી, ਫੀਸ*, school fees, college fees, tuition fees, education, शिक्षा*, शिक्षण, शिक्षणासाठी, கல்வி, విద్య, ಶಿಕ್ಷಣ*, വിദ്യാഭ്യാസ*, শিক্ষা, શિક્ષણ, ਸਿੱਖਿਆ",
}
BARE_TOPICS = {     # also ordinary words ("my house", "I have a job"): they count next to a word for wanting, or alone
    "housing": "house, home, ghar, makan, makaan, घर, मकान, வீடு, ఇల్లు, ಮನೆ, വീട്, বাড়ি, ঘর, ઘર, મકાન, ਘਰ, ਮਕਾਨ",
    "employment": "job, jobs, work, naukri, nokri, kaam, नौकरी, काम, नोकरी, வேலை, ఉద్యోగం, ಕೆಲಸ, ಉದ್ಯೋಗ, ജോലി, চাকরি, কাজ, નોકરી, કામ, ਨੌਕਰੀ, ਕੰਮ",
    "health": "health, medical, swasthya, medicine, स्वास्थ्य, आरोग्य, दवा, दवाई, औषध, மருத்துவம், மருந்து, ఆరోగ్యం, మందులు, ಆರೋಗ್ಯ, ಔಷಧಿ, ആരോഗ്യം, മരുന്ന്, স্বাস্থ্য, ওষুধ, આરોગ્ય, દવા, ਸਿਹਤ, ਦਵਾਈ",
    "skill_training": "training, ट्रेनिंग, பயிற்சி, శిక్షణ, ತರಬೇತಿ, പരിശീലനം, প্রশিক্ষণ, તાલીમ, ਸਿਖਲਾਈ",
    "cash_assistance": "money, paisa, paise, पैसा, पैसे, பணம், డబ్బు, ಹಣ, പണം, টাকা, પૈસા, ਪੈਸੇ",
}
ALONE_TOPICS = {    # count only when they are the whole query; in a sentence they describe a plan or a place
    "loan": "business, startup, vyapar, vyavsay, dhandha, व्यापार, व्यवसाय, धंदा, வணிகம், தொழில், వ్యాపారం, ವ್ಯಾಪಾರ, ബിസിനസ്, ব্যবসা, ધંધો, વ્યવસાય, ਕਾਰੋਬਾਰ",
    "housing": "hostel, छात्रावास, हॉस्टल, वसतिगृह, விடுதி, హాస్టల్, ಹಾಸ್ಟೆಲ್, ഹോസ്റ്റൽ, হোস্টেল, ছাত্রাবাস, હોસ્ટેલ, છાત્રાલય, ਹੋਸਟਲ",
}
NEEDS = {
    "lpg": "lpg, gas connection, gas cylinder, gas stove, cooking gas, gas chulha, गैस, गॅस, எரிவாயு*, గ్యాస్, ಗ್ಯಾಸ್, ಅಡುಗೆ ಅನಿಲ, ഗ്യാസ്*, পাচক গ্যাস, গ্যাস, ગેસ, ਗੈਸ",
    "electricity": "കറന്റ് കണക്ഷൻ, കറണ്ട്*, electricity, electric bill, power bill, bijli, बिजली, वीज, वीजबिल, மின்சார*, విద్యుత్*, కరెంటు, ವಿದ್ಯುತ್*, ಕರೆಂಟ್, വൈദ്യുതി*, বিদ্যুৎ*, વીજળી*, ਬਿਜਲੀ",
    "water_sanitation": """toilet, latrine, shauchalay, drinking water, tap water, water connection, शौचालय*, पेयजल, पीने का पानी, पिण्याचे पाणी, கழிப்பறை*, கழிவறை*, குடிநீர்*, మరుగుదొడ్డి,
     తాగునీరు, ಶೌಚಾಲಯ*, ಕುಡಿಯುವ ನೀರು, ശൗചാലയ*, കുടിവെള്ള*, শৌচাগার*, শৌচালয়*, পানীয় জল, શૌચાલય*, પીવાનું પાણી, ਪਖਾਨਾ, ਪੀਣ ਵਾਲਾ ਪਾਣੀ""",
    "ration_food": "ration, ration card, food grain, foodgrain, राशन*, रेशन*, शिधापत्रिका, ரேஷன்*, రేషన్*, ರೇಷನ್*, ಪಡಿತರ*, റേഷൻ*, রেশন*, રેશન*, રાશન*, ਰਾਸ਼ਨ*",
}

# ---- speaker and relatives ----
SPEAKER = """i, i'm, im, i've, mai, mujhe, mujhko, mi, mala, मैं, मै, मुझे, मुझको, मी, मला, நான், எனக்கு, నేను, నాకు, ನಾನು, ನನಗೆ, ഞാൻ, എനിക്ക്, আমি, আমাকে, હું, મને, મારે, ਮੈਂ, ਮੈਨੂੰ"""
MY = """my, our, meri, mera, mere, hamare, hamari, hamara, apni, apne, apna, majhi, majha, majhe, majhya, mazi, maza, maze, mazhya, मेरी, मेरा, मेरे, हमारी, हमारे, हमारा, अपनी, अपने,
 अपना, माझी, माझा, माझे, माझ्या, आमचे, आमची, आमच्या, என், என்னுடைய, எனது, எங்கள், మా, నా, ನನ್ನ, ನಮ್ಮ, എന്റെ, എൻ്റെ, ഞങ്ങളുടെ, আমার, আমাদের, મારી, મારા, મારો, અમારા, ਮੇਰੀ, ਮੇਰਾ, ਮੇਰੇ, ਸਾਡੇ"""
# gender, life stage, words that count after "my"
RELATIVES = [
    ("male", None, "father, dad, daddy, papa, pita*, abbu, vadil*, पिता*, पापा, वडील*, वडिल*, அப்பா*, தந்தை*, నాన్న*, తండ్రి*, ತಂದೆ*, ಅಪ್ಪ*, അച്ഛ*, പിതാവ്*, বাবা*, পিতা*, પિતા*, પપ્પા*, ਪਿਤਾ*, ਪਾਪਾ, ਬਾਪੂ"),
    ("female", None, "mother, mom, mummy, maa, mata, mataji, amma, ammi, aai, aaila, माँ, माता*, मम्मी, आई, आईला, आईसाठी, அம்மா*, தாய்*, తల్లి*, అమ్మ*, ತಾಯಿ*, ಅಮ್ಮ*, അമ്മ*, മാതാവ്*, মা, মায়ের, মাকে, માતા*, મમ્મી*, મા, ਮਾਂ, ਮਾਤਾ*, ਮੰਮੀ"),
    ("male", "senior", "grandfather, grandpa, dada, dadaji, nana, nanaji, ajoba*, दादा, दादाजी, नाना, नानाजी, आजोबा*, தாத்தா*, తాత*, ಅಜ್ಜ, ಅಜ್ಜನ*, ತಾತ*, മുത്തച്ഛ*, അപ്പൂപ്പ*, ঠাকুরদা*, দাদু*, દાદા*, નાના*, ਦਾਦਾ*, ਨਾਨਾ*"),
    ("female", "senior", "grandmother, grandma, granny, dadi, dadiji, nani, aaji, दादी*, नानी*, आजी*, பாட்டி*, అమ్మమ్మ*, నాయనమ్మ*, బామ్మ*, ಅಜ್ಜಿ*, മുത്തശ്ശി*, അമ്മൂമ്മ*, ঠাকুমা*, দিদিমা*, દાદી*, નાની*, ਦਾਦੀ*, ਨਾਨੀ*"),
    ("male", None, HUSBAND),
    ("female", None, "wife, patni, biwi, bayko, baykola, पत्नी*, बीवी, बायको*, மனைவி*, భార్య*, ಹೆಂಡತಿ*, ಪತ್ನಿ*, ഭാര്യ*, স্ত্রী*, পত্নী*, પત્ની*, ਪਤਨੀ, ਘਰਵਾਲੀ"),
    ("male", None, "son, beta, bete, mulga, mulala, mulasathi, बेटा, बेटे, पुत्र, मुलगा, मुलाला, मुलासाठी, மகன்*, மகனு*, కొడుకు*, కుమారు*, అబ్బాయి*, ಮಗ, ಮಗನ*, ಮಗನಿ*, മകൻ*, മകന*, ছেলে*, পুত্র*, દીકરો, દીકરા*, પુત્ર, પુત્રને, ਪੁੱਤਰ*, ਬੇਟਾ, ਬੇਟੇ, ਮੁੰਡਾ, ਮੁੰਡੇ"),
    ("female", None, "daughter, beti, mulgi, mulila, mulisathi, बेटी*, पुत्री, मुलगी, मुलीला, मुलीसाठी, மகள்*, மகளு*, కూతురు*, కూతురి*, కుమార్తె*, అమ్మాయి*, ಮಗಳು, ಮಗಳಿ*, ಮಗಳ*, മകൾ*, മകള*, মেয়ে*, কন্যা*, દીકરી*, પુત્રી*, ਧੀ, ਬੇਟੀ, ਕੁੜੀ"),
    ("male", None, "brother, bhai, bhau, भाई, भाऊ, भावाला, சகோதரன்*, சகோதரரு*, தம்பி*, அண்ண*, తమ్ముడు*, అన్న*, సోదరు*, ತಮ್ಮ, ತಮ್ಮನ*, ಅಣ್ಣ*, ಸಹೋದರ, ಸಹೋದರನ*, സഹോദരൻ*, സഹോദരന*, ভাই*, ભાઈ*, ਭਰਾ"),
    ("female", None, "sister, behan, behen, bahan, bahin, बहन*, बहीण, बहिणी*, சகோதரி*, தங்கை*, அக்கா*, చెల్లెలు*, చెల్లి*, అక్క*, సోదరి*, ತಂಗಿ*, ಅಕ್ಕ*, ಸಹೋದರಿ*, സഹോദരി*, বোন*, બહેન*, ਭੈਣ"),
    (None, "child", "child, kid, baby, baccha, bachcha, bachche, बच्चा, बच्चे, बच्ची, குழந்தை*, బిడ్డ*, ಮಗು*, കുഞ്ഞ്*, সন্তান*, বাচ্চা*, બાળક*, ਬੱਚਾ, ਬੱਚੇ"),
]
# Forms of address that can only mean one's own relative, so a clause may start with them without "my"
ADDRESSED = [
    ("male", None, "papa, pitaji, dad, father, पापा, पिताजी, वडिलांना, அப்பா*, నాన్న*, ಅಪ್ಪ*, അച്ഛ*, বাবা*, પપ્પા*, પિતાજી*, ਪਿਤਾ ਜੀ"),
    ("female", None, "mummy, mom, mother, maa, mataji, माँ, मम्मी, माताजी, आईला, அம்மா*, అమ్మ*, ಅಮ್ಮ*, അമ്മ*, মা, মায়ের, મમ્મી*, ਮਾਂ"),
    ("male", "senior", "grandfather, grandpa, dadaji, nanaji, दादाजी, नानाजी, आजोबा*, தாத்தா*, తాత*, দাদু*, દાદાજી*, ਦਾਦਾ ਜੀ"),
    ("female", "senior", "grandmother, grandma, dadiji, दादी*, नानी*, आजी*, பாட்டி*, అమ్మమ్మ*, ಅಜ್ಜಿ*, മുത്തശ്ശി*, ঠাকুমা*, દાદી*, ਦਾਦੀ*"),
]
CONJUNCTIONS = """and, but, because, so, aur, lekin, aani, ani, और, लेकिन, तथा, आणि, पण, மற்றும், ஆனால், మరియు, కానీ, ಮತ್ತು, ಆದರೆ, കൂടാതെ, പക്ഷേ, এবং, আর, কিন্তু, અને, ਅਤੇ, ਪਰ"""
NOT_AFTER = "nahi, nahin, nhi, naahi, नहीं, नही, नाही, இல்லை, அல்ல, కాదు, ಅಲ್ಲ, ಇಲ್ಲ, അല്ല, ഇല്ല, নই, নয়, না, નથી, ਨਹੀਂ"
DENIAL = "not, no, never, isn't, aren't, don't, nor, without, లేదు, లేను, కాను, " + NOT_AFTER

# ---- places ----
STATES = {
    "Andhra Pradesh": "andhra*, आंध्र*, ஆந்திர*, ఆంధ్ర*, ಆಂಧ್ರ*, ആന്ധ്ര*, অন্ধ্র*, આંધ્ર*, ਆਂਧਰਾ*",
    "Arunachal Pradesh": "arunachal*, अरुणाचल*, அருணாச்சல*, అరుణాచల్*, ಅರುಣಾಚಲ*, അരുണാചൽ*, অরুণাচল*, અરુણાચલ*, ਅਰੁਣਾਚਲ*",
    "Assam": "assam, asam, असम, आसाम*, அசாம்*, அஸ்ஸாம்*, అస్సాం*, ಅಸ್ಸಾಂ*, അസം, അസമിൽ*, অসম, অসমের, আসাম*, આસામ*, ਅਸਾਮ*",
    "Bihar": "bihar*, बिहार*, பீகார்*, பிகார்*, బీహార్*, బిహార్*, ಬಿಹಾರ*, ബീഹാർ*, ബിഹാർ*, বিহার*, બિહાર*, ਬਿਹਾਰ*",
    "Chhattisgarh": "chhattisgarh*, chattisgarh*, chhatisgarh*, chatisgarh*, छत्तीसग*, சத்தீஸ்கர்*, ఛత్తీస్‌గఢ్*, ಛತ್ತೀಸ್‌ಗಢ*, ಛತ್ತೀಸಗಢ*, ഛത്തീസ്ഗഡ്*, ഛത്തീസ്ഗഢ്*, ছত্তিশগড়*, છત્તીસગઢ*, ਛੱਤੀਸਗੜ੍ਹ*",
    "Goa": "goa, गोवा, गोव्या*, கோவா*, గోవా*, ಗೋವಾ*, ഗോവ*, গোয়া*, ગોવા*, ਗੋਆ*",
    "Gujarat": "gujarat, gujrat, gujarath, गुजरात, गुजरातम*, गुजराती*, குஜராத்*, గుజరాత్*, ಗುಜರಾತ್*, ಗುಜರಾತಿ*, ഗുജറാത്ത്*, ഗുജറാത്തി*, গুজরাট*, গুজরাত*, ગુજરાત*, ਗੁਜਰਾਤ*",
    "Haryana": "haryana*, hariyana*, हरियाणा*, हरयाणा*, ஹரியானா*, அரியானா*, హర్యానా*, ಹರಿಯಾಣ*, ഹരിയാന*, হরিয়ানা*, હરિયાણા*, ਹਰਿਆਣਾ*, ਹਰਿਆਣੇ*",
    "Himachal Pradesh": "himachal*, हिमाचल*, இமாச்சல*, ஹிமாச்சல*, హిమాచల్*, ಹಿಮಾಚಲ*, ഹിമാചൽ*, হিমাচল*, હિમાચલ*, ਹਿਮਾਚਲ*",
    "Jharkhand": "jharkhand*, झारखंड*, झारखण्ड*, ஜார்கண்ட்*, ஜார்க்கண்ட்*, జార్ఖండ్*, ಜಾರ್ಖಂಡ್*, ഝാർഖണ്ഡ്*, ജാർഖണ്ഡ്*, ঝাড়খণ্ড*, ઝારખંડ*, ਝਾਰਖੰਡ*",
    "Karnataka": "karnataka*, karnatak, कर्नाटक*, கர்நாடக*, కర్ణాటక*, కర్నాటక*, ಕರ್ನಾಟಕ*, കർണാടക*, കർണ്ണാടക*, কর্ণাটক*, કર્ણાટક*, ਕਰਨਾਟਕ*",
    "Kerala": "kerala*, keral, केरल*, केरळ*, கேரள*, కేరళ*, ಕೇರಳ*, കേരള*, কেরালা*, কেরল*, કેરળ*, ਕੇਰਲ*",
    "Madhya Pradesh": """madhya pradesh*, madhyapradesh*, मध्य प्रदेश*, मध्यप्रदेश*, மத்தியப் பிரதேச*, மத்திய பிரதேச*, மத்தியபிரதேச*, మధ్యప్రదేశ్*, మధ్య ప్రదేశ్*, ಮಧ್ಯಪ್ರದೇಶ*, ಮಧ್ಯ ಪ್ರದೇಶ*,
     മധ്യപ്രദേശ്*, മധ്യപ്രദേശി*, মধ্যপ্রদেশ*, মধ্য প্রদেশ*, મધ્ય પ્રદેશ*, મધ્યપ્રદેશ*, ਮੱਧ ਪ੍ਰਦੇਸ਼*""",
    "Maharashtra": "maharashtra*, maharastra*, महाराष्ट्र*, மகாராஷ்டிர*, மஹாராஷ்டிர*, మహారాష్ట్ర*, ಮಹಾರಾಷ್ಟ್ರ*, മഹാരാഷ്ട്ര*, মহারাষ্ট্র*, મહારાષ્ટ્ર*, ਮਹਾਰਾਸ਼ਟਰ*",
    "Manipur": "manipur*, मणिपुर*, மணிப்பூர்*, మణిపూర్*, ಮಣಿಪುರ*, മണിപ്പൂർ*, মণিপুর*, મણિપુર*, ਮਨੀਪੁਰ*, ਮਣੀਪੁਰ*",
    "Meghalaya": "meghalaya*, मेघालय*, மேகாலயா*, మేఘాలయ*, ಮೇಘಾಲಯ*, മേഘാലയ*, মেঘালয়*, મેઘાલય*, ਮੇਘਾਲਿਆ*",
    "Mizoram": "mizoram*, मिजोरम*, मिझोराम*, மிசோரம்*, మిజోరం*, ಮಿಜೋರಾಂ*, മിസോറാം*, মিজোরাম*, મિઝોરમ*, ਮਿਜ਼ੋਰਮ*",
    "Nagaland": "nagaland*, नागालैंड*, नागालँड*, நாகாலாந்து*, నాగాలాండ్*, ನಾಗಾಲ್ಯಾಂಡ್*, നാഗാലാൻഡ്*, নাগাল্যান্ড*, નાગાલેન્ડ*, ਨਾਗਾਲੈਂਡ*",
    "Odisha": "odisha*, orissa*, odissa*, ओडिशा*, ओड़िशा*, उड़ीसा*, ஒடிசா*, ஒரிசா*, ఒడిశా*, ఒడిషా*, ಒಡಿಶಾ*, ಒರಿಸ್ಸಾ*, ഒഡീഷ*, ഒറീസ*, ওড়িশা*, উড়িষ্যা*, ઓડિશા*, ઓરિસ્સા*, ਓਡੀਸ਼ਾ*, ਉੜੀਸਾ*",
    "Punjab": "punjab, panjab, पंजाब*, பஞ்சாப்*, పంజాబ్*, ಪಂಜಾಬ್*, പഞ്ചാബ്*, পাঞ্জাব*, પંજાબ*, ਪੰਜਾਬ",
    "Rajasthan": "rajasthan*, rajsthan*, राजस्थान*, ராஜஸ்தான்*, రాజస్థాన్*, ರಾಜಸ್ಥಾನ*, രാജസ്ഥാൻ*, রাজস্থান*, રાજસ્થાન*, ਰਾਜਸਥਾਨ*",
    "Sikkim": "sikkim*, सिक्किम*, சிக்கிம்*, సిక్కిం*, ಸಿಕ್ಕಿಂ*, സിക്കിം*, সিকিম*, સિક્કિમ*, ਸਿੱਕਮ*, ਸਿੱਕਿਮ*",
    "Tamil Nadu": """tamil nadu*, tamilnadu*, tamil naadu, tamizhnadu, तमिलनाडु*, तमिल नाडु*, तामिळनाडू*, तमिळनाडू*, தமிழ்நாடு*, தமிழ்நாட்டி*, தமிழ்நாட்டு*, தமிழ் நாடு*, தமிழகம்*, தமிழகத்*, తమిళనాడు*,
     ತಮಿಳುನಾಡು*, ತಮಿಳುನಾಡಿ*, തമിഴ്നാട്*, തമിഴ്നാട്ടി*, তামিলনাড়ু*, તમિલનાડુ*, ਤਾਮਿਲਨਾਡੂ*, ਤਮਿਲਨਾਡੂ*""",
    "Telangana": "telangana*, telengana*, तेलंगाना*, तेलंगणा*, தெலங்கானா*, தெலுங்கானா*, తెలంగాణ*, ತೆಲಂಗಾಣ*, തെലങ്കാന*, তেলেঙ্গানা*, তেলঙ্গানা*, તેલંગાણા*, ਤੇਲੰਗਾਨਾ*",
    "Tripura": "tripura*, त्रिपुरा*, திரிபுரா*, త్రిపుర*, ತ್ರಿಪುರಾ*, ത്രിപുര*, ত্রিপুরা*, ત્રિપુરા*, ਤ੍ਰਿਪੁਰਾ*",
    "Uttar Pradesh": """uttar pradesh*, uttarpradesh*, उत्तर प्रदेश*, उत्तरप्रदेश*, यूपी, உத்தரப் பிரதேச*, உத்தர பிரதேச*, உத்தரபிரதேச*, ఉత్తర ప్రదేశ్*, ఉత్తరప్రదేశ్*, ಉತ್ತರ ಪ್ರದೇಶ*, ಉತ್ತರಪ್ರದೇಶ*,
     ഉത്തർപ്രദേശ്*, ഉത്തർപ്രദേശി*, উত্তরপ্রদেশ*, উত্তর প্রদেশ*, ઉત્તર પ્રદેશ*, ઉત્તરપ્રદેશ*, ਉੱਤਰ ਪ੍ਰਦੇਸ਼*""",
    "Uttarakhand": "uttarakhand*, uttrakhand*, uttaranchal*, उत्तराखंड*, उत्तराखण्ड*, உத்தராகண்ட்*, உத்தரகாண்ட்*, ఉత్తరాఖండ్*, ಉತ್ತರಾಖಂಡ*, ഉത്തരാഖണ്ഡ്*, উত্তরাখণ্ড*, ઉત્તરાખંડ*, ਉੱਤਰਾਖੰਡ*",
    "West Bengal": "west bengal*, westbengal*, bengal, पश्चिम बंगाल*, बंगाल, மேற்கு வங்க*, పశ్చిమ బెంగాల్*, ಪಶ್ಚಿಮ ಬಂಗಾಳ*, പശ്ചിമ ബംഗാൾ*, പശ്ചിമബംഗാൾ*, পশ্চিমবঙ্গ*, পশ্চিম বঙ্গ*, પશ્ચિમ બંગાળ*, ਪੱਛਮੀ ਬੰਗਾਲ*",
    "Andaman and Nicobar": "andaman*, अंडमान*, अंदमान*, அந்தமான்*, అండమాన్*, ಅಂಡಮಾನ್*, ആൻഡമാൻ*, আন্দামান*, અંદામાન*, ਅੰਡੇਮਾਨ*",
    "Chandigarh": "chandigarh*, चंडीगढ़*, चंदीगड*, சண்டிகர்*, చండీగఢ్*, ಚಂಡೀಗಢ*, ചണ്ഡീഗഡ്*, চণ্ডীগড়*, ચંડીગઢ*, ਚੰਡੀਗੜ੍ਹ*",
    "Dadra and Nagar Haveli": "dadra*, nagar haveli, दादरा*, દાદરા*",
    "Daman and Diu": "daman, diu, दमन, दीव, દમણ*, દીવ",
    "Delhi": "delhi, new delhi, dilli, दिल्ली*, டெல்லி*, தில்லி*, ఢిల్లీ*, ದೆಹಲಿ*, ದಿಲ್ಲಿ*, ഡൽഹി*, দিল্লি*, দিল্লী*, દિલ્હી*, ਦਿੱਲੀ*",
    "Jammu and Kashmir": "jammu*, kashmir*, j&k, जम्मू*, कश्मीर*, काश्मीर*, ஜம்மு*, காஷ்மீர்*, జమ్మూ*, కాశ్మీర్*, కశ్మీర్*, ಜಮ್ಮು*, ಕಾಶ್ಮೀರ*, ജമ്മു*, കശ്മീർ*, জম্মু*, কাশ্মীর*, જમ્મુ*, કાશ્મીર*, ਜੰਮੂ*, ਕਸ਼ਮੀਰ*",
    "Ladakh": "ladakh*, लद्दाख*, लडाख*, லடாக்*, లడఖ్*, ಲಡಾಖ್*, ലഡാക്ക്*, লাদাখ*, લદ્દાખ*, ਲੱਦਾਖ*",
    "Lakshadweep": "lakshadweep*, लक्षद्वीप*, லட்சத்தீவு*, లక్షద్వీప్*, ಲಕ್ಷದ್ವೀಪ*, ലക്ഷദ്വീപ്*, লাক্ষাদ্বীপ*, લક્ષદ્વીપ*, ਲਕਸ਼ਦੀਪ*",
    "Puducherry": "puducherry*, pondicherry*, पुडुचेरी*, पांडिचेरी*, पुदुचेरी*, புதுச்சேரி*, பாண்டிச்சேரி*, పుదుచ్చేరి*, ಪುದುಚೇರಿ*, പുതുച്ചേരി*, পুদুচেরি*, પુડુચેરી*, ਪੁਡੂਚੇਰੀ*",
}
STATE_LETTERS = {"UP": "Uttar Pradesh", "MP": "Madhya Pradesh", "HP": "Himachal Pradesh", "AP": "Andhra Pradesh",
                 "TN": "Tamil Nadu", "WB": "West Bengal"}

# ---- numbers ----
YEARS = "year, years, yrs, yr, y/o, saal, sal, varsh*, साल, वर्ष*, बरस, வயது*, வயதா*, வயசு*, సంవత్సరా*, ఏళ్ల*, ఏళ్ళ*, ఏళ్లు, ವರ್ಷ*, വയസ്*, വയസാ*, বছর*, বৎসর*, વર્ષ*, ਸਾਲ*"
AGE_IS = "வயசு, aged, age, umar, umr, umra, vay, उम्र, आयु, वय, வயது, వయస్సు, వయసు, ವಯಸ್ಸು, പ്രായം, വയസ്സ്, বয়স, ઉંમર, ઉમર, ਉਮਰ"
INCOME = """kama leta, kama leti, kamate, मिळतात, कमा लेता, कमा लेती, income, earn, earns, earning, earnings, salary, kamai, kamata, kamati, aay, aamdani, amdani, vetan, utpanna, आय, आमदनी, कमाई, कमाता, कमाती, कमाते, वेतन, तनख्वाह, उत्पन्न, पगार, कमावतो,
 कमावते, வருமான*, சம்பள*, ఆదాయ*, జీత*, సంపాది*, ಆದಾಯ*, ಸಂಬಳ*, വരുമാന*, ശമ്പള*, আয়, বেতন, রোজগার, આવક, પગાર, કમાણી, ਆਮਦਨ*, ਤਨਖਾਹ*"""
LAKH = "lakh, lakhs, lac, lacs, लाख, லட்ச*, இலட்ச*, లక్ష*, ಲಕ್ಷ*, ലക്ഷ*, লাখ*, লক্ষ*, લાખ, ਲੱਖ"
THOUSAND = "thousand, k, hazar, hazaar, hajar, हजार, ஆயிர*, వేల*, ಸಾವಿರ*, ആയിര*, হাজার*, હજાર, ਹਜ਼ਾਰ"
SMALL_AMOUNTS = {"ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5, "dedh": 1.5, "dhai": 2.5, 
                 "एक": 1, "दो": 2, "दोन": 2, "तीन": 3,
                 "चार": 4, "पांच": 5, "पाच": 5, "डेढ": 1.5, "ढाई": 2.5, "दीड": 1.5, "अडीच": 2.5,
                 **{word: n for words in (          # one to twelve
                     "एक दो तीन चार पांच छह सात आठ नौ दस ग्यारह बारह", "एक दोन तीन चार पाच सहा सात आठ नऊ दहा अकरा बारा",
                     "ek do teen char paanch chhe saat aath nau das gyarah barah",
                     "ஒரு இரண்டு மூன்று நான்கு ஐந்து ஆறு ஏழு எட்டு ஒன்பது பத்து பதினொரு பன்னிரண்டு",
                     "ఒక రెండు మూడు నాలుగు ఐదు ఆరు ఏడు ఎనిమిది తొమ్మిది పది పదకొండు పన్నెండు",
                     "ಒಂದು ಎರಡು ಮೂರು ನಾಲ್ಕು ಐದು ಆರು ಏಳು ಎಂಟು ಒಂಬತ್ತು ಹತ್ತು ಹನ್ನೊಂದು ಹನ್ನೆರಡು",
                     "ഒരു രണ്ട് മൂന്ന് നാല് അഞ്ച് ആറ് ഏഴ് എട്ട് ഒമ്പത് പത്ത് പതിനൊന്ന് പന്ത്രണ്ട്",
                     "এক দুই তিন চার পাঁচ ছয় সাত আট নয় দশ এগারো বারো", "એક બે ત્રણ ચાર પાંચ છ સાત આઠ નવ દસ અગિયાર બાર",
                     "ਇੱਕ ਦੋ ਤਿੰਨ ਚਾਰ ਪੰਜ ਛੇ ਸੱਤ ਅੱਠ ਨੌਂ ਦਸ ਗਿਆਰਾਂ ਬਾਰਾਂ") for n, word in enumerate(words.split(), 1)}}
MONTHLY = "month, monthly, mahina, mahine, महीना, महीने, मासिक, महिना, महिन्या*, மாத*, నెల*, ತಿಂಗಳ*, മാസ*, মাসে, মাসিক, মাস, મહિને, મહિના*, માસિક, ਮਹੀਨਾ, ਮਹੀਨੇ"
PERCENT = "%, percent, per cent, pratishat, प्रतिशत, टक्के, சதவீத*, శాతం, ಶೇಕಡ*, ശതമാനം, শতাংশ, ટકા, ਫੀਸਦੀ"

# ---- greetings and names ----
GREETINGS = """hi, hii, hiii, hello, helo, hey, hlo, namaste, namaskar, namaskaram, vanakkam, sat sri akal, ram ram, salaam, salam, good morning, good afternoon, good evening, good night, how are you,
 how r u, whats up, kaise ho, kaise hain aap, thanks, thank you, dhanyavad, ok, okay, yes, no, test, testing, bye, sir, madam, ji, नमस्ते, नमस्कार, हेलो, हैलो, हॅलो, प्रणाम, राम राम, कैसे हो, कैसे हैं आप,
 धन्यवाद, जी, सर, வணக்கம், நன்றி, ஹலோ, నమస్తే, నమస్కారం, హలో, ధన్యవాదాలు, ನಮಸ್ಕಾರ, ನಮಸ್ತೆ, ಹಲೋ, ಧನ್ಯವಾದ*, നമസ്കാരം, നമസ്തേ, ഹലോ, നന്ദി, নমস্কার, হ্যালো, ধন্যবাদ, নমস্তে, નમસ્તે, નમસ્કાર, હેલો,
 કેમ છો, આભાર, ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਨਮਸਤੇ, ਨਮਸਕਾਰ, ਹੈਲੋ, ਧੰਨਵਾਦ"""
NAME_IS = """my name is, my name's, myself, i am called, i'm called, call me, name is, mera naam, mera nam, mera name, maza nav, mazhe nav, majhe nav, maze nav, majha nav, मेरा नाम, मेरा शुभ नाम, माझे नाव,
 माझं नाव, என் பெயர், எனது பெயர், என்னுடைய பெயர், నా పేరు, ನನ್ನ ಹೆಸರು, എന്റെ പേര്, എൻ്റെ പേര്, আমার নাম, મારું નામ, મારુ નામ, ਮੇਰਾ ਨਾਮ, ਮੇਰਾ ਨਾਂ"""
NAME_ENDS = "hai, he, aahe, ahe, है, आहे, ஆகும், ആണ്, છે, ਹੈ"
AFTER_NAME = """and, i, i'm, im, from, age, aged, hain, hoon, hu, aur, se, main, mai, mi, my, हैं, और, आणि, मैं, मी, मुझे, मला, நான், எனக்கு, నేను, నాకు, ನಾನು, ನನಗೆ, ഞാൻ, എനിക്ക്, আমি, আমার, এবং, અને,
 હું, મારે, મને, ਅਤੇ, ਮੈਂ, ਮੈਨੂੰ, """ + NAME_ENDS
