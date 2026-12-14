import React, { useEffect, useRef, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery, useMutation } from '@tanstack/react-query';
import {
  MessageSquare, Send, Brain, Loader2, AlertCircle, FileText, Link2,
} from 'lucide-react';
import { analysisAPI } from '../services/api';

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  confident?: boolean;
  sources?: any[];
  method?: string;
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

  const { data: history } = useQuery({
    queryKey: ['chat-history', projectId],
    queryFn: () => analysisAPI.getChatHistory(projectId),
  });

  useEffect(() => {
    if (history) {
      setMessages(history.map((h: any) => ({
        role: h.role,
        content: h.content,
        sources: h.sources,
        method: h.method,
      })));
    }
  }, [history]);

  const chatMutation = useMutation({
    mutationFn: (msg: string) => analysisAPI.chat(projectId, msg),
    onSuccess: (data) => {
      setMessages((prev) => [...prev, {
        role: 'assistant', content: data.answer,
        confident: data.is_confident, sources: data.sources, method: data.method,
      }]);
    },
    onError: (err: any) => {
      setMessages((prev) => [...prev, {
        role: 'assistant',
        content: err.message || 'The assistant could not answer. Please try again.',
        confident: false,
      }]);
    },
  });

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, chatMutation.isPending]);

  const send = (message: string) => {
    if (!message.trim() || chatMutation.isPending) return;
    setMessages((prev) => [...prev, { role: 'user', content: message.trim() }]);
    setInput('');
    chatMutation.mutate(message.trim());
  };

  const suggestions = [
    'Show the security requirements',
    'Which requirements conflict?',
    'What information is missing?',
    'Which risks should be addressed first?',
    'How many requirements are stored?',
  ];

  return (
    <div className="h-[calc(100vh-140px)] flex flex-col">
      <div className="mb-4">
        <h1 className="text-2xl font-bold text-graphite-900 dark:text-white">Project AI Assistant</h1>
        <p className="text-graphite-500 dark:text-graphite-400 mt-1">
          Answers are grounded in this project's stored requirements, findings, risks and documents.
        </p>
      </div>

      {aiStatus && (
        <div className={`card mb-4 ${aiStatus.enabled
          ? 'bg-success-50 dark:bg-success-900/20 border-success-200 dark:border-success-800'
          : 'bg-brand-50 dark:bg-brand-900/20 border-brand-200 dark:border-brand-800'}`}>
          <div className="flex items-start gap-3">
            <AlertCircle className={`w-5 h-5 flex-shrink-0 mt-0.5 ${aiStatus.enabled
              ? 'text-success-600 dark:text-success-400'
              : 'text-brand-600 dark:text-brand-400'}`} />
            <div>
              <p className="text-sm font-medium text-graphite-800 dark:text-graphite-200">
                {aiStatus.enabled ? 'LLM answers are enabled' : 'Deterministic answers are active'}
              </p>
              <p className="text-sm text-graphite-600 dark:text-graphite-400 mt-1">
                {aiStatus.enabled
                  ? `The model ${aiStatus.model} (${aiStatus.provider}) writes the answer; the grounded rule engine is used when the model is unavailable.`
                  : 'The assistant retrieves stored requirements, findings and risks directly. Add GEMINI_API_KEY to the backend for model-written answers. It will not invent facts either way.'}
              </p>
            </div>
          </div>
        </div>
      )}

      <div className="flex-1 flex flex-col bg-white dark:bg-midnight-800 rounded-xl border border-graphite-200 dark:border-midnight-700 overflow-hidden">
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center p-8">
              <div className="w-16 h-16 rounded-2xl bg-brand-500/10 flex items-center justify-center mb-4">
                <Brain className="w-8 h-8 text-brand-500" />
              </div>
              <h3 className="text-lg font-semibold text-graphite-900 dark:text-white mb-2">
                Ask about this project
              </h3>
              <p className="text-sm text-graphite-500 dark:text-graphite-400 max-w-md mb-6">
                The assistant only uses stored project data. If it cannot find an answer, it will say so.
              </p>
              <div className="grid sm:grid-cols-2 gap-2 max-w-2xl w-full">
                {suggestions.map((s) => (
                  <button key={s} onClick={() => send(s)}
                    className="text-left p-3 rounded-lg border border-graphite-200 dark:border-midnight-600
                      hover:border-brand-400 dark:hover:border-brand-600 hover:bg-brand-50 dark:hover:bg-brand-900/20
                      text-sm text-graphite-700 dark:text-graphite-300 transition-all">
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m, i) => (
              <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-[85%] rounded-2xl p-4 ${m.role === 'user'
                  ? 'bg-brand-600 text-white'
                  : 'bg-surface-100 dark:bg-midnight-700 text-graphite-800 dark:text-graphite-200'}`}>
                  <p className="text-sm whitespace-pre-wrap">{m.content}</p>
                  {m.role === 'assistant' && m.method && (
                    <p className="text-[10px] uppercase tracking-wide mt-2 opacity-60">
                      Method: {m.method === 'rule' ? 'grounded rules' : 'model'}
                    </p>
                  )}
                  {m.role === 'assistant' && m.confident === false && (
                    <p className="text-xs mt-2 opacity-70 flex items-center gap-1">
                      <AlertCircle className="w-3 h-3" /> The project data may not contain this answer.
                    </p>
                  )}
                  {m.role === 'assistant' && m.sources && m.sources.length > 0 && (
                    <div className="mt-3 pt-2 border-t border-graphite-300/40 dark:border-midnight-600 space-y-1">
                      <p className="text-[10px] uppercase tracking-wide opacity-60">Sources</p>
                      {m.sources.map((s: any, j: number) => (
                        <p key={j} className="text-xs flex items-start gap-1">
                          <Link2 className="w-3 h-3 mt-0.5 flex-shrink-0" />
                          <span>
                            <span className="font-mono">{s.id}</span>
                            {s.detail ? ` — ${s.detail}` : ` — ${s.label}`}
                          </span>
                        </p>
                      ))}
                    </div>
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
                  <span className="text-sm text-graphite-500">Searching project data...</span>
                </div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        <form onSubmit={(e) => { e.preventDefault(); send(input); }}
          className="p-4 border-t border-graphite-200 dark:border-midnight-700">
          <div className="flex gap-3">
            <input type="text" value={input} onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about requirements, conflicts or risks..."
              className="input flex-1" disabled={chatMutation.isPending} />
            <button type="submit" disabled={!input.trim() || chatMutation.isPending}
              className="btn-primary gap-2">
              <Send className="w-4 h-4" />
            </button>
          </div>
          <p className="text-xs text-graphite-500 mt-2">
            <Link to={`/projects/${projectId}/requirements`} className="text-brand-500 hover:underline">
              <FileText className="w-3 h-3 inline mr-1" />Browse the requirements used as context
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}
