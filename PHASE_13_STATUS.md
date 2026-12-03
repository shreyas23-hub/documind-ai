# DocuMind AI Phase 13: Multilingual Legal Intelligence

## Delivered
- Authenticated translation API at `POST /api/v1/languages/translate`.
- Language catalogue for the 22 languages listed in the Eighth Schedule, plus English.
- Server-side BHASHINI Dhruva integration using a configurable service ID.
- Explicit user confirmation before sending text to an external provider.
- Input size validation and paragraph-aware chunking.
- Translation response is not persisted; original text remains with the client.
- Frontend page at `/multilingual`.

## Setup
1. Obtain approved BHASHINI developer credentials from https://bhashini-developer-portal.bhashini.co.in/docs/get-started.
2. Set `BHASHINI_INFERENCE_API_KEY` in the backend `.env` only.
3. Configure `BHASHINI_TRANSLATION_SERVICE_ID` to a model/service that supports the selected language pair. The example IndicTrans service ID is not guaranteed to support every scheduled language.
4. Start the backend and frontend using the root README instructions.
5. Sign in and open `/multilingual`.

## Safety and limitations
- Language catalogue presence does not mean the selected BHASHINI model supports that language pair. Provider errors are surfaced.
- No translation is certified, legally authoritative, or automatically substituted into the source legal record.
- Legal section numbers, citations, names, dates and technical terms can be mistranslated. Always compare the original.
- This phase translates pasted text only. It does not add OCR, speech input, document-wide translation, glossary enforcement, or translation memory.
- Text is sent to BHASHINI only after explicit confirmation. Review provider terms and privacy conditions before sending confidential legal material.
- No API key, live provider call, live DB, auth integration or production build was tested in this environment.
- Provider support and model availability change; verify each language pair in BHASHINI's current model catalogue.

## Tests
Unit tests cover the catalogue count, text chunk handling and language validation. Live provider tests are intentionally not run without credentials.
