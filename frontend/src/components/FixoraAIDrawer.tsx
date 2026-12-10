import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import {
    ArrowUp,
    BarChart3,
    BookOpen,
    Check,
    ChevronDown,
    ChevronsRight,
    Copy,
    FolderKanban,
    MessageSquarePlus,
    Plus,
    Search,
    ShieldCheck,
    Square,
} from 'lucide-react';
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
        icon: BarChart3,
        badge: 'Live',
    },
    {
        title: 'University Discovery',
        subtitle: 'Explore universities and their capabilities.',
        prompt: 'How many universities and colleges are available in Fixora?',
        icon: Search,
    },
    {
        title: 'Project Assistance',
        subtitle: 'Get help understanding projects and opportunities.',
        prompt: 'How do community projects and volunteer opportunities work in Fixora?',
        icon: FolderKanban,
    },
    {
        title: 'Platform Guide',
        subtitle: 'Learn how to use Fixora effectively.',
        prompt: 'What is Fixora and how can I use it effectively?',
        icon: BookOpen,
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
            <header className="flex items-center justify-between px-4 py-3">
                <div className="flex items-center gap-2">
                    <div className="flex h-6 w-6 items-center justify-center rounded-full border border-black bg-white p-0.5">
                        <img src="/logo.png" alt="Fixora AI" className="h-full w-full rounded-full object-contain" />
                    </div>
                    <span className="text-sm font-medium tracking-tight text-slate-900">New AI chat</span>
                    <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
                </div>
                <div className="flex items-center gap-1">
                    <button
                        type="button"
                        onClick={handleNewChat}
                        title="New chat"
                        aria-label="New chat"
                        className="rounded-lg p-1.5 text-slate-500 transition hover:bg-slate-100 hover:text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    >
                        <MessageSquarePlus className="h-4 w-4" />
                    </button>
                    <button
                        type="button"
                        onClick={onClose}
                        title="Close"
                        aria-label="Close Fixora AI"
                        className="rounded-lg p-1.5 text-slate-500 transition hover:bg-slate-100 hover:text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    >
                        <ChevronsRight className="h-4 w-4" />
                    </button>
                </div>
            </header>

            {/* Body */}
            <div className="flex flex-1 flex-col overflow-y-auto px-4 pb-3 pt-2">
                {messages.length === 0 ? (
                    <div className="mt-auto space-y-4 pb-2">
                        <div>
                            <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-full border-2 border-black bg-white p-1.5 shadow-xs">
                                <img src="/logo.png" alt="Fixora AI" className="h-full w-full rounded-full object-contain" />
                            </div>
                            <h2 className="text-base font-semibold tracking-tight text-slate-900">
                                How can I help you today?
                            </h2>
                        </div>
                        <div className="space-y-0.5">
                            {SUGGESTION_CARDS.map((card) => {
                                const Icon = card.icon;
                                return (
                                    <button
                                        key={card.title}
                                        type="button"
                                        title={card.subtitle}
                                        onClick={() => void handleSend(card.prompt)}
                                        className="flex w-full items-center gap-2.5 rounded-lg px-2 py-2 text-left text-sm text-slate-700 transition hover:bg-slate-100 hover:text-slate-950 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                    >
                                        <Icon className="h-4 w-4 shrink-0 text-slate-500" />
                                        <span className="font-normal">{card.title}</span>
                                        {'badge' in card && card.badge && (
                                            <span className="rounded bg-blue-100 px-1.5 py-0.5 text-[10px] font-medium text-blue-700">
                                                {card.badge}
                                            </span>
                                        )}
                                    </button>
                                );
                            })}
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
                className="bg-white px-3 pb-3 pt-1"
            >
                <div className="rounded-2xl border border-slate-200 bg-slate-50/50 px-3.5 pt-3 pb-2 shadow-xs transition focus-within:border-slate-300 focus-within:bg-white">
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
                        placeholder="Ask Fixora AI"
                        className="max-h-36 w-full resize-none bg-transparent text-sm leading-relaxed text-slate-900 placeholder:text-slate-400 focus:outline-none"
                    />
                    <div className="mt-2 flex items-center justify-between">
                        <div className="flex items-center gap-1.5 text-slate-400">
                            <button
                                type="button"
                                onClick={handleNewChat}
                                title="New chat"
                                aria-label="New chat"
                                className="rounded-lg p-1 transition hover:bg-slate-200/60 hover:text-slate-700"
                            >
                                <Plus className="h-4 w-4" />
                            </button>
                            <span title="Role-scoped read-only access" className="p-1">
                                <ShieldCheck className="h-4 w-4" />
                            </span>
                        </div>
                        <div className="flex items-center gap-2">
                            <span className="text-xs font-medium text-slate-400">Auto</span>
                            {sending ? (
                                <button
                                    type="button"
                                    onClick={() => {
                                        abortRef.current?.abort();
                                        abortRef.current = null;
                                        setSending(false);
                                    }}
                                    aria-label="Stop generating"
                                    className="flex h-7 w-7 items-center justify-center rounded-full bg-rose-600 text-white transition hover:bg-rose-700"
                                >
                                    <Square className="h-3 w-3 fill-current" />
                                </button>
                            ) : (
                                <button
                                    type="submit"
                                    disabled={!input.trim()}
                                    aria-label="Send message"
                                    className="flex h-7 w-7 items-center justify-center rounded-full bg-slate-900 text-white transition hover:bg-slate-800 disabled:bg-slate-200 disabled:text-slate-400"
                                >
                                    <ArrowUp className="h-3.5 w-3.5" />
                                </button>
                            )}
                        </div>
                    </div>
                </div>
            </form>
        </aside>
    );
}
