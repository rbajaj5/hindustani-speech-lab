"""Original elicitation drafts. These are not transcripts, translations approved by
speakers, sacred texts, or evidence that a given community uses a particular form.
Each tuple is (version 0, version 1). English alternatives are frozen before inference.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Pair:
    name: str
    english: tuple[str,str]
    hindi: tuple[str,str]
    urdu: tuple[str,str]
    dakhini_draft: tuple[str,str]

PAIRS=[
    Pair("arrival",("We should come at seven in the morning.","We should come at eight in the morning."),
         ("हमें सुबह सात बजे आना है।","हमें सुबह आठ बजे आना है।"),
         ("ہمیں صبح سات بجے آنا ہے۔","ہمیں صبح آٹھ بجے آنا ہے۔"),
         ("हमारे को सुब्बे सात बजे आना है।","हमारे को सुब्बे आठ बजे आना है।")),
    Pair("wait",("Stay here for now.","Don't stay here now."),
         ("अभी यहीं रुकिए।","अभी यहाँ मत रुकिए।"),
         ("ابھی یہیں رکئے۔","ابھی یہاں مت رکئے۔"),
         ("अभी इधरइच रुको।","अभी इधर नक्को रुको।")),
    Pair("where",("Where is the train station?","Where is the bus stop?"),
         ("रेलवे स्टेशन कहाँ है?","बस का स्टॉप कहाँ है?"),
         ("ریلوے اسٹیشن کہاں ہے؟","بس کا اسٹاپ کہاں ہے؟"),
         ("रेलवे स्टेशन किधर है?","बस स्टॉप किधर है?")),
    Pair("water",("Bring two glasses of water.","Bring two bottles of water."),
         ("दो गिलास पानी लाइए।","दो बोतल पानी लाइए।"),
         ("دو گلاس پانی لائیے۔","دو بوتل پانی لائیے۔"),
         ("दो गिलास पानी लेके आओ।","दो बोतल पानी लेके आओ।")),
]
# Explanatory speech ABOUT a ritual. No performance instructions or invented liturgy.
RITUAL=[
    ("quote",("I am quoting the text, not instructing you.","I am instructing you, not quoting the text."),
     ("मैं पाठ का उद्धरण दे रहा हूँ, आपको निर्देश नहीं दे रहा।","मैं आपको निर्देश दे रहा हूँ, पाठ का उद्धरण नहीं दे रहा।")),
    ("sequence",("First I'll recite the mantra and then explain its meaning in Hindi.",
                 "First I'll explain its meaning in Hindi and then recite the mantra."),
     ("पहले मैं मंत्र पढ़ूँगा, फिर उसका अर्थ हिंदी में समझाऊँगा।","पहले मैं उसका अर्थ हिंदी में समझाऊँगा, फिर मंत्र पढ़ूँगा।")),
    ("audience",("The priest is speaking to the host.","The host is speaking to the priest."),
     ("पुरोहित यजमान से बात कर रहे हैं।","यजमान पुरोहित से बात कर रहे हैं।")),
    ("term",("Here I am explaining the meaning of the word offering.","Here I am describing when the offering is made."),
     ("यहाँ मैं आहुति शब्द का अर्थ समझा रहा हूँ।","यहाँ मैं बता रहा हूँ कि आहुति कब दी जाती है।")),
    ("count",("The mantra was recited twice.","The mantra was recited three times."),
     ("मंत्र का पाठ दो बार हुआ।","मंत्र का पाठ तीन बार हुआ।")),
    ("scope",("This is a custom in our family alone.","This is a custom in every family."),
     ("यह केवल हमारे परिवार की परंपरा है।","यह हर परिवार की परंपरा है।")),
    ("question",("Has the explanation of the mantra ended?","The explanation of the mantra has ended."),
     ("क्या मंत्र की व्याख्या समाप्त हो गई है?","मंत्र की व्याख्या समाप्त हो गई है।")),
    ("interpretation",("This is one possible explanation.","This is the only possible explanation."),
     ("यह एक संभावित व्याख्या है।","यही एकमात्र संभावित व्याख्या है।")),
]


def cases():
    for track in ("hindi","urdu","dakhini_draft"):
        for item in PAIRS:
            yield track,item.name,item.english,getattr(item,track)
    for name,english,source in RITUAL:
        yield "ritual_hindi",name,english,source
