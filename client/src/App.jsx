import { useRef, useState } from 'react';

const starters = ['Summarize this document', 'What are the main points?', 'Create 5 practice questions'];
const API_BASE = import.meta.env.VITE_API_BASE || '';

function Icon({ name, size = 20 }) {
  const paths = {
    file: <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h6"/></>,
    upload: <><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m17 8-5-5-5 5M12 3v12"/></>,
    spark: <><path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3Z"/><path d="m19 14 1 2.5 2.5 1-2.5 1L19 21l-1-2.5-2.5-1 2.5-1L19 14Z"/></>,
    send: <><path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/></>,
    plus: <><path d="M12 5v14M5 12h14"/></>,
    book: <><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2Z"/></>,
    shield: <><path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z"/><path d="m9 12 2 2 4-4"/></>,
    menu: <><path d="M4 6h16M4 12h16M4 18h16"/></>,
    close: <><path d="m18 6-12 12M6 6l12 12"/></>
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}

export default function App() {
  const [file, setFile] = useState(null);
  const [documentInfo, setDocumentInfo] = useState(null);
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState([]);
  const [mobileMenu, setMobileMenu] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState('');
  const fileInput = useRef(null);

  async function chooseFile(event) {
    const selected = event.target.files?.[0];
    event.target.value = '';
    if (!selected) return;
    if (selected.type !== 'application/pdf' && !selected.name.toLowerCase().endsWith('.pdf')) {
      setError('Please choose a PDF document.');
      return;
    }
    if (selected.size > 20 * 1024 * 1024) {
      setError('PDF is too large. Maximum file size is 20 MB.');
      return;
    }
    setUploading(true);
    setError('');
    setFile(selected);
    setDocumentInfo(null);
    setMessages([]);
    const form = new FormData();
    form.append('file', selected);
    try {
      const response = await fetch(`${API_BASE}/api/upload`, { method: 'POST', body: form });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Could not process this PDF.');
      setDocumentInfo(result.document);
    } catch (err) {
      setError(err.message || 'Cannot reach the DocuMind server. Is the backend running?');
      setFile(null);
    } finally {
      setUploading(false);
    }
  }

  async function sendQuestion(text = question) {
    const clean = text.trim();
    if (!clean || asking) return;
    if (!documentInfo) {
      setError('Upload and process a PDF before asking a question.');
      setQuestion('');
      return;
    }
    setError('');
    setMessages(prev => [...prev, { role: 'user', text: clean }]);
    setQuestion('');
    setAsking(true);
    try {
      const response = await fetch(`${API_BASE}/api/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ documentId: documentInfo.id, question: clean })
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Could not answer this question.');
      setMessages(prev => [...prev, { role: 'assistant', text: result.answer, sources: result.sources || [] }]);
    } catch (err) {
      setMessages(prev => [...prev, { role: 'assistant', text: err.message || 'The server could not answer. Please try again.', sources: [] }]);
    } finally {
      setAsking(false);
    }
  }

  function newConversation() {
    setMessages([]);
    setQuestion('');
    setError('');
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileMenu ? 'sidebar-open' : ''}`}>
        <div className="brand-row"><div className="brand-mark"><Icon name="book" size={22}/></div><div className="brand-name">DocuMind<span> AI</span></div><button className="icon-button mobile-close" onClick={() => setMobileMenu(false)} aria-label="Close menu"><Icon name="close"/></button></div>
        <button className="new-chat" onClick={newConversation}><Icon name="plus" size={18}/> New conversation</button>
        <div className="side-label">WORKSPACE</div><div className="side-item active"><Icon name="file" size={18}/> Document chat</div>
        <div className="side-label recent-label">YOUR DOCUMENT</div>
        {file ? <div className="document-mini"><Icon name="file" size={17}/><span>{file.name}</span></div> : <div className="empty-document">Your uploaded PDFs will appear here.</div>}
        <div className="sidebar-bottom"><div className="privacy-note"><Icon name="shield" size={18}/><div><strong>Private workspace</strong><small>Document stored in this server session.</small></div></div><div className="version">DOCUMIND AI <span>•</span> MVP</div></div>
      </aside>
      {mobileMenu && <button className="scrim" onClick={() => setMobileMenu(false)} aria-label="Close sidebar"/>}
      <main className="main-area">
        <header className="topbar"><button className="icon-button menu-button" onClick={() => setMobileMenu(true)} aria-label="Open menu"><Icon name="menu"/></button><div className="topbar-title">Document chat</div><div className="topbar-status"><span className="status-dot"/> {documentInfo ? 'Document ready' : 'AI workspace'}</div></header>
        <section className="content-area">
          {!file && messages.length === 0 ? (
            <div className="welcome-block"><div className="welcome-symbol"><Icon name="spark" size={28}/></div><div className="eyebrow">YOUR DOCUMENT AI ASSISTANT</div><h1>Understand your<br/><em>documents</em> faster.</h1><p className="welcome-copy">Upload a PDF, ask a question, and find the answer with clear source references. No more searching page by page.</p><button className="upload-primary" onClick={() => fileInput.current?.click()}><Icon name="upload" size={19}/> Upload a PDF <span>PDF</span></button><div className="upload-hint">PDF files only · Maximum 20 MB · Text-based PDFs</div><div className="suggestion-wrap"><div className="suggestion-heading">WHAT YOU CAN ASK</div><div className="suggestion-grid">{starters.map((item, i) => <button className="suggestion-card" key={item} onClick={() => { setQuestion(item); fileInput.current?.click(); }}><span className="suggestion-number">0{i + 1}</span><span>{item}</span><span className="card-arrow">↗</span></button>)}</div></div></div>
          ) : (
            <div className="chat-panel">
              <div className="document-banner"><div className="pdf-icon"><Icon name="file" size={22}/></div><div className="file-details"><strong>{file?.name || 'Document'}</strong><small>{uploading ? 'Extracting text from PDF…' : documentInfo ? `${documentInfo.pageCount} pages · ${(documentInfo.size / 1024 / 1024).toFixed(2)} MB · Ready to ask` : 'Processing document'}</small></div><button className="change-file" onClick={() => fileInput.current?.click()}>Change PDF</button></div>
              {messages.length === 0 ? <div className="chat-empty"><div className="welcome-symbol small"><Icon name="spark" size={22}/></div><h2>{uploading ? 'Reading your document…' : documentInfo ? 'What would you like to know?' : 'Preparing document'}</h2><p>{documentInfo ? 'Ask a question based on the uploaded PDF.' : 'Please wait while the PDF text is extracted.'}</p><div className="quick-prompts">{starters.map(s => <button key={s} disabled={!documentInfo || uploading} onClick={() => sendQuestion(s)}>{s}</button>)}</div></div> : <div className="messages">{messages.map((m, i) => <div className={`message ${m.role}`} key={i}><div className="message-avatar">{m.role === 'user' ? 'You' : <Icon name="spark" size={16}/>}</div><div className="message-body"><div className="message-role">{m.role === 'user' ? 'You' : 'DocuMind AI'}</div><p>{m.text}</p>{m.sources?.length > 0 && <div className="source-list"><div className="source-heading">SOURCES FROM YOUR PDF</div>{m.sources.map(source => <div className="source-card" key={source.page}><strong>Page {source.page}</strong><span>{source.excerpt}{source.excerpt.length >= 360 ? '…' : ''}</span></div>)}</div>}</div></div>)}{asking && <div className="message assistant"><div className="message-avatar"><Icon name="spark" size={16}/></div><div className="message-body"><div className="message-role">DocuMind AI</div><p className="typing">Searching your document and preparing an answer…</p></div></div>}</div>}
            </div>
          )}
        </section>
        <div className="composer-area"><form className="composer" onSubmit={e => { e.preventDefault(); sendQuestion(); }}><input value={question} onChange={e => setQuestion(e.target.value)} placeholder={documentInfo ? 'Ask anything about your PDF...' : 'Upload and process a PDF to ask questions'} aria-label="Ask a question" disabled={!documentInfo || uploading}/><button className="send-button" type="submit" aria-label="Send question" disabled={!question.trim() || !documentInfo || uploading || asking}><Icon name="send" size={18}/></button></form>{error && <div className="error-message" role="alert">{error}</div>}<div className="composer-foot"><span><Icon name="shield" size={13}/> AI answers may need verification. Check the cited page.</span><span>DOCUMIND AI</span></div></div>
      </main>
      <input ref={fileInput} className="hidden-input" type="file" accept="application/pdf,.pdf" onChange={chooseFile}/>
    </div>
  );
}
