import { useEffect, useState } from 'react';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { AuditEventItem, NotificationItem } from '@/types/civic';
import { formatDateTime } from '@/lib/utils';
import { toast } from 'sonner';
import { Bell, CheckCheck, ShieldCheck } from 'lucide-react';

export default function NotificationsPage() {
    const { user } = useAuthStore();
    const isOfficer = user?.role === 'admin' || user?.role === 'government_officer';
    const [notifications, setNotifications] = useState<NotificationItem[]>([]);
    const [auditEvents, setAuditEvents] = useState<AuditEventItem[]>([]);
    const [tab, setTab] = useState<'notifications' | 'audit'>('notifications');

    const loadData = () => {
        api.get('/api/v1/notifications')
            .then((r) => setNotifications(r.data))
            .catch(console.error);
        if (isOfficer) {
            api.get('/api/v1/audit')
                .then((r) => setAuditEvents(r.data))
                .catch(console.error);
        }
    };

    useEffect(() => {
        loadData();
    }, [isOfficer]); // eslint-disable-line react-hooks/exhaustive-deps

    const markRead = async (id: number) => {
        try {
            await api.post(`/api/v1/notifications/${id}/read`);
            loadData();
        } catch {
            toast.error('Failed to mark notification as read.');
        }
    };

    const markAllRead = async () => {
        try {
            await api.post('/api/v1/notifications/read-all');
            toast.success('All notifications marked read');
            loadData();
        } catch {
            toast.error('Failed to mark all notifications as read.');
        }
    };

    return (
        <div className="p-8 space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold flex items-center gap-2">
                        <Bell className="h-6 w-6 text-primary" /> Notifications & Audit Trail
                    </h1>
                    <p className="text-sm text-muted-foreground">
                        Real-time updates on feedback status, priority decisions, proposals, and milestones.
                    </p>
                </div>
                {tab === 'notifications' && (
                    <button
                        onClick={markAllRead}
                        className="flex items-center gap-1.5 border px-3 py-2 rounded-md text-sm hover:bg-muted"
                    >
                        <CheckCheck className="h-4 w-4" /> Mark All Read
                    </button>
                )}
            </div>

            {isOfficer && (
                <div className="flex gap-2 border-b pb-2">
                    <button
                        onClick={() => setTab('notifications')}
                        className={`px-3 py-1.5 rounded-md text-sm font-medium ${tab === 'notifications' ? 'bg-primary text-primary-foreground' : 'hover:bg-muted'}`}
                    >
                        Notifications ({notifications.length})
                    </button>
                    <button
                        onClick={() => setTab('audit')}
                        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-medium ${tab === 'audit' ? 'bg-primary text-primary-foreground' : 'hover:bg-muted'}`}
                    >
                        <ShieldCheck className="h-4 w-4" /> Audit Log ({auditEvents.length})
                    </button>
                </div>
            )}

            {tab === 'notifications' ? (
                <div className="bg-card border rounded-xl divide-y">
                    {notifications.length === 0 ? (
                        <p className="p-8 text-center text-sm text-muted-foreground">No notifications yet.</p>
                    ) : (
                        notifications.map((n) => (
                            <div key={n.id} className={`p-4 flex items-start justify-between gap-4 ${n.is_read ? 'opacity-70' : 'bg-primary/5'}`}>
                                <div>
                                    <p className="font-medium text-sm">{n.title}</p>
                                    <p className="text-sm text-muted-foreground mt-0.5">{n.message}</p>
                                    <p className="text-xs text-muted-foreground mt-1">{formatDateTime(n.created_at)}</p>
                                </div>
                                {!n.is_read && (
                                    <button onClick={() => markRead(n.id)} className="text-xs text-primary hover:underline shrink-0">
                                        Mark read
                                    </button>
                                )}
                            </div>
                        ))
                    )}
                </div>
            ) : (
                <div className="bg-card border rounded-xl divide-y">
                    {auditEvents.length === 0 ? (
                        <p className="p-8 text-center text-sm text-muted-foreground">No audit events recorded yet.</p>
                    ) : (
                        auditEvents.map((ev) => (
                            <div key={ev.id} className="p-4 text-sm flex items-start justify-between gap-4">
                                <div>
                                    <span className="font-mono text-xs px-2 py-0.5 rounded bg-muted mr-2">{ev.action}</span>
                                    <span className="font-medium">{ev.resource_type} #{ev.resource_id}</span>
                                    {ev.reason && <p className="text-xs text-muted-foreground mt-1">Reason: {ev.reason}</p>}
                                </div>
                                <div className="text-xs text-muted-foreground text-right shrink-0">
                                    <div>Actor #{ev.actor_id} ({ev.actor_role})</div>
                                    <div>{formatDateTime(ev.created_at)}</div>
                                </div>
                            </div>
                        ))
                    )}
                </div>
            )}
        </div>
    );
}

