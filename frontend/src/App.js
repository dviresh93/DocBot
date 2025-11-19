import React, { useState } from 'react';
import DocumentUpload from './components/DocumentUpload';
import ChatInterface from './components/ChatInterface';
import './App.css';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

function App() {
  const [documentUploaded, setDocumentUploaded] = useState(false);
  const [documentId, setDocumentId] = useState(null);

  const handleUploadSuccess = (docId) => {
    setDocumentId(docId);
    setDocumentUploaded(true);
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>BizGenie AI Chatbot</h1>
        <p>Document Q&A with RAG and LLM Evaluation</p>
      </header>

      <main className="App-main">
        <DocumentUpload
          apiUrl={API_URL}
          onUploadSuccess={handleUploadSuccess}
          documentUploaded={documentUploaded}
        />

        {documentUploaded && (
          <ChatInterface
            apiUrl={API_URL}
            documentId={documentId}
          />
        )}
      </main>

      <footer className="App-footer">
        <p>Powered by Claude AI | Built with FastAPI & React</p>
      </footer>
    </div>
  );
}

export default App;
