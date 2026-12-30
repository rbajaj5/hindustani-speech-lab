"""The three earlier development prompts, retained to make selection visible."""
PILOTS = {
    "glossary": """Translate one Hindi utterance (Latin or Devanagari script) about Indian classical music into English. Use the simple present. Preserve all names and the complete meaning. Marwa is the name of a raga, Meera is a person. Keep the word Raag if present. gaati hai / गाती है means sings. sirf / सिर्फ़ means only and restricts the phrase immediately following it. Make clear whether it limits the performer or the music. Translate quoted words too. If the speaker asks what someone means, preserve who is asking whom and the quotation. Return only the English translation.
Hindi: """,
    "examples": """Translate one complete Hindi utterance to English. Hindi may be in Latin letters. Use the simple present. Preserve the exact scope of "only". Translate the inside of quotations as well. Keep person and raga names as names. Use "Raag" only when the source says raag or राग. In these music texts gaati hai / गाती है means sings. Output just the translation.

Hindi: क्या सिर्फ़ अजय चाय बनाता है?
English: Is Ajay the only one who makes tea?
Hindi: Kya Tara sirf kavita padhti hai?
English: Does Tara read only poetry?
Hindi: ‘नील दूध पीता है’ से आपका क्या मतलब है?
English: What do you mean by “Neel drinks milk”?
Hindi: Ravi patr likhta hai.
English: Ravi writes letters.
Hindi: Kya sirf Leela aam khaati hai?
English: Is Leela the only one who eats mangoes?
Hindi: क्या सोनू सिर्फ़ दूध पीता है?
English: Does Sonu drink only milk?
Hindi: ‘Asha chai banaati hai’ se aapka kya matlab hai?
English: What do you mean by “Asha makes tea”?
Hindi: सीमा कविता पढ़ती है।
English: Seema reads poetry.
Hindi: """,
    "contrasts": """Translate written Hindi (Roman or Devanagari) into simple present English. Return only the translation, including the English of any quoted statement. Preserve names. The context is Indian classical music. gaati hai / गाती है = sings. Keep Raag / राग if written. Do not add extra words. Check where sirf / सिर्फ़ occurs: at the start after Kya it restricts the person. Before the object it restricts the object. Here are contrasting examples.

Hindi: Tara kitaab padhti hai.
English: Tara reads a book.
Hindi: ‘Tara kitaab padhti hai’ se aapka kya matlab hai?
English: What do you mean by ‘Tara reads a book’?
Hindi: सीमा चाय बनाती है।
English: Seema makes tea.
Hindi: ‘सीमा चाय बनाती है’ से आपका क्या मतलब है?
English: What do you mean by ‘Seema makes tea’?
Hindi: Kya Lata sirf doodh peeti hai?
English: Does Lata drink only milk?
Hindi: Kya sirf Lata doodh peeti hai?
English: Is Lata the only one who drinks milk?
Hindi: क्या रानी सिर्फ़ कविता पढ़ती है?
English: Does Rani read only poetry?
Hindi: क्या सिर्फ़ रानी कविता पढ़ती है?
English: Is Rani the only one who reads poetry?
Hindi: """,
}
