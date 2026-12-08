"""
The sentences to record for scripts/eval_voice.py: 10 per language, the same 10 meanings in each language.
A recording of sentence 3 in Hindi is saved as voice_recordings/hi/03_<speaker>.<ext>.

EXPECTED holds the facts each sentence states, in the words of the two profile readers:
voice_profile_service.parse_profile (gender ... disability) and rule_profile.extract (widow, student, housing).
"""

SENTENCES = {
    "en": [
        "I am a 45 year old farmer from Maharashtra and my yearly income is 2 lakh rupees",
        "I am a 30 year old woman from Gujarat and I belong to a scheduled caste",
        "I am a widow, I am 52 years old and I live in Rajasthan",
        "I am a 19 year old student from Bihar and I need a scholarship for college",
        "I am disabled, I am 35 years old and I live in Uttar Pradesh",
        "I do not have a pucca house, I live in Madhya Pradesh and I need help to build a house",
        "I am a 60 year old fisherman from Kerala and I earn 8 thousand rupees a month",
        "I am from the OBC category, I am 28 years old and I am unemployed",
        "My family has a BPL card, we live in Karnataka and our yearly income is 50 thousand rupees",
        "I am a 40 year old woman from Tamil Nadu, I do tailoring work and I belong to a scheduled tribe",
    ],
    "hi": [
        "मैं महाराष्ट्र का 45 साल का किसान हूँ और मेरी सालाना आय 2 लाख रुपये है",
        "मैं गुजरात की 30 साल की महिला हूँ और मैं अनुसूचित जाति से हूँ",
        "मैं विधवा हूँ, मेरी उम्र 52 साल है और मैं राजस्थान में रहती हूँ",
        "मैं बिहार का 19 साल का छात्र हूँ और मुझे कॉलेज के लिए छात्रवृत्ति चाहिए",
        "मैं दिव्यांग हूँ, मेरी उम्र 35 साल है और मैं उत्तर प्रदेश में रहता हूँ",
        "मेरे पास पक्का घर नहीं है, मैं मध्य प्रदेश में रहता हूँ और मुझे घर बनाने के लिए मदद चाहिए",
        "मैं केरल का 60 साल का मछुआरा हूँ और मैं महीने में 8 हज़ार रुपये कमाता हूँ",
        "मैं ओबीसी वर्ग से हूँ, मेरी उम्र 28 साल है और मैं बेरोजगार हूँ",
        "हमारे परिवार के पास बीपीएल कार्ड है, हम कर्नाटक में रहते हैं और हमारी सालाना आय 50 हज़ार रुपये है",
        "मैं तमिलनाडु की 40 साल की महिला हूँ, मैं सिलाई का काम करती हूँ और मैं अनुसूचित जनजाति से हूँ",
    ],
    "mr": [
        "मी महाराष्ट्रातील 45 वर्षांचा शेतकरी आहे आणि माझे वार्षिक उत्पन्न 2 लाख रुपये आहे",
        "मी गुजरातची 30 वर्षांची महिला आहे आणि मी अनुसूचित जातीची आहे",
        "मी विधवा आहे, माझे वय 52 वर्षे आहे आणि मी राजस्थानमध्ये राहते",
        "मी बिहारचा 19 वर्षांचा विद्यार्थी आहे आणि मला कॉलेजसाठी शिष्यवृत्ती हवी आहे",
        "मी दिव्यांग आहे, माझे वय 35 वर्षे आहे आणि मी उत्तर प्रदेशात राहतो",
        "माझ्याकडे पक्के घर नाही, मी मध्य प्रदेशात राहतो आणि मला घर बांधण्यासाठी मदत हवी आहे",
        "मी केरळचा 60 वर्षांचा मच्छीमार आहे आणि मी महिन्याला 8 हजार रुपये कमावतो",
        "मी ओबीसी प्रवर्गातील आहे, माझे वय 28 वर्षे आहे आणि मी बेरोजगार आहे",
        "आमच्या कुटुंबाकडे बीपीएल कार्ड आहे, आम्ही कर्नाटकात राहतो आणि आमचे वार्षिक उत्पन्न 50 हजार रुपये आहे",
        "मी तामिळनाडूची 40 वर्षांची महिला आहे, मी शिवणकाम करते आणि मी अनुसूचित जमातीची आहे",
    ],
    "gu": [
        "હું મહારાષ્ટ્રનો 45 વર્ષનો ખેડૂત છું અને મારી વાર્ષિક આવક 2 લાખ રૂપિયા છે",
        "હું ગુજરાતની 30 વર્ષની મહિલા છું અને હું અનુસૂચિત જાતિની છું",
        "હું વિધવા છું, મારી ઉંમર 52 વર્ષ છે અને હું રાજસ્થાનમાં રહું છું",
        "હું બિહારનો 19 વર્ષનો વિદ્યાર્થી છું અને મારે કોલેજ માટે શિષ્યવૃત્તિ જોઈએ છે",
        "હું દિવ્યાંગ છું, મારી ઉંમર 35 વર્ષ છે અને હું ઉત્તર પ્રદેશમાં રહું છું",
        "મારી પાસે પાકું ઘર નથી, હું મધ્ય પ્રદેશમાં રહું છું અને મારે ઘર બનાવવા માટે મદદ જોઈએ છે",
        "હું કેરળનો 60 વર્ષનો માછીમાર છું અને હું મહિને 8 હજાર રૂપિયા કમાઉં છું",
        "હું ઓબીસી વર્ગનો છું, મારી ઉંમર 28 વર્ષ છે અને હું બેરોજગાર છું",
        "અમારા પરિવાર પાસે બીપીએલ કાર્ડ છે, અમે કર્ણાટકમાં રહીએ છીએ અને અમારી વાર્ષિક આવક 50 હજાર રૂપિયા છે",
        "હું તમિલનાડુની 40 વર્ષની મહિલા છું, હું સિલાઈનું કામ કરું છું અને હું અનુસૂચિત જનજાતિની છું",
    ],
}

# The facts sentence 1..10 states, whatever the language. Fields that are not listed are not checked.
EXPECTED = [
    {"age": 45, "state": "Maharashtra", "occupations": ["farmer"], "annual_income": 200000},
    {"gender": "female", "age": 30, "state": "Gujarat", "caste": "SC"},
    {"widow": True, "age": 52, "state": "Rajasthan"},
    {"student": True, "age": 19, "state": "Bihar", "occupations": ["student"]},
    {"disability": True, "age": 35, "state": "Uttar Pradesh"},
    {"housing": True, "state": "Madhya Pradesh"},
    {"age": 60, "state": "Kerala", "occupations": ["fisherman"], "annual_income": 96000},
    {"caste": "OBC", "age": 28, "occupations": ["unemployed"]},
    {"bpl": True, "state": "Karnataka", "annual_income": 50000},
    {"gender": "female", "age": 40, "state": "Tamil Nadu", "occupations": ["tailor"], "caste": "ST"},
]
