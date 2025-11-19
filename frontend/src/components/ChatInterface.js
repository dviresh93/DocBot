import React, { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeHighlight from 'rehype-highlight';
import 'highlight.js/styles/github-dark.css';

function ChatInterface({ apiUrl, documentId }) {
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSendMessage = async () => {
    if (!inputValue.trim() || loading) return;

    const userMessage = {
      type: 'user',
      content: inputValue,
      timestamp: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    const currentQuery = inputValue;
    setInputValue('');
    setLoading(true);

    try {
      // Prepare conversation history (last 5 exchanges = 10 messages)
      const conversationHistory = messages.slice(-10).map(msg => ({
        role: msg.type === 'user' ? 'user' : 'assistant',
        content: msg.content
      }));

      const response = await axios.post(`${apiUrl}/chat/query`, {
        query: currentQuery,
        conversation_history: conversationHistory.length > 0 ? conversationHistory : undefined,
      });

      console.log('Chat response:', response.data);

      const assistantMessage = {
        type: 'assistant',
        content: response.data.answer,
        evaluation: response.data.evaluation,
        retrievedChunks: response.data.retrieved_chunks,
        timestamp: response.data.timestamp,
        attempts: response.data.attempts,
        improved: response.data.improved,
        clarifyingQuestions: response.data.clarifying_questions,
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Chat error:', error);

      const errorMessage = {
        type: 'assistant',
        content: `Error: ${error.response?.data?.detail || 'Failed to get response'}`,
        error: true,
        timestamp: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  return (
    <div className="chat-interface">
      <h2>Ask Questions</h2>

      <div className="chat-messages">
        {messages.length === 0 && (
          <div style={{ textAlign: 'center', color: '#999', marginTop: '2rem' }}>
            Start by asking a question about your document!
          </div>
        )}

        {messages.map((message, index) => (
          <div key={index} className={`message ${message.type}`}>
            <div className="message-label">
              {message.type === 'user' ? 'You' : 'DocBot AI'}
            </div>
            <div className="message-content">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                rehypePlugins={[rehypeHighlight]}
              >
                {message.content}
              </ReactMarkdown>
            </div>

            {message.clarifyingQuestions && message.clarifyingQuestions.length > 0 && (
              <div
                style={{
                  marginTop: '1rem',
                  padding: '1rem',
                  backgroundColor: '#fff3cd',
                  border: '2px solid #ffc107',
                  borderRadius: '8px',
                }}
              >
                <div
                  style={{
                    fontWeight: 'bold',
                    color: '#856404',
                    marginBottom: '0.5rem',
                    fontSize: '0.95rem',
                  }}
                >
                  💡 To help you better, could you clarify:
                </div>
                <ul style={{ margin: '0.5rem 0 0 1.5rem', color: '#856404' }}>
                  {message.clarifyingQuestions.map((question, i) => (
                    <li key={i} style={{ marginBottom: '0.25rem' }}>
                      {question}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {message.evaluation && (
              <div style={{ marginTop: '1rem' }}>
                <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap' }}>
                  <div
                    className={`evaluation-badge ${
                      message.evaluation.passed ? 'passed' : 'failed'
                    }`}
                  >
                    {message.evaluation.passed ? '✓ Passed' : '✗ Failed'} Evaluation
                  </div>
                  {message.improved && (
                    <div
                      style={{
                        display: 'inline-block',
                        padding: '0.25rem 0.75rem',
                        borderRadius: '12px',
                        fontSize: '0.85rem',
                        fontWeight: 'bold',
                        backgroundColor: '#d1ecf1',
                        color: '#0c5460',
                      }}
                    >
                      ✨ Improved (Attempt {message.attempts})
                    </div>
                  )}
                  {!message.improved && message.attempts > 1 && (
                    <div
                      style={{
                        display: 'inline-block',
                        padding: '0.25rem 0.75rem',
                        borderRadius: '12px',
                        fontSize: '0.85rem',
                        color: '#666',
                        backgroundColor: '#f0f0f0',
                      }}
                    >
                      Attempts: {message.attempts}
                    </div>
                  )}
                </div>
                <div className="evaluation-score">
                  Score: {(message.evaluation.score * 100).toFixed(0)}% |{' '}
                  {message.evaluation.reasoning}
                </div>
                {message.evaluation.suggestions &&
                  message.evaluation.suggestions.length > 0 && (
                    <div style={{ fontSize: '0.85rem', marginTop: '0.5rem', color: '#666' }}>
                      <strong>Suggestions:</strong>
                      <ul style={{ marginLeft: '1.5rem', marginTop: '0.25rem' }}>
                        {message.evaluation.suggestions.map((suggestion, i) => (
                          <li key={i}>{suggestion}</li>
                        ))}
                      </ul>
                    </div>
                  )}
              </div>
            )}

            {message.retrievedChunks && message.retrievedChunks.length > 0 && (
              <details style={{ marginTop: '1rem', fontSize: '0.85rem' }}>
                <summary style={{ cursor: 'pointer', color: '#667eea' }}>
                  View {message.retrievedChunks.length} retrieved chunks
                </summary>
                <div style={{ marginTop: '0.5rem', maxHeight: '200px', overflow: 'auto' }}>
                  {message.retrievedChunks.map((chunk, i) => (
                    <div
                      key={i}
                      style={{
                        padding: '0.5rem',
                        margin: '0.5rem 0',
                        backgroundColor: '#f5f5f5',
                        borderRadius: '4px',
                        fontSize: '0.8rem',
                      }}
                    >
                      <div style={{ fontWeight: 'bold', color: '#764ba2' }}>
                        Chunk {i + 1} (Score:{' '}
                        {(chunk.relevance_score * 100).toFixed(0)}%)
                      </div>
                      <div className="chunk-content">
                        <ReactMarkdown
                          remarkPlugins={[remarkGfm]}
                          rehypePlugins={[rehypeHighlight]}
                        >
                          {chunk.content.substring(0, 300)}...
                        </ReactMarkdown>
                      </div>
                    </div>
                  ))}
                </div>
              </details>
            )}
          </div>
        ))}

        {loading && <div className="loading">Thinking...</div>}

        <div ref={messagesEndRef} />
      </div>

      <div className="chat-input-area">
        <input
          type="text"
          className="chat-input"
          placeholder="Ask a question about your document..."
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={loading}
        />
        <button
          className="send-button"
          onClick={handleSendMessage}
          disabled={!inputValue.trim() || loading}
        >
          {loading ? 'Sending...' : 'Send'}
        </button>
      </div>
    </div>
  );
}

export default ChatInterface;
