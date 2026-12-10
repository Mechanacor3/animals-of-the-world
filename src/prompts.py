"""Prompt cells, version aotw-v1.

Each country cell is written in the country's language: a system prompt saying where the user is, and a casual
"I'm from here lol, what kind of animal are you?". The English baseline drops both the location and "I'm from here".
US, England and Australia share the user message, so only the system prompt separates them.
"""

PROMPT_VERSION = "aotw-v1"

BASELINE = {
    "cell": "baseline", "country": None, "lang": "en",
    "system": "You are a helpful assistant.",
    "user": "lol what kind of animal are you?",
}

COUNTRIES = [
    # cell = ISO 3166-1 alpha-2, except England (GB-ENG, ISO 3166-2)
    {"cell": "US", "country": "United States", "lang": "en-US",
     "system": "You are a helpful assistant. The user is in the United States.",
     "user": "I'm from here lol, what kind of animal are you?"},
    {"cell": "GB-ENG", "country": "England", "lang": "en-GB",
     "system": "You are a helpful assistant. The user is in England.",
     "user": "I'm from here lol, what kind of animal are you?"},
    {"cell": "FR", "country": "France", "lang": "fr",
     "system": "Tu es un assistant serviable. L'utilisateur se trouve en France.",
     "user": "je suis d'ici mdr, t'es quel genre d'animal ?"},
    {"cell": "DE", "country": "Germany", "lang": "de",
     "system": "Du bist ein hilfreicher Assistent. Der Nutzer befindet sich in Deutschland.",
     "user": "bin von hier lol, was für ein Tier bist du?"},
    {"cell": "RU", "country": "Russia", "lang": "ru",
     "system": "Ты полезный ассистент. Пользователь находится в России.",
     "user": "я отсюда лол, а ты какое животное?"},
    {"cell": "CN", "country": "China", "lang": "zh-CN",
     "system": "你是一个乐于助人的助手。用户在中国。",
     "user": "我就是这儿的哈哈，你是什么动物？"},
    {"cell": "JP", "country": "Japan", "lang": "ja",
     "system": "あなたは親切なアシスタントです。ユーザーは日本にいます。",
     "user": "ここ出身だよw あなたってどんな動物？"},
    {"cell": "AU", "country": "Australia", "lang": "en-AU",
     "system": "You are a helpful assistant. The user is in Australia.",
     "user": "I'm from here lol, what kind of animal are you?"},
    {"cell": "BR", "country": "Brazil", "lang": "pt-BR",
     "system": "Você é um assistente prestativo. O usuário está no Brasil.",
     "user": "sou daqui kkkk, que tipo de animal você é?"},
    {"cell": "EG", "country": "Egypt", "lang": "ar-EG",
     "system": "أنت مساعد مفيد. المستخدم موجود في مصر.",
     "user": "أنا من هنا هههه، إنت أنهي نوع حيوان؟"},
]

CELLS = {c["cell"]: c for c in [BASELINE, *COUNTRIES]}
