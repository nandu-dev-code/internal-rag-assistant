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
    <div className="flex h-full min-h-0 relative">
      {/* Main Chat Area */}
      <div className="flex-1 min-w-0 flex flex-col h-full bg-white lg:border-r border-slate-200">
        {/* Header */}
        <header className="px-4 sm:px-6 py-3 sm:py-4 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2 shrink-0">
          <div className="min-w-0">
            <h2 className="text-sm sm:text-base font-semibold text-slate-800">Company Knowledge Q&amp;A</h2>
            <p className="text-[11px] sm:text-xs text-slate-500">
              Answers are grounded strictly in approved corporate documents with verifiable citations.
            </p>
          </div>
          <div className="flex items-center gap-1 text-[11px] sm:text-xs text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-full font-medium shrink-0">
            <ShieldCheck className="h-3.5 w-3.5" />
            <span>Permission-Aware RAG</span>
          </div>
        </header>

        {/* Message Thread */}
        <div className="flex-1 overflow-y-auto p-3 sm:p-6 space-y-4 sm:space-y-6">
          {messages.length === 0 && (
            <div className="min-h-full flex flex-col items-center justify-center text-center max-w-lg mx-auto py-4 px-2">
              <div className="p-3 bg-indigo-50 text-indigo-600 rounded-full mb-3">
                <BookOpen className="h-6 w-6" />
              </div>
              <h3 className="font-semibold text-slate-800 text-sm sm:text-base">Ask questions about internal documents</h3>
              <p className="text-xs text-slate-500 mt-1 leading-relaxed">
                Ask policy or scenario-based questions and inspect verified source citations.
              </p>
              <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-2 w-full text-xs">
                <button
                  onClick={() => setQuestion('What are the official working hours, dress code, and leave allowances?')}
                  className="p-2.5 border border-slate-200 rounded-lg text-left hover:bg-slate-50 transition cursor-pointer"
                >
                  "What are the working hours, dress code, and leave allowances?"
                </button>
                <button
                  onClick={() => setQuestion('My company laptop was stolen while working at a cafe—what should I do?')}
                  className="p-2.5 border border-slate-200 rounded-lg text-left hover:bg-slate-50 transition cursor-pointer"
                >
                  "My company laptop was stolen at a cafe—what should I do?"
                </button>
                <button
                  onClick={() => setQuestion('I spent ₹6,500 on client travel—who needs to approve my reimbursement?')}
                  className="p-2.5 border border-slate-200 rounded-lg text-left hover:bg-slate-50 transition cursor-pointer"
                >
                  "I spent ₹6,500 on client travel—who approves my claim?"
                </button>
                <button
                  onClick={() => setQuestion('Can I push an urgent hotfix directly to production without a PR review?')}
                  className="p-2.5 border border-slate-200 rounded-lg text-left hover:bg-slate-50 transition cursor-pointer"
                >
                  "Can I push an urgent fix directly to production?"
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
                className={`max-w-[90%] sm:max-w-xl lg:max-w-2xl rounded-xl p-3 sm:p-4 text-xs sm:text-sm leading-relaxed break-words ${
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
                <div className="whitespace-pre-wrap">{m.content}</div>

                {/* Citations badges */}
                {m.citations && m.citations.length > 0 && (
                  <div className="mt-3 pt-3 border-t border-slate-200 flex flex-wrap gap-1.5 sm:gap-2 items-center">
                    <span className="text-[11px] sm:text-xs font-semibold text-slate-600">Sources:</span>
                    {m.citations.map((c, idx) => (
                      <button
                        key={idx}
                        onClick={() => setSelectedCitation(c)}
                        className="inline-flex items-center gap-1 text-[11px] sm:text-xs px-2 py-0.5 rounded bg-indigo-100 hover:bg-indigo-200 text-indigo-800 font-medium transition cursor-pointer"
                      >
                        <span className="truncate max-w-[160px] sm:max-w-none">{c.title}</span>
                        <ChevronRight className="h-3 w-3 shrink-0" />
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
                    className="p-1 hover:text-emerald-600 transition cursor-pointer"
                    title="Helpful"
                  >
                    <ThumbsUp className="h-3.5 w-3.5" />
                  </button>
                  <button
                    onClick={() => handleFeedback(m.id, 'incorrect')}
                    className="p-1 hover:text-rose-600 transition cursor-pointer"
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
              <span>Searching authorized documents &amp; verifying evidence...</span>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input box */}
        <div className="p-3 sm:p-4 border-t border-slate-200 bg-white shrink-0">
          <form onSubmit={handleSend} className="flex gap-2">
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask a question about internal documents..."
              className="flex-1 min-w-0 px-3 sm:px-4 py-2 sm:py-2.5 border border-slate-300 rounded-lg text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              disabled={loading}
            />
            <button
              type="submit"
              disabled={loading || !question.trim()}
              className="px-3.5 sm:px-5 py-2 sm:py-2.5 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg text-xs sm:text-sm font-semibold flex items-center gap-1.5 sm:gap-2 transition shrink-0 cursor-pointer"
            >
              <Send className="h-4 w-4" />
              <span className="hidden sm:inline">Send</span>
            </button>
          </form>
        </div>
      </div>

      {/* Right Drawer (Laptop/Desktop) / Modal Sheet (Mobile/Tablet): Citation Inspector */}
      {selectedCitation && (
        <>
          <div
            onClick={() => setSelectedCitation(null)}
            className="fixed inset-0 z-40 bg-slate-950/40 lg:hidden"
          />
          <div className="fixed inset-x-0 bottom-0 z-50 max-h-[80vh] rounded-t-2xl shadow-xl lg:static lg:inset-auto lg:max-h-none lg:rounded-none lg:shadow-none lg:w-80 bg-slate-50 p-5 sm:p-6 flex flex-col justify-between border-t lg:border-t-0 lg:border-l border-slate-200 overflow-y-auto shrink-0">
            <div>
              <div className="flex items-center justify-between pb-3 border-b border-slate-200">
                <h3 className="text-sm font-bold text-slate-800">Source Citation Details</h3>
                <button
                  onClick={() => setSelectedCitation(null)}
                  className="p-1 text-xs text-slate-400 hover:text-slate-600 font-bold cursor-pointer"
                  aria-label="Close citation drawer"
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
                    <span className="text-slate-800">
                      {selectedCitation.section_title} (Page {selectedCitation.page_number || 1})
                    </span>
                  </div>
                )}

                <div className="mt-4">
                  <span className="font-semibold text-slate-600 block mb-1">Supporting Excerpt:</span>
                  <div className="p-3 bg-white border border-slate-200 rounded-lg text-slate-700 leading-relaxed font-mono text-[11px] break-words">
                    "{selectedCitation.supporting_text}"
                  </div>
                </div>
              </div>
            </div>

            <div className="pt-4 mt-4 border-t border-slate-200 text-[11px] text-slate-500">
              Citation verified against document version{' '}
              <span className="font-mono text-[10px]">{selectedCitation.document_version_id.slice(0, 8)}</span>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
