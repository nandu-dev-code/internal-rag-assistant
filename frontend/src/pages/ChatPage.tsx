import React, { useState, useEffect, useRef } from 'react';
import { api } from '../api/client';
import type { Message, Citation } from '../types';
import { Send, ThumbsUp, ThumbsDown, BookOpen, AlertTriangle, ShieldCheck, ChevronRight } from 'lucide-react';


export const ChatPage: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null);
  const [feedbackSuccess, setFeedbackSuccess] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const handleSend = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!question.trim() || loading) return;

    const currentQ = question;
    setQuestion('');
    setLoading(true);

    // Optimistic user message
    const tempUserMsg: Message = {
      id: `temp-${Date.now()}`,
      role: 'user',
      content: currentQ,
      status: 'answered',
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      const res = await api.askQuestion(currentQ, activeConversationId);
      setActiveConversationId(res.conversation_id);
      const asstMsg: Message = {
        id: res.request_id,
        role: 'assistant',
        content: res.answer,
        status: res.status,
        created_at: new Date().toISOString(),
        citations: res.citations || [],
      };
      setMessages((prev) => [...prev, asstMsg]);
    } catch (err: any) {
      const errorMsg: Message = {
        id: `err-${Date.now()}`,
        role: 'assistant',
        content: `Service Notice: ${err.message || 'Unable to retrieve answer. Please try again.'}`,
        status: 'error',
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setLoading(false);
    }
  };

  const handleFeedback = async (messageId: string, rating: 'helpful' | 'incorrect') => {
    try {
      await api.submitFeedback(messageId, rating);
      setFeedbackSuccess(`Feedback recorded: ${rating}`);
      setTimeout(() => setFeedbackSuccess(null), 3000);
    } catch (err: any) {
      alert(`Feedback error: ${err.message}`);
    }
  };

  return (
    <div className="flex h-full">
      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col h-full bg-white border-r border-slate-200">
        {/* Header */}
        <header className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-slate-800">Company Knowledge Q&A</h2>
            <p className="text-xs text-slate-500">
              Answers are grounded strictly in approved corporate documents with verifiable citations.
            </p>
          </div>
          <div className="flex items-center gap-1 text-xs text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-full font-medium">
            <ShieldCheck className="h-3.5 w-3.5" />
            <span>Permission-Aware RAG</span>
          </div>
        </header>

        {/* Message Thread */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {messages.length === 0 && (
            <div className="h-full flex flex-col items-center justify-center text-center max-w-md mx-auto">
              <div className="p-3 bg-indigo-50 text-indigo-600 rounded-full mb-3">
                <BookOpen className="h-6 w-6" />
              </div>
              <h3 className="font-semibold text-slate-800">Ask questions about internal documents</h3>
              <p className="text-xs text-slate-500 mt-1 leading-relaxed">
                Retrieve policies, guidelines, and departmental information with citations linking to verified sections.
              </p>
              <div className="mt-4 flex flex-col gap-2 w-full text-xs">
                <button
                  onClick={() => setQuestion('What is the annual leave allowance for employees?')}
                  className="p-2 border border-slate-200 rounded text-left hover:bg-slate-50 transition"
                >
                  "What is the annual leave allowance for employees?"
                </button>
                <button
                  onClick={() => setQuestion('What are the expense reimbursement deadlines?')}
                  className="p-2 border border-slate-200 rounded text-left hover:bg-slate-50 transition"
                >
                  "What are the expense reimbursement deadlines?"
                </button>
              </div>
            </div>
          )}

          {messages.map((m) => (
            <div
              key={m.id}
              className={`flex flex-col ${m.role === 'user' ? 'items-end' : 'items-start'}`}
            >
              <div
                className={`max-w-2xl rounded-xl p-4 text-sm leading-relaxed ${
                  m.role === 'user'
                    ? 'bg-indigo-600 text-white rounded-br-none'
                    : m.status === 'insufficient_evidence'
                    ? 'bg-amber-50 border border-amber-200 text-amber-900 rounded-bl-none'
                    : 'bg-slate-100 border border-slate-200 text-slate-900 rounded-bl-none'
                }`}
              >
                {m.status === 'insufficient_evidence' && (
                  <div className="flex items-center gap-1.5 font-semibold text-xs text-amber-800 mb-2">
                    <AlertTriangle className="h-3.5 w-3.5" />
                    <span>Insufficient Evidence</span>
                  </div>
                )}
                <div>{m.content}</div>

                {/* Citations badges */}
                {m.citations && m.citations.length > 0 && (
                  <div className="mt-3 pt-3 border-t border-slate-200 flex flex-wrap gap-2 items-center">
                    <span className="text-xs font-semibold text-slate-600">Sources:</span>
                    {m.citations.map((c, idx) => (
                      <button
                        key={idx}
                        onClick={() => setSelectedCitation(c)}
                        className="inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded bg-indigo-100 hover:bg-indigo-200 text-indigo-800 font-medium transition cursor-pointer"
                      >
                        <span>{c.title}</span>
                        <ChevronRight className="h-3 w-3" />
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {/* Feedback buttons */}
              {m.role === 'assistant' && (
                <div className="flex items-center gap-2 mt-1.5 text-xs text-slate-500">
                  <span>Helpful?</span>
                  <button
                    onClick={() => handleFeedback(m.id, 'helpful')}
                    className="p-1 hover:text-emerald-600 transition"
                    title="Helpful"
                  >
                    <ThumbsUp className="h-3.5 w-3.5" />
                  </button>
                  <button
                    onClick={() => handleFeedback(m.id, 'incorrect')}
                    className="p-1 hover:text-rose-600 transition"
                    title="Report issue"
                  >
                    <ThumbsDown className="h-3.5 w-3.5" />
                  </button>
                  {feedbackSuccess && <span className="text-[11px] text-emerald-600 font-medium">{feedbackSuccess}</span>}
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <div className="h-2 w-2 rounded-full bg-indigo-600 animate-pulse" />
              <span>Searching authorized documents & verifying evidence...</span>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input box */}
        <div className="p-4 border-t border-slate-200 bg-white">
          <form onSubmit={handleSend} className="flex gap-2">
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask a question about internal company documents..."
              className="flex-1 px-4 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              disabled={loading}
            />
            <button
              type="submit"
              disabled={loading || !question.trim()}
              className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg text-sm font-semibold flex items-center gap-2 transition"
            >
              <Send className="h-4 w-4" />
              <span>Send</span>
            </button>
          </form>
        </div>
      </div>

      {/* Right Drawer: Citation Inspector */}
      {selectedCitation && (
        <div className="w-80 bg-slate-50 p-6 flex flex-col justify-between border-l border-slate-200">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-200">
              <h3 className="text-sm font-bold text-slate-800">Source Citation Details</h3>
              <button
                onClick={() => setSelectedCitation(null)}
                className="text-xs text-slate-400 hover:text-slate-600 font-bold"
              >
                ✕
              </button>
            </div>

            <div className="mt-4 space-y-3 text-xs">
              <div>
                <span className="font-semibold text-slate-600 block">Document Title:</span>
                <span className="text-slate-900 font-medium">{selectedCitation.title}</span>
              </div>

              {selectedCitation.section_title && (
                <div>
                  <span className="font-semibold text-slate-600 block">Section / Page:</span>
                  <span className="text-slate-800">{selectedCitation.section_title} (Page {selectedCitation.page_number || 1})</span>
                </div>
              )}

              <div className="mt-4">
                <span className="font-semibold text-slate-600 block mb-1">Supporting Excerpt:</span>
                <div className="p-3 bg-white border border-slate-200 rounded-lg text-slate-700 leading-relaxed font-mono text-[11px]">
                  "{selectedCitation.supporting_text}"
                </div>
              </div>
            </div>
          </div>

          <div className="pt-4 border-t border-slate-200 text-[11px] text-slate-500">
            Citation verified against document version <span className="font-mono text-[10px]">{selectedCitation.document_version_id.slice(0, 8)}</span>
          </div>
        </div>
      )}
    </div>
  );
};
