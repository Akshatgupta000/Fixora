import { useEffect, useRef, useState } from 'react';
import api, { invalidateApiCache } from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { toast } from 'sonner';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { AlertCircle, Plus, RotateCcw, Send, Square, Trash2, User, X } from 'lucide-react';
import { formatDateTime } from '@/lib/utils';

interface Message {
    id: number;
    role: 'user' | 'assistant';
    content: string;
    created_at: string;
}

interface Conversation {
    id: number;
    title: string;
    last_activity_at: string;
    token_usage: number;
    messages?: Message[];
}

export default function ChatPage() {
    const token = useAuthStore((s) => s.token);
    const [conversations, setConversations] = useState<Conversation[]>([]);
    const [current, setCurrent] = useState<Conversation | null>(null);
    const [messages, setMessages] = useState<Message[]>([]);
    const [input, setInput] = useState('');
    const [loading, setLoading] = useState(false);
    const [sending, setSending] = useState(false);
    const [streamingContent, setStreamingContent] = useState('');
    const [streamError, setStreamError] = useState<{ message: string; prompt: string } | null>(null);

    const bottomRef = useRef<HTMLDivElement>(null);
    const abortRef = useRef<AbortController | null>(null);
    const readerRef = useRef<ReadableStreamDefaultReader<Uint8Array> | null>(null);

    const cancelActiveRequest = () => {
        abortRef.current?.abort();
        abortRef.current = null;
        if (readerRef.current) {
            void readerRef.current.cancel().catch(() => {});
            readerRef.current = null;
        }
    };

    const scrollToBottom = () => bottomRef.current?.scrollIntoView({ behavior: 'smooth' });

    const fetchConversations = async () => {
        try {
            const { data } = await api.get('/api/v1/chat/conversations');
            setConversations(data.conversations ?? []);
        } catch (err) {
            console.error(err);
        }
    };

    useEffect(() => {
        fetchConversations();
        const handlePageHide = () => cancelActiveRequest();
        window.addEventListener('pagehide', handlePageHide);
        window.addEventListener('beforeunload', handlePageHide);
        return () => {
            window.removeEventListener('pagehide', handlePageHide);
            window.removeEventListener('beforeunload', handlePageHide);
            cancelActiveRequest();
        };
    }, []);

    useEffect(() => {
        scrollToBottom();
    }, [messages, streamingContent]);

    const openConversation = async (conv: Conversation) => {
        cancelActiveRequest();
        setSending(false);
        setStreamingContent('');
        setStreamError(null);
        setLoading(true);
        try {
            const { data } = await api.get(`/api/v1/chat/conversations/${conv.id}`);
            setCurrent(data.conversation);
            setMessages(data.conversation.messages ?? []);
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to load conversation.');
        } finally {
            setLoading(false);
        }
    };

    const newConversation = async () => {
        cancelActiveRequest();
        setSending(false);
        setStreamingContent('');
        setStreamError(null);
        try {
            const { data } = await api.post('/api/v1/chat/conversations');
            const conv = data.conversation;
            setConversations((prev) => [conv, ...prev]);
            setCurrent(conv);
            setMessages([]);
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to create conversation.');
        }
    };

    const deleteConversation = async (id: number, e: React.MouseEvent) => {
        e.stopPropagation();
        try {
            await api.delete(`/api/v1/chat/conversations/${id}`);
            setConversations((prev) => prev.filter((c) => c.id !== id));
            if (current?.id === id) {
                cancelActiveRequest();
                setCurrent(null);
                setMessages([]);
                setStreamingContent('');
                setSending(false);
            }
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to delete conversation.');
        }
    };

    const closeConversation = () => {
        cancelActiveRequest();
        setSending(false);
        setStreamingContent('');
        setStreamError(null);
        setCurrent(null);
        setMessages([]);
    };

    const stopGeneration = () => {
        cancelActiveRequest();
    };

    const submitPrompt = async (promptText: string, isRetry = false) => {
        const trimmed = promptText.trim();
        if (!trimmed || !current || sending) return;

        setStreamError(null);
        setStreamingContent('');

        const tempUserMsg: Message = {
            id: Date.now(),
            role: 'user',
            content: trimmed,
            created_at: new Date().toISOString(),
        };
        if (!isRetry) {
            setMessages((prev) => [...prev, tempUserMsg]);
            setInput('');
        }
        setSending(true);

        const controller = new AbortController();
        abortRef.current = controller;

        const baseUrl = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '');
        const url = `${baseUrl}/api/v1/chat/conversations/${current.id}/messages/stream`;
        const headers: Record<string, string> = {
            'Content-Type': 'application/json',
            Accept: 'text/event-stream',
        };
        if (token) {
            headers.Authorization = `Bearer ${token}`;
        }

        let accumulated = '';
        let completedMsg: Message | null = null;

        try {
            const response = await fetch(url, {
                method: 'POST',
                headers,
                credentials: 'include',
                body: JSON.stringify({ message: trimmed }),
                signal: controller.signal,
            });

            if (!response.ok || !response.body) {
                let errDetail = 'Failed to send message.';
                try {
                    const errJson = await response.json();
                    if (typeof errJson?.detail === 'string') errDetail = errJson.detail;
                } catch {
                    // ignore JSON parse error
                }
                throw new Error(errDetail);
            }

            const reader = response.body.getReader();
            readerRef.current = reader;
            const decoder = new TextDecoder();
            let buffer = '';

            while (true) {
                const { value, done } = await reader.read();
                if (done) break;
                buffer += decoder.decode(value, { stream: true });

                const lines = buffer.split('\n\n');
                buffer = lines.pop() ?? '';

                for (const block of lines) {
                    const dataLine = block
                        .split('\n')
                        .find((l) => l.startsWith('data: '));
                    if (!dataLine) continue;

                    const payload = JSON.parse(dataLine.slice(6)) as {
                        type: string;
                        delta?: string;
                        detail?: string;
                        assistant_message?: Message;
                    };

                    if (payload.type === 'chunk' && payload.delta) {
                        accumulated += payload.delta;
                        setStreamingContent(accumulated);
                    } else if (payload.type === 'done' && payload.assistant_message) {
                        completedMsg = payload.assistant_message;
                    } else if (payload.type === 'error') {
                        throw new Error(payload.detail || 'AI provider failed to respond.');
                    }
                }
            }

            if (completedMsg) {
                setMessages((prev) => [...prev, completedMsg!]);
            } else if (accumulated.trim()) {
                setMessages((prev) => [
                    ...prev,
                    {
                        id: Date.now() + 1,
                        role: 'assistant',
                        content: accumulated,
                        created_at: new Date().toISOString(),
                    },
                ]);
            }
            setStreamingContent('');
            invalidateApiCache('/api/v1/chat/conversations');
            void fetchConversations();
        } catch (err: unknown) {
            setStreamingContent('');
            if ((err as { name?: string })?.name === 'AbortError') {
                if (accumulated.trim()) {
                    setMessages((prev) => [
                        ...prev,
                        {
                            id: Date.now() + 1,
                            role: 'assistant',
                            content: `${accumulated}\n\n*(Stopped)*`,
                            created_at: new Date().toISOString(),
                        },
                    ]);
                }
                return;
            }
            const msg = err instanceof Error ? err.message : 'Failed to send message.';
            setStreamError({ message: msg, prompt: trimmed });
            toast.error(msg);
        } finally {
            readerRef.current = null;
            abortRef.current = null;
            setSending(false);
        }
    };

    const sendMessage = async (e: React.FormEvent) => {
        e.preventDefault();
        await submitPrompt(input, false);
    };

    return (
        <div className="flex h-[calc(100vh-3.5rem)] lg:h-screen">
            {/* Sidebar */}
            <div className="flex w-72 shrink-0 flex-col border-r border-blue-100/80 bg-white/80 backdrop-blur-md">
                <div className="border-b border-blue-100/80 p-4">
                    <button
                        type="button"
                        onClick={newConversation}
                        className="flex w-full items-center justify-center gap-2 rounded-full bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-blue-700"
                    >
                        <Plus className="h-4 w-4" /> New Chat
                    </button>
                </div>
                <div className="flex-1 space-y-1 overflow-y-auto p-2">
                    {conversations.length === 0 && (
                        <p className="py-4 text-center text-xs text-muted-foreground">No conversations yet.</p>
                    )}
                    {conversations.map((conv) => (
                        <div
                            key={conv.id}
                            className={`group flex items-start justify-between gap-2 rounded-lg px-3 py-2.5 text-sm transition-colors ${
                                current?.id === conv.id ? 'bg-primary/10 text-primary' : 'hover:bg-muted'
                            }`}
                        >
                            <button
                                type="button"
                                onClick={() => openConversation(conv)}
                                className="min-w-0 flex-1 text-left"
                            >
                                <p className="truncate font-medium">{conv.title || `Chat #${conv.id}`}</p>
                                <p className="text-xs text-muted-foreground">
                                    {formatDateTime(conv.last_activity_at)}
                                </p>
                            </button>
                            <button
                                type="button"
                                onClick={(e) => deleteConversation(conv.id, e)}
                                aria-label="Delete conversation"
                                className="rounded p-1 opacity-0 transition-all hover:bg-destructive/10 hover:text-destructive group-hover:opacity-100"
                            >
                                <Trash2 className="h-3.5 w-3.5" />
                            </button>
                        </div>
                    ))}
                </div>
            </div>

            {/* Chat area */}
            <div className="flex min-w-0 flex-1 flex-col">
                {!current ? (
                    <div className="flex flex-1 flex-col items-center justify-center p-8 text-center">
                        <img src="/logo.png" alt="Fixora AI" className="mb-4 h-16 w-16 rounded-full border-2 border-black object-contain" />
                        <h2 className="mb-2 text-xl font-semibold">Fixora AI Assistant</h2>
                        <p className="max-w-sm text-sm text-muted-foreground">
                            Ask questions about civic feedback, trends, department performance, or get insights about community issues.
                        </p>
                        <button
                            type="button"
                            onClick={newConversation}
                            className="mt-6 flex items-center gap-2 rounded-md bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
                        >
                            <Plus className="h-4 w-4" /> Start a conversation
                        </button>
                    </div>
                ) : (
                    <>
                        {/* Conversation Header */}
                        <div className="flex items-center justify-between border-b border-blue-100/80 bg-white/70 px-6 py-3 backdrop-blur-sm">
                            <p className="truncate text-sm font-semibold text-blue-950">
                                {current.title || `Chat #${current.id}`}
                            </p>
                            <button
                                type="button"
                                onClick={closeConversation}
                                title="Close chat"
                                aria-label="Close chat"
                                className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
                            >
                                <X className="h-3.5 w-3.5" />
                                Close
                            </button>
                        </div>

                        {/* Messages */}
                        <div className="flex-1 space-y-4 overflow-y-auto p-6">
                            {loading && (
                                <div className="flex justify-center py-8">
                                    <div className="h-6 w-6 animate-spin rounded-full border-b-2 border-primary" />
                                </div>
                            )}
                            {messages.map((msg) => (
                                <div
                                    key={msg.id}
                                    className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                                >
                                    {msg.role === 'assistant' && (
                                        <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full border-2 border-black bg-primary">
                                            <img src="/logo.png" alt="Fixora AI" className="h-5 w-5 rounded-full object-contain" />
                                        </div>
                                    )}
                                    <div
                                        className={`max-w-[70%] rounded-xl px-4 py-3 text-sm ${
                                            msg.role === 'user'
                                                ? 'bg-primary text-primary-foreground'
                                                : 'bg-muted'
                                        }`}
                                    >
                                        {msg.role === 'assistant' ? (
                                            <div className="prose prose-sm max-w-none dark:prose-invert">
                                                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                                    {msg.content}
                                                </ReactMarkdown>
                                            </div>
                                        ) : (
                                            <p>{msg.content}</p>
                                        )}
                                    </div>
                                    {msg.role === 'user' && (
                                        <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-secondary">
                                            <User className="h-4 w-4" />
                                        </div>
                                    )}
                                </div>
                            ))}

                            {/* Live streaming assistant bubble */}
                            {sending && (
                                <div className="flex justify-start gap-3">
                                    <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full border-2 border-black bg-primary">
                                        <img src="/logo.png" alt="Fixora AI" className="h-5 w-5 rounded-full object-contain" />
                                    </div>
                                    <div className="max-w-[70%] rounded-xl bg-muted px-4 py-3 text-sm">
                                        {streamingContent ? (
                                            <div className="prose prose-sm max-w-none dark:prose-invert">
                                                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                                    {streamingContent}
                                                </ReactMarkdown>
                                            </div>
                                        ) : (
                                            <div className="flex items-center gap-1.5 py-1">
                                                <span className="h-2 w-2 animate-bounce rounded-full bg-muted-foreground/50" style={{ animationDelay: '0ms' }} />
                                                <span className="h-2 w-2 animate-bounce rounded-full bg-muted-foreground/50" style={{ animationDelay: '150ms' }} />
                                                <span className="h-2 w-2 animate-bounce rounded-full bg-muted-foreground/50" style={{ animationDelay: '300ms' }} />
                                            </div>
                                        )}
                                    </div>
                                </div>
                            )}

                            {/* Stream error + Retry */}
                            {streamError && !sending && (
                                <div className="flex items-center justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
                                    <div className="flex items-center gap-2">
                                        <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
                                        <span>{streamError.message}</span>
                                    </div>
                                    <button
                                        type="button"
                                        onClick={() => void submitPrompt(streamError.prompt, true)}
                                        className="inline-flex shrink-0 items-center gap-1.5 rounded-full border border-rose-300 bg-white px-3 py-1 font-semibold text-rose-700 hover:bg-rose-100"
                                    >
                                        <RotateCcw className="h-3.5 w-3.5" />
                                        Retry
                                    </button>
                                </div>
                            )}

                            <div ref={bottomRef} />
                        </div>

                        {/* Input */}
                        <div className="border-t p-4">
                            <form onSubmit={sendMessage} className="flex gap-2">
                                <input
                                    type="text"
                                    value={input}
                                    onChange={(e) => setInput(e.target.value)}
                                    placeholder="Ask about civic trends, departments, urgent issues…"
                                    disabled={sending}
                                    className="flex-1 rounded-md border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring disabled:opacity-50"
                                />
                                {sending ? (
                                    <button
                                        type="button"
                                        onClick={stopGeneration}
                                        title="Stop generating"
                                        aria-label="Stop generating"
                                        className="inline-flex items-center gap-1.5 rounded-md bg-rose-600 px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-rose-700"
                                    >
                                        <Square className="h-3.5 w-3.5 fill-current" />
                                        Stop
                                    </button>
                                ) : (
                                    <button
                                        type="submit"
                                        disabled={!input.trim()}
                                        className="rounded-md bg-primary px-4 py-2 text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-50"
                                    >
                                        <Send className="h-4 w-4" />
                                    </button>
                                )}
                            </form>
                        </div>
                    </>
                )}
            </div>
        </div>
    );
}
