# Phase 14 status

Added an authenticated voice-question API and a `/voice-assistant` page. Speech recognition and speech synthesis run in the browser using Web Speech API interfaces. The recognized transcript is editable and must be explicitly submitted. The backend reuses the existing verified legal-source retrieval and grounded-answer pipeline.

No raw audio recording endpoint or audio storage was added. Browser speech recognition may nevertheless transmit audio to the browser vendor's recognition service; this depends on the browser implementation. The consent notice explains this limitation.

Automated checks available: `backend/tests/test_voice_assistant.py`. Live database, Supabase JWT, AI provider, browser compatibility, microphone permissions and Android testing remain outstanding. Not production-ready.
