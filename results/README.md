# Text pilot

Original prompts, not attributed speech. Each row is translated independently. The verifier compares the result with two prepared options. See [the raw scores](translations.json) for both entailment directions per option. A selection can be wrong even when the model is confident.

## Hindi

### Arrival

1. We should come at seven in the morning.
2. We should come at eight in the morning.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| हमें सुबह सात बजे आना है। | We are to come at seven in the morning. | 1 | 1 |
| हमें सुबह आठ बजे आना है। | We are to come at eight in the morning. | 2 | 2 |

### Wait

1. Stay here for now.
2. Don't stay here now.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| अभी यहीं रुकिए। | Stop here now. | 1 | 1 |
| अभी यहाँ मत रुकिए। | Do not stop here now. | 2 | 2 |

### Where

1. Where is the train station?
2. Where is the bus stop?

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| रेलवे स्टेशन कहाँ है? | Where is the railway station? | 1 | 1 |
| बस का स्टॉप कहाँ है? | Where is the bus stop? | 2 | 2 |

### Water

1. Bring two glasses of water.
2. Bring two bottles of water.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| दो गिलास पानी लाइए। | Bring two glasses of water. | 1 | 1 |
| दो बोतल पानी लाइए। | Bring two water bottles. | 2 | 2 |

## Urdu

### Arrival

1. We should come at seven in the morning.
2. We should come at eight in the morning.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| ہمیں صبح سات بجے آنا ہے۔ | We are to come at seven in the morning. | 1 | 1 |
| ہمیں صبح آٹھ بجے آنا ہے۔ | We need to arrive at eight in the morning. | 2 | 2 |

### Wait

1. Stay here for now.
2. Don't stay here now.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| ابھی یہیں رکئے۔ | Stay here yet. | 1 | 1 |
| ابھی یہاں مت رکئے۔ | Do not stay here yet. | 2 | 2 |

### Where

1. Where is the train station?
2. Where is the bus stop?

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| ریلوے اسٹیشن کہاں ہے؟ | Where is the railway station? | 1 | 1 |
| بس کا اسٹاپ کہاں ہے؟ | Where is the bus stop? | 2 | 2 |

### Water

1. Bring two glasses of water.
2. Bring two bottles of water.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| دو گلاس پانی لائیے۔ | Take two glasses of water. | 1 | 1 |
| دو بوتل پانی لائیے۔ | Take two bottles of water. | 2 | 2 |

## Dakhini Draft

### Arrival

1. We should come at seven in the morning.
2. We should come at eight in the morning.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| हमारे को सुब्बे सात बजे आना है। | We have to come at seven o'clock. | 1 | Abstain |
| हमारे को सुब्बे आठ बजे आना है। | We have to come at eight o'clock. | 2 | Abstain |

### Wait

1. Stay here for now.
2. Don't stay here now.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| अभी इधरइच रुको। | Wait here now. | 1 | 1 |
| अभी इधर नक्को रुको। | Stop here now. | 2 | 1 |

### Where

1. Where is the train station?
2. Where is the bus stop?

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| रेलवे स्टेशन किधर है? | Where is the railway station? | 1 | 1 |
| बस स्टॉप किधर है? | Where is the bus stop? | 2 | 2 |

### Water

1. Bring two glasses of water.
2. Bring two bottles of water.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| दो गिलास पानी लेके आओ। | Take two glasses of water. | 1 | 1 |
| दो बोतल पानी लेके आओ। | Take two bottles of water. | 2 | 2 |

## Ritual Hindi

### Quote

1. I am quoting the text, not instructing you.
2. I am instructing you, not quoting the text.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| मैं पाठ का उद्धरण दे रहा हूँ, आपको निर्देश नहीं दे रहा। | I am quoting the passage, not giving you instructions. | 1 | 1 |
| मैं आपको निर्देश दे रहा हूँ, पाठ का उद्धरण नहीं दे रहा। | I am giving you instructions, not quoting the text. | 2 | 2 |

### Sequence

1. First I'll recite the mantra and then explain its meaning in Hindi.
2. First I'll explain its meaning in Hindi and then recite the mantra.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| पहले मैं मंत्र पढ़ूँगा, फिर उसका अर्थ हिंदी में समझाऊँगा। | First I will read the mantra, then I will explain its meaning in Hindi. | 1 | 1 |
| पहले मैं उसका अर्थ हिंदी में समझाऊँगा, फिर मंत्र पढ़ूँगा। | First I will explain its meaning in Hindi, then I will recite the mantra. | 2 | 2 |

### Audience

1. The priest is speaking to the host.
2. The host is speaking to the priest.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| पुरोहित यजमान से बात कर रहे हैं। | The priest is talking to the yajaman. | 1 | Abstain |
| यजमान पुरोहित से बात कर रहे हैं। | The patron is talking to the priest. | 2 | 2 |

### Term

1. Here I am explaining the meaning of the word offering.
2. Here I am describing when the offering is made.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| यहाँ मैं आहुति शब्द का अर्थ समझा रहा हूँ। | Here I am understanding the meaning of the word "ahuti". | 1 | Abstain |
| यहाँ मैं बता रहा हूँ कि आहुति कब दी जाती है। | Here I am saying that when the offering is given. | 2 | 2 |

### Count

1. The mantra was recited twice.
2. The mantra was recited three times.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| मंत्र का पाठ दो बार हुआ। | The recitation of the mantra was done twice. | 1 | 1 |
| मंत्र का पाठ तीन बार हुआ। | The recitation of the mantra was done three times. | 2 | 2 |

### Scope

1. This is a custom in our family alone.
2. This is a custom in every family.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| यह केवल हमारे परिवार की परंपरा है। | This is merely our family tradition. | 1 | 1 |
| यह हर परिवार की परंपरा है। | This is a tradition of every family. | 2 | 2 |

### Question

1. Has the explanation of the mantra ended?
2. The explanation of the mantra has ended.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| क्या मंत्र की व्याख्या समाप्त हो गई है? | Has the explanation of the mantra been completed? | 1 | 1 |
| मंत्र की व्याख्या समाप्त हो गई है। | The explanation of the mantra is over. | 2 | 2 |

### Interpretation

1. This is one possible explanation.
2. This is the only possible explanation.

| Input | Qwen translation | Intended | Selected |
|---|---|---:|---:|
| यह एक संभावित व्याख्या है। | This is a possible interpretation. | 1 | 1 |
| यही एकमात्र संभावित व्याख्या है। | This is the only possible interpretation. | 2 | 2 |
