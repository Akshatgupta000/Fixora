import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Check, Copy, Plus, Send, X } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import api from '../services/api';

interface DrawerMessage {
    id: number | string;
    role: 'user' | 'assistant';
    content: string;
}

interface FixoraAIDrawerProps {
    open: boolean;
    onClose: () => void;
}

const SUGGESTION_CARDS = [
    {
        title: 'Civic Insights',
        subtitle: 'Understand civic feedback and emerging issues.',
        prompt: 'Analyze civic feedback and emerging issues in Fixora.',
    },
    {
        title: 'University Discovery',
        subtitle: 'Explore universities and their capabilities.',
        prompt: 'How many universities and colleges are available in Fixora?',
    },
    {
        title: 'Project Assistance',
        subtitle: 'Get help understanding projects and opportunities.',
        prompt: 'How do community projects and volunteer opportunities work in Fixora?',
    },
    {
        title: 'Platform Guide',
        subtitle: 'Learn how to use Fixora effectively.',
        prompt: 'What is Fixora and how can I use it effectively?',
    },
];

export function FixoraAIDrawer({ open, onClose }: FixoraAIDrawerProps) {
    const [conversationId, setConversationId] = useState<number | null>(null);
    const [messages, setMessages] = useState<DrawerMessage[]>([]);
    const [input, setInput] = useState('');
    const [sending, setSending] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [copiedId, setCopiedId] = useState<string | number | null>(null);
    const endRef = useRef<HTMLDivElement | null>(null);
    const textareaRef = useRef<HTMLTextAreaElement | null>(null);
    const abortRef = useRef<AbortController | null>(null);

    useEffect(() => {
        if (!open) {
            abortRef.current?.abort();
            abortRef.current = null;
            setSending(false);
        }
    }, [open]);

    useEffect(() => () => abortRef.current?.abort(), []);

    useEffect(() => {
        if (open) {
            endRef.current?.scrollIntoView({ behavior: 'smooth' });
        }
    }, [messages, open]);

    useEffect(() => {
        const el = textareaRef.current;
        if (!el) return;
        el.style.height = 'auto';
        el.style.height = `${Math.min(el.scrollHeight, 140)}px`;
    }, [input]);

    const ensureConversation = async (signal?: AbortSignal): Promise<number> => {
        if (conversationId !== null) return conversationId;
        const { data } = await api.post<{ conversation: { id: number } }>(
            '/api/v1/chat/conversations',
            undefined,
            { signal }
        );
        setConversationId(data.conversation.id);
        return data.conversation.id;
    };

    const handleSend = async (textOverride?: string) => {
        const text = (textOverride ?? input).trim();
        if (!text || sending) return;

        abortRef.current?.abort();
        const controller = new AbortController();
        abortRef.current = controller;

        setError(null);
        setInput('');
        const tempId = `tmp-${Date.now()}`;
        setMessages((prev) => [...prev, { id: tempId, role: 'user', content: text }]);
        setSending(true);

        try {
            const cid = await ensureConversation(controller.signal);
            const { data } = await api.post<{
                user_message: DrawerMessage;
                assistant_message: DrawerMessage;
            }>(
                `/api/v1/chat/conversations/${cid}/messages`,
                { message: text },
                { signal: controller.signal }
            );

            setMessages((prev) => [
                ...prev.filter((m) => m.id !== tempId),
                data.user_message,
                data.assistant_message,
            ]);
        } catch (err: unknown) {
            const code = (err as { code?: string; name?: string })?.code;
            const name = (err as { name?: string })?.name;
            if (code === 'ERR_CANCELED' || name === 'AbortError' || name === 'CanceledError') {
                return;
            }
            setError('Could not reach Fixora AI. Please try again.');
        } finally {
            if (abortRef.current === controller) {
                abortRef.current = null;
            }
            setSending(false);
        }
    };

    const handleNewChat = () => {
        abortRef.current?.abort();
        abortRef.current = null;
        setSending(false);
        setConversationId(null);
        setMessages([]);
        setError(null);
    };

    const handleCopy = async (id: string | number, content: string) => {
        try {
            await navigator.clipboard.writeText(content);
            setCopiedId(id);
            window.setTimeout(() => setCopiedId(null), 1500);
        } catch {
            // Clipboard unavailable
        }
    };

    if (!open) return null;

    return (
        <aside
            aria-label="Fixora AI Assistant"
            className="fixed inset-y-0 right-0 z-50 flex w-full flex-col border-l border-slate-200/90 bg-white shadow-2xl transition-transform duration-200 sm:w-[400px] lg:w-[30vw] lg:min-w-[360px] lg:max-w-[480px]"
        >
            {/* Header */}
            <header className="flex items-center justify-between border-b border-slate-200/80 px-4 py-3">
                <div className="flex items-center gap-2.5">
                    <img src="/logo.png" alt="Fixora AI" className="h-6 w-6 rounded-full object-contain" />
                    <span className="text-sm font-semibold tracking-tight text-slate-900">Fixora AI</span>
                </div>
                <div className="flex items-center gap-1">
                    <button
                        type="button"
                        onClick={handleNewChat}
                        title="New chat"
                        className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    >
                        <Plus className="h-3.5 w-3.5" />
                        <span>New</span>
                    </button>
                    <button
                        type="button"
                        onClick={onClose}
                        title="Close"
                        aria-label="Close Fixora AI"
                        className="rounded-lg p-1.5 text-slate-500 transition hover:bg-slate-100 hover:text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    >
                        <X className="h-4 w-4" />
                    </button>
                </div>
            </header>

            {/* Body */}
            <div className="flex-1 overflow-y-auto px-4 py-5">
                {messages.length === 0 ? (
                    <div className="flex h-full flex-col justify-center">
                        <div className="mb-5">
                            <img src="/logo.png" alt="Fixora AI" className="mb-3 h-10 w-10 rounded-full object-contain" />
                            <h2 className="text-lg font-semibold tracking-tight text-slate-900">
                                Hello! I&apos;m Fixora AI.
                            </h2>
                            <p className="mt-1 text-xs leading-relaxed text-slate-500">
                                Your intelligent assistant for civic engagement, insights and collaboration.
                            </p>
                        </div>
                        <div className="grid grid-cols-1 gap-2.5">
                            {SUGGESTION_CARDS.map((card) => (
                                <button
                                    key={card.title}
                                    type="button"
                                    onClick={() => void handleSend(card.prompt)}
                                    className="group rounded-xl border border-slate-200/90 bg-slate-50/60 px-3.5 py-2.5 text-left transition hover:border-blue-300 hover:bg-blue-50/50 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                >
                                    <div className="text-xs font-semibold text-slate-800 group-hover:text-blue-900">
                                        {card.title}
                                    </div>
                                    <div className="mt-0.5 text-[11px] text-slate-500">{card.subtitle}</div>
                                </button>
                            ))}
                        </div>
                    </div>
                ) : (
                    <div className="space-y-4">
                        {messages.map((m) => (
                            <div
                                key={m.id}
                                className={`flex gap-2.5 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
                            >
                                {m.role === 'assistant' && (
                                    <img
                                        src="/logo.png"
                                        alt="Fixora AI"
                                        className="mt-0.5 h-6 w-6 shrink-0 rounded-full object-contain"
                                    />
                                )}
                                <div className={`group max-w-[85%] ${m.role === 'user' ? '' : 'space-y-1'}`}>
                                    <div
                                        className={`rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed ${
                                            m.role === 'user'
                                                ? 'bg-blue-600 text-white'
                                                : 'border border-slate-200/80 bg-slate-50/80 text-slate-800'
                                        }`}
                                    >
                                        <div className="prose prose-xs max-w-none break-words [&_h3]:mt-1 [&_h3]:mb-1.5 [&_h3]:text-xs [&_h3]:font-semibold [&_p]:my-1 [&_ul]:my-1 [&_ol]:my-1 [&_table]:my-2 [&_table]:w-full [&_table]:border-collapse [&_th]:border [&_th]:border-slate-200 [&_th]:bg-slate-100 [&_th]:px-2 [&_th]:py-1 [&_th]:text-left [&_td]:border [&_td]:border-slate-200 [&_td]:px-2 [&_td]:py-1 [&_pre]:overflow-x-auto [&_pre]:rounded-lg [&_pre]:bg-slate-900 [&_pre]:p-2 [&_pre]:text-slate-100">
                                            <ReactMarkdown
                                                remarkPlugins={[remarkGfm]}
                                                components={{
                                                    a: ({ href, children }) =>
                                                        href && href.startsWith('/') ? (
                                                            <Link
                                                                to={href}
                                                                className="font-medium text-blue-600 underline hover:text-blue-800"
                                                            >
                                                                {children}
                                                            </Link>
                                                        ) : (
                                                            <a
                                                                href={href}
                                                                target="_blank"
                                                                rel="noreferrer"
                                                                className="font-medium text-blue-600 underline"
                                                            >
                                                                {children}
                                                            </a>
                                                        ),
                                                }}
                                            >
                                                {m.content}
                                            </ReactMarkdown>
                                        </div>
                                    </div>
                                    {m.role === 'assistant' && (
                                        <button
                                            type="button"
                                            onClick={() => void handleCopy(m.id, m.content)}
                                            className="inline-flex items-center gap-1 px-1 text-[11px] text-slate-400 opacity-0 transition hover:text-slate-700 group-hover:opacity-100 focus:opacity-100"
                                        >
                                            {copiedId === m.id ? (
                                                <>
                                                    <Check className="h-3 w-3 text-emerald-600" />
                                                    <span className="text-emerald-600">Copied</span>
                                                </>
                                            ) : (
                                                <>
                                                    <Copy className="h-3 w-3" />
                                                    <span>Copy</span>
                                                </>
                                            )}
                                        </button>
                                    )}
                                </div>
                            </div>
                        ))}
                        {sending && (
                            <div className="flex items-center gap-2 text-xs text-slate-500">
                                <img src="/logo.png" alt="Fixora AI" className="h-5 w-5 animate-pulse rounded-full object-contain" />
                                <span>Thinking...</span>
                            </div>
                        )}
                        <div ref={endRef} />
                    </div>
                )}
            </div>

            {error && (
                <div className="mx-4 mb-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs text-rose-700">
                    {error}
                </div>
            )}

            {/* Composer */}
            <form
                onSubmit={(e) => {
                    e.preventDefault();
                    void handleSend();
                }}
                className="border-t border-slate-200/80 bg-white px-3 pt-3 pb-2.5"
            >
                <div className="flex items-end gap-2 rounded-xl border border-slate-300 bg-white px-3 py-2 shadow-2xs transition focus-within:border-blue-500 focus-within:ring-2 focus-within:ring-blue-500/20">
                    <textarea
                        ref={textareaRef}
                        rows={1}
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        onKeyDown={(e) => {
                            if (e.key === 'Enter' && !e.shiftKey) {
                                e.preventDefault();
                                void handleSend();
                            }
                        }}
                        placeholder="Ask Fixora anything..."
                        className="max-h-36 w-full resize-none bg-transparent text-xs leading-relaxed text-slate-900 placeholder:text-slate-400 focus:outline-none"
                    />
                    <button
                        type="submit"
                        disabled={sending || !input.trim()}
                        aria-label="Send message"
                        className="shrink-0 rounded-lg bg-blue-600 p-1.5 text-white transition hover:bg-blue-700 disabled:opacity-40"
                    >
                        <Send className="h-3.5 w-3.5" />
                    </button>
                </div>
                <p className="mt-1.5 text-center text-[10px] text-slate-400">
                    Fixora AI can make mistakes. Verify important information.
                </p>
            </form>
        </aside>
    );
}
