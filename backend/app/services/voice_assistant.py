from __future__ import annotations

VOICE_LANGUAGES = {
    "en": {"name": "English", "recognition": "en-IN", "speech": "en-IN", "answer": "English"},
    "hi": {"name": "Hindi", "recognition": "hi-IN", "speech": "hi-IN", "answer": "Hindi"},
    "kn": {"name": "Kannada", "recognition": "kn-IN", "speech": "kn-IN", "answer": "Kannada"},
    "ta": {"name": "Tamil", "recognition": "ta-IN", "speech": "ta-IN", "answer": "Tamil"},
    "te": {"name": "Telugu", "recognition": "te-IN", "speech": "te-IN", "answer": "Telugu"},
    "ml": {"name": "Malayalam", "recognition": "ml-IN", "speech": "ml-IN", "answer": "Malayalam"},
    "mr": {"name": "Marathi", "recognition": "mr-IN", "speech": "mr-IN", "answer": "Marathi"},
    "bn": {"name": "Bengali", "recognition": "bn-IN", "speech": "bn-IN", "answer": "Bengali"},
    "gu": {"name": "Gujarati", "recognition": "gu-IN", "speech": "gu-IN", "answer": "Gujarati"},
    "pa": {"name": "Punjabi", "recognition": "pa-IN", "speech": "pa-IN", "answer": "Punjabi"},
    "ur": {"name": "Urdu", "recognition": "ur-IN", "speech": "ur-IN", "answer": "Urdu"},
    "or": {"name": "Odia", "recognition": "or-IN", "speech": "or-IN", "answer": "Odia"},
    "as": {"name": "Assamese", "recognition": "as-IN", "speech": "as-IN", "answer": "Assamese"},
}


def validate_voice_request(transcript: str, language_code: str) -> str:
    if not transcript or not transcript.strip():
        raise ValueError("A question transcript is required")
    if len(transcript) > 3000:
        raise ValueError("Transcript exceeds the 3,000-character limit")
    if language_code not in VOICE_LANGUAGES:
        raise ValueError("Voice mode currently supports English and selected Indian languages only")
    return VOICE_LANGUAGES[language_code]["answer"]
