# DocuMind AI Phase 14: Voice-Based Legal Assistant

## What is included
- Browser microphone speech-to-text through the Web Speech API when supported.
- Manual transcript editing before submission.
- Authenticated backend endpoint reusing the verified-source legal assistant retrieval and answer generation pipeline.
- Browser text-to-speech playback of the returned answer.
- Language options for English and selected Indian languages.
- Consent notice explaining that browser speech recognition may use a remote service and that submitted transcripts may be sent to the configured AI provider.
- No raw microphone audio is uploaded to the DocuMind backend by this feature.

## Setup
1. Configure `backend/.env` using `backend/.env.example`.
2. Install backend dependencies: `cd backend && pip install -r requirements.txt`.
3. Start backend: `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
4. In another terminal, configure `frontend/.env.local` with `NEXT_PUBLIC_API_BASE_URL` and Supabase public settings.
5. Start frontend: `cd frontend && npm install && npm run dev`.
6. Sign in and open `/voice-assistant`.

## Android / Termux
Use a current Chrome-based browser, grant microphone permission, and serve the app over HTTPS or localhost. Browser speech recognition support varies. If the microphone feature is unavailable, type the question into the transcript field. The frontend does not silently upload recorded audio files.

## API
- `GET /api/v1/voice-assistant/languages`
- `POST /api/v1/voice-assistant/ask` (Bearer authentication required)

Example request:
```json
{
  "transcript": "What legal steps can I take if someone does not return my deposit?",
  "language_code": "en"
}
```

## Privacy and legal limitations
- Some browsers send audio to a remote speech-recognition provider. The app cannot guarantee on-device recognition across browsers.
- The transcript is sent to the DocuMind backend. If AI generation is configured, retrieved source excerpts and the question may be sent to that AI provider.
- Do not submit confidential client files, personal identifiers or privileged communications in this prototype.
- Speech-to-text may misrecognize names, dates, numbers and legal references. Users must review the transcript before submission.
- Speech synthesis uses device/browser voices; availability and pronunciation vary.
- The response is general legal information, not legal advice. Only verified legal corpus records are eligible as legal sources; an empty corpus produces a no-source response rather than invented law.
- No certified translation, legal outcome prediction or advocate-client relationship is provided.

## Verification status
The Phase 14 test file covers language validation and request constraints. This archive has not been tested against a live Supabase project, PostgreSQL database, AI provider, browser microphone, or Android device. Run `pytest` in the backend and `npm run build` in the frontend before deployment.
