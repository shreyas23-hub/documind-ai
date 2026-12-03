import express from 'express';
import cors from 'cors';
import dotenv from 'dotenv';
import multer from 'multer';
import { createRequire } from 'node:module';
import { randomUUID } from 'node:crypto';

dotenv.config();
const require = createRequire(import.meta.url);
const pdfParse = require('pdf-parse');
const app = express();
const PORT = Number(process.env.PORT || 3001);
const MAX_FILE_BYTES = 20 * 1024 * 1024;
const MAX_PAGES = 250;
const documents = new Map();

app.use(cors());
app.use(express.json({ limit: '1mb' }));
const upload = multer({
  storage: multer.memoryStorage(),
  limits: { fileSize: MAX_FILE_BYTES, files: 1 },
  fileFilter: (_req, file, callback) => {
    const isPdf = file.mimetype === 'application/pdf' || file.originalname.toLowerCase().endsWith('.pdf');
    callback(isPdf ? null : new Error('Please upload a PDF file.'), isPdf);
  }
});

function makeChunks(pages, maxChars = 1100, overlap = 180) {
  const chunks = [];
  for (const page of pages) {
    const text = page.text.replace(/\s+/g, ' ').trim();
    if (!text) continue;
    let start = 0;
    while (start < text.length) {
      const end = Math.min(start + maxChars, text.length);
      chunks.push({ page: page.page, text: text.slice(start, end) });
      if (end === text.length) break;
      start = Math.max(end - overlap, start + 1);
    }
  }
  return chunks;
}

function termsOf(value) {
  return value.toLowerCase().match(/[a-z0-9]{2,}/g) || [];
}

function retrieveChunks(question, chunks, limit = 5) {
  const queryTerms = [...new Set(termsOf(question))];
  if (!queryTerms.length) return chunks.slice(0, limit);
  const scored = chunks.map((chunk, index) => {
    const text = chunk.text.toLowerCase();
    let score = 0;
    for (const term of queryTerms) {
      const count = text.split(term).length - 1;
      if (count) score += Math.min(count, 4) * (term.length > 5 ? 1.5 : 1);
    }
    return { ...chunk, score, index };
  });
  const relevant = scored.filter(item => item.score > 0).sort((a, b) => b.score - a.score || a.index - b.index).slice(0, limit);
  return relevant.length ? relevant : chunks.slice(0, Math.min(3, limit));
}

app.get('/api/health', (_req, res) => {
  res.json({ ok: true, service: 'DocuMind AI API', apiKeyConfigured: Boolean(process.env.GEMINI_API_KEY) });
});

app.post('/api/upload', upload.single('file'), async (req, res, next) => {
  try {
    if (!req.file) return res.status(400).json({ error: 'Choose a PDF file to upload.' });
    let pageNumber = 0;
    const pages = [];
    const parsed = await pdfParse(req.file.buffer, {
      max: MAX_PAGES,
      pagerender: async pageData => {
        pageNumber += 1;
        const content = await pageData.getTextContent();
        const pageText = content.items.map(item => item.str || '').join(' ').replace(/\s+/g, ' ').trim();
        pages.push({ page: pageNumber, text: pageText });
        return pageText;
      }
    });
    if (!pages.length && parsed.text?.trim()) {
      const fallbackPages = parsed.text.split('\f').filter(Boolean);
      fallbackPages.forEach((text, index) => pages.push({ page: index + 1, text: text.trim() }));
    }
    const usefulPages = pages.filter(page => page.text.length > 0);
    if (!usefulPages.length) return res.status(422).json({ error: 'This PDF has no selectable text. Scanned PDFs need OCR, which is not included in this version.' });
    const id = randomUUID();
    const doc = {
      id,
      name: req.file.originalname,
      size: req.file.size,
      pageCount: pages.length || parsed.numpages || usefulPages.length,
      pages: usefulPages,
      chunks: makeChunks(usefulPages),
      createdAt: Date.now()
    };
    documents.set(id, doc);
    // Keep this prototype's in-memory store bounded.
    if (documents.size > 20) {
      const oldestId = [...documents.entries()].sort((a, b) => a[1].createdAt - b[1].createdAt)[0][0];
      documents.delete(oldestId);
    }
    res.json({ document: { id, name: doc.name, size: doc.size, pageCount: doc.pageCount, textPages: usefulPages.length } });
  } catch (error) {
    next(error);
  }
});

app.post('/api/ask', async (req, res, next) => {
  try {
    const { documentId, question } = req.body || {};
    if (!documentId || typeof question !== 'string' || !question.trim()) {
      return res.status(400).json({ error: 'A document and a question are required.' });
    }
    const doc = documents.get(documentId);
    if (!doc) return res.status(404).json({ error: 'Document session expired. Please upload the PDF again.' });
    if (!process.env.GEMINI_API_KEY || process.env.GEMINI_API_KEY === 'put_your_key_here') {
      return res.status(503).json({ error: 'Gemini API key is not configured. Add GEMINI_API_KEY to server/.env, then restart the server.' });
    }
    const selected = retrieveChunks(question, doc.chunks);
    const context = selected.map((chunk, index) => `[Source ${index + 1}, PDF page ${chunk.page}]\n${chunk.text}`).join('\n\n');
    const prompt = `You are DocuMind AI, a careful document question-answering assistant. Answer the user's question using ONLY the provided document excerpts. If the excerpts do not support the answer, clearly say: "I couldn't find that in the uploaded document." Do not invent facts or page numbers. Cite supporting pages in the answer as [Page N]. Keep the answer clear and concise.\n\nDOCUMENT EXCERPTS:\n${context}\n\nUSER QUESTION:\n${question.trim()}`;
    const model = process.env.GEMINI_MODEL || 'gemini-2.5-flash';
    const response = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(process.env.GEMINI_API_KEY)}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ contents: [{ role: 'user', parts: [{ text: prompt }] }], generationConfig: { temperature: 0.2, maxOutputTokens: 900 } })
    });
    const result = await response.json();
    if (!response.ok) {
      const message = result?.error?.message || `Gemini request failed (${response.status}).`;
      return res.status(response.status === 429 ? 429 : 502).json({ error: message });
    }
    const answer = result?.candidates?.[0]?.content?.parts?.map(part => part.text || '').join('').trim();
    if (!answer) return res.status(502).json({ error: 'The AI returned an empty response. Please try again.' });
    const sources = [...new Map(selected.map(chunk => [chunk.page, { page: chunk.page, excerpt: chunk.text.slice(0, 360) }])).values()];
    res.json({ answer, sources });
  } catch (error) {
    next(error);
  }
});

app.use((error, _req, res, _next) => {
  if (error instanceof multer.MulterError && error.code === 'LIMIT_FILE_SIZE') {
    return res.status(413).json({ error: 'PDF is too large. Maximum file size is 20 MB.' });
  }
  const status = error.status || 500;
  res.status(status).json({ error: error.message || 'Unexpected server error.' });
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`DocuMind API running at http://localhost:${PORT}`);
  console.log(`Gemini API key configured: ${Boolean(process.env.GEMINI_API_KEY)}`);
});
