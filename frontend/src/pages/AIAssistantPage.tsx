import React, { useState, useRef, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery, useMutation } from '@tanstack/react-query';
import { MessageSquare, Send, Brain, Loader2, AlertCircle, CheckCircle2 } from 'lucide-react';
import { analysisAPI } from '../services/api';

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  confident?: boolean;
}

export default function AIAssistantPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const { data: aiStatus } = useQuery({
    queryKey: ['ai-status', projectId],
    queryFn: () => analysisAPI.getAIStatus(projectId),
  });

  const chatMutation = useMutation({
    mutationFn: (msg: string) => analysisAPI.chat(projectId, msg),
    onSuccess: (data) => {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: data.answer, confident: data.is_confident },
      ]);
    },
  });

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || chatMutation.isPending) return;
    const msg = input.trim();
    setMessages((prev) => [...prev, { role: 'user', content: msg }]);
    setInput('');
    chatMutation.mutate(msg);
  };

  const suggestions = [
    'What are the most critical requirements?',
    'Which requirements have security implications?',
    'Show all potentially conflicting requirements',
    'What information is missing?',
    'Which risks should be addressed first?',
  ];

  return (
    <div className="h-[calc(100vh-140px)] flex flex-col">
      <div className="mb-4">
        <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">SPECWISE AI Assistant</h1>
        <p className="text-graphite-500 dark:text-graphite-400 mt-1">
          Ask questions about your project's requirements and analysis
        </p>
      </div>

      {!aiStatus?.enabled && messages.length === 0 && (
        <div className="card mb-4 bg-warning-50 dark:bg-warning-900/20 border-warning-200 dark:border-warning-800">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-warning-600 dark:text-warning-400 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-medium text-warning-800 dark:text-warning-300">
                AI service not configured
              </p>
              <p className="text-sm text-warning-700 dark:text-warning-400 mt-1">
                The AI assistant requires an API key to be configured in the backend.
                You can still view requirements, findings, and risks manually.
                Set <code className="px-1 py-0.5 rounded bg-white/50 dark:bg-black/20">OPENAI_API_KEY</code> in the backend environment.
              </p>
            </div>
          </div>
        </div>
      )}

      <div className="flex-1 flex flex-col bg-white dark:bg-midnight-800 rounded-xl border border-graphite-200 dark:border-midnight-700 overflow-hidden">
        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center p-8">
              <div className="w-16 h-16 rounded-2xl bg-brand-500/10 flex items-center justify-center mb-4">
                <Brain className="w-8 h-8 text-brand-500" />
              </div>
              <h3 className="text-lg font-semibold text-graphite-900 dark:text-white mb-2">
                How can I help?
              </h3>
              <p className="text-sm text-graphite-500 dark:text-graphite-400 max-w-md mb-6">
                Ask questions about your project's requirements, findings, risks, and analysis results.
              </p>
              <div className="grid sm:grid-cols-2 gap-2 max-w-2xl w-full">
                {suggestions.map((s) => (
                  <button
                    key={s}
                    onClick={() => {
                      setMessages((prev) => [...prev, { role: 'user', content: s }]);
                      chatMutation.mutate(s);
                    }}
                    className="text-left p-3 rounded-lg border border-graphite-200 dark:border-midnight-600
                      hover:border-brand-400 dark:hover:border-brand-600 hover:bg-brand-50 dark:hover:bg-brand-900/20
                      text-sm text-graphite-700 dark:text-graphite-300 transition-all"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m, i) => (
              <div
                key={i}
                className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[80%] rounded-2xl p-4 ${
                    m.role === 'user'
                      ? 'bg-brand-600 text-white'
                      : 'bg-surface-100 dark:bg-midnight-700 text-graphite-800 dark:text-graphite-200'
                  }`}
                >
                  <p className="text-sm whitespace-pre-wrap">{m.content}</p>
                  {m.role === 'assistant' && m.confident === false && (
                    <p className="text-xs mt-2 opacity-70 flex items-center gap-1">
                      <AlertCircle className="w-3 h-3" /> Limited confidence — answer based on available data
                    </p>
                  )}
                </div>
              </div>
            ))
          )}
          {chatMutation.isPending && (
            <div className="flex justify-start">
              <div className="bg-surface-100 dark:bg-midnight-700 rounded-2xl p-4">
                <div className="flex items-center gap-2">
                  <Loader2 className="w-4 h-4 animate-spin text-brand-500" />
                  <span className="text-sm text-graphite-500">Thinking...</span>
                </div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input */}
        <form onSubmit={handleSubmit} className="p-4 border-t border-graphite-200 dark:border-midnight-700">
          <div className="flex gap-3">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about your project..."
              className="input flex-1"
              disabled={chatMutation.isPending}
            />
            <button
              type="submit"
              disabled={!input.trim() || chatMutation.isPending}
              className="btn-primary gap-2"
            >
              <Send className="w-4 h-4" />
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
