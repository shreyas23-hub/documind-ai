# DocuMind AI Phase 13 setup

1. Extract this ZIP.
2. Configure `backend/.env` using `backend/.env.example`. Keep all provider keys on the backend.
3. Obtain a BHASHINI inference key and set `BHASHINI_INFERENCE_API_KEY`.
4. Choose a BHASHINI service ID that supports the required language pair.
5. Backend: `cd backend`, `pip install -r requirements.txt`, `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
6. Frontend: `cd frontend`, `npm install`, `npm run dev`.
7. Sign in and open `http://localhost:3000/multilingual`.

On Android, these commands can be run in Termux if Python, Node.js and network access are available. Use the actual deployed backend URL in `NEXT_PUBLIC_API_BASE_URL` when frontend and backend are not on the same device.
