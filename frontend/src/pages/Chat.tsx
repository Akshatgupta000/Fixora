import { useEffect, useRef, useState } from 'react';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { toast } from 'sonner';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Bot, User, Send, Plus, Trash2 } from 'lucide-react';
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
    useAuthStore();
    const [conversations, setConversations] = useState<Conversation[]>([]);
    const [current, setCurrent] = useState<Conversation | null>(null);
    const [messages, setMessages] = useState<Message[]>([]);
    const [input, setInput] = useState('');
    const [loading, setLoading] = useState(false);
    const [sending, setSending] = useState(false);
    const bottomRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => bottomRef.current?.scrollIntoView({ behavior: 'smooth' });

    // Load conversation list
    const fetchConversations = async () => {
        try {
            const { data } = await api.get('/api/v1/chat/conversations');
            setConversations(data.conversations ?? []);
        } catch (err) {
            console.error(err);
        }
    };

    useEffect(() => { fetchConversations(); }, []);
    useEffect(() => { scrollToBottom(); }, [messages]);

    const openConversation = async (conv: Conversation) => {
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
                setCurrent(null);
                setMessages([]);
            }
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to delete conversation.');
        }
    };

    const sendMessage = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!input.trim() || !current || sending) return;

        const userMsg: Message = {
            id: Date.now(),
            role: 'user',
            content: input,
            created_at: new Date().toISOString(),
        };
        setMessages((prev) => [...prev, userMsg]);
        setInput('');
        setSending(true);

        try {
            const { data } = await api.post(`/api/v1/chat/conversations/${current.id}/messages`, {
                message: userMsg.content,
            });
            if (data.assistant_message) {
                setMessages((prev) => [...prev, data.assistant_message]);
            }
            fetchConversations();
        } catch (err: unknown) {
            const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
            toast.error(typeof detail === 'string' ? detail : 'Failed to send message.');
            setMessages((prev) => prev.filter((m) => m.id !== userMsg.id));
        } finally {
            setSending(false);
        }
    };

    return (
        <div className="flex h-[calc(100vh-3.5rem)] lg:h-screen">
            {/* Sidebar */}
            <div className="flex w-72 shrink-0 flex-col border-r border-blue-100/80 bg-white/80 backdrop-blur-md">
                <div className="border-b border-blue-100/80 p-4">
                    <button
                        onClick={newConversation}
                        className="flex w-full items-center justify-center gap-2 rounded-full bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-blue-700"
                    >
                        <Plus className="h-4 w-4" /> New Chat
                    </button>
                </div>
                <div className="flex-1 overflow-y-auto p-2 space-y-1">
                    {conversations.length === 0 && (
                        <p className="text-xs text-muted-foreground text-center py-4">No conversations yet.</p>
                    )}
                    {conversations.map((conv) => (
                        <button
                            key={conv.id}
                            onClick={() => openConversation(conv)}
                            className={`w-full text-left px-3 py-2.5 rounded-lg text-sm transition-colors group flex items-start justify-between gap-2 ${
                                current?.id === conv.id ? 'bg-primary/10 text-primary' : 'hover:bg-muted'
                            }`}
                        >
                            <div className="flex-1 min-w-0">
                                <p className="font-medium truncate">{conv.title || `Chat #${conv.id}`}</p>
                                <p className="text-xs text-muted-foreground">
                                    {formatDateTime(conv.last_activity_at)}
                                </p>
                            </div>
                            <button
                                onClick={(e) => deleteConversation(conv.id, e)}
                                className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-destructive/10 hover:text-destructive transition-all"
                            >
                                <Trash2 className="h-3.5 w-3.5" />
                            </button>
                        </button>
                    ))}
                </div>
            </div>

            {/* Chat area */}
            <div className="flex-1 flex flex-col min-w-0">
                {!current ? (
                    <div className="flex-1 flex flex-col items-center justify-center text-center p-8">
                        <img src="/logo.png" alt="Fixora AI" className="h-16 w-16 mb-4 rounded-full object-contain" />
                        <h2 className="text-xl font-semibold mb-2">Fixora AI Assistant</h2>
                        <p className="text-muted-foreground text-sm max-w-sm">
                            Ask questions about civic feedback, trends, department performance, or get insights about community issues.
                        </p>
                        <button
                            onClick={newConversation}
                            className="mt-6 flex items-center gap-2 bg-primary text-primary-foreground px-5 py-2.5 rounded-md text-sm font-medium hover:bg-primary/90 transition-colors"
                        >
                            <Plus className="h-4 w-4" /> Start a conversation
                        </button>
                    </div>
                ) : (
                    <>
                        {/* Messages */}
                        <div className="flex-1 overflow-y-auto p-6 space-y-4">
                            {loading && (
                                <div className="flex justify-center py-8">
                                    <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary" />
                                </div>
                            )}
                            {messages.map((msg) => (
                                <div
                                    key={msg.id}
                                    className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                                >
                                    {msg.role === 'assistant' && (
                                        <div className="w-7 h-7 rounded-full bg-primary flex items-center justify-center shrink-0 mt-0.5">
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
                                            <div className="prose prose-sm dark:prose-invert max-w-none">
                                                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                                    {msg.content}
                                                </ReactMarkdown>
                                            </div>
                                        ) : (
                                            <p>{msg.content}</p>
                                        )}
                                    </div>
                                    {msg.role === 'user' && (
                                        <div className="w-7 h-7 rounded-full bg-secondary flex items-center justify-center shrink-0 mt-0.5">
                                            <User className="h-4 w-4" />
                                        </div>
                                    )}
                                </div>
                            ))}
                            {sending && (
                                <div className="flex gap-3 justify-start">
                                    <div className="w-7 h-7 rounded-full bg-primary flex items-center justify-center shrink-0">
                                        <img src="/logo.png" alt="Fixora AI" className="h-5 w-5 rounded-full object-contain" />
                                    </div>
                                    <div className="bg-muted rounded-xl px-4 py-3">
                                        <div className="flex gap-1">
                                            <span className="w-2 h-2 bg-muted-foreground/50 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                                            <span className="w-2 h-2 bg-muted-foreground/50 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                                            <span className="w-2 h-2 bg-muted-foreground/50 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                                        </div>
                                    </div>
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
                                    className="flex-1 border rounded-md px-3 py-2 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring disabled:opacity-50"
                                />
                                <button
                                    type="submit"
                                    disabled={!input.trim() || sending}
                                    className="bg-primary text-primary-foreground px-4 py-2 rounded-md hover:bg-primary/90 disabled:opacity-50 transition-colors"
                                >
                                    <Send className="h-4 w-4" />
                                </button>
                            </form>
                        </div>
                    </>
                )}
            </div>
        </div>
    );
}

