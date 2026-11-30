import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { formatDateTime } from '@/lib/utils';
import {
    AlertTriangle,
    BarChart3,
    Brain,
    Building2,
    CheckCircle,
    Clock,
    FolderKanban,
    MessageSquare,
    Shield,
    TrendingUp,
    Trophy,
    Users,
} from 'lucide-react';

interface DashboardSummary {
    stats: {
        total_feedback: number;
        active_citizens: number;
        response_rate: string;
        resolved_count: number;
    };
    feedback_by_type: Array<{ name: string; value: number; color: string }>;
    sentiment_distribution: Array<{ name: string; value: number; color: string }>;
    location_distribution: Array<{ name: string; value: number; color: string }>;
    recent_feedback: Array<{
        id: number;
        title: string;
        type: string;
        created_at: string;
        user: { name: string };
        votes: number;
        comments: number;
        status: string;
        department: string;
    }>;
}

interface AdminDashboardSummary {
    total_users: number;
    total_citizens: number;
    total_admins: number;
    total_feedback: number;
    analyzed_feedback: number;
    pending_feedback: number;
    resolved_feedback: number;
    high_critical_feedback: number;
    active_organizations: number;
    active_challenges: number;
    active_projects: number;
}

const statusColors: Record<string, string> = {
    'Under Review': 'bg-yellow-100 text-yellow-800',
    'In Progress': 'bg-blue-100 text-blue-800',
    Resolved: 'bg-green-100 text-green-800',
    Implemented: 'bg-purple-100 text-purple-800',
    Rejected: 'bg-red-100 text-red-800',
};

export default function DashboardPage() {
    const { user } = useAuthStore();
    const isAdmin = user?.role === 'admin';
    const [data, setData] = useState<DashboardSummary | null>(null);
    const [adminData, setAdminData] = useState<AdminDashboardSummary | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const requests: Promise<unknown>[] = [
            api.get<DashboardSummary>('/api/v1/dashboard/summary').then((r) => setData(r.data)),
        ];
        if (isAdmin) {
            requests.push(
                api.get<AdminDashboardSummary>('/api/v1/dashboard/admin-summary').then((r) => setAdminData(r.data))
            );
        }
        Promise.allSettled(requests).finally(() => setLoading(false));
    }, [isAdmin]);

    if (loading) {
        return (
            <div className="p-8 flex items-center justify-center h-full">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
            </div>
        );
    }

    const stats = data?.stats;

    return (
        <div className="p-4 sm:p-8 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                    <h1 className="text-2xl font-bold flex items-center gap-2">
                        {isAdmin && <Shield className="h-6 w-6 text-purple-600" />}
                        {isAdmin ? 'Admin Dashboard' : 'Dashboard'}
                    </h1>
                    <p className="text-muted-foreground text-sm">
                        {user?.name ? `Welcome back, ${user.name}!` : 'Welcome.'}
                        {isAdmin ? ' Platform-wide governance overview.' : ' Track community feedback and report issues.'}
                    </p>
                </div>
                {!isAdmin && (
                    <Link
                        to="/feedback"
                        className="bg-primary text-primary-foreground px-4 py-2 rounded-md text-sm font-medium hover:bg-primary/90"
                    >
                        Submit Feedback
                    </Link>
                )}
            </div>

            {isAdmin && adminData ? (
                <>
                    {/* Admin platform-wide stats */}
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                        {[
                            {
                                label: 'Registered Users',
                                value: adminData.total_users,
                                sub: `${adminData.total_citizens} citizens · ${adminData.total_admins} admins`,
                                icon: Users,
                                color: 'text-blue-600',
                            },
                            {
                                label: 'Total Feedback',
                                value: adminData.total_feedback,
                                sub: `${adminData.analyzed_feedback} analyzed · ${adminData.pending_feedback} pending`,
                                icon: MessageSquare,
                                color: 'text-indigo-600',
                            },
                            {
                                label: 'Resolved Feedback',
                                value: adminData.resolved_feedback,
                                sub: `${adminData.high_critical_feedback} high/critical urgency`,
                                icon: CheckCircle,
                                color: 'text-emerald-600',
                            },
                            {
                                label: 'Innovation Ecosystem',
                                value: adminData.active_organizations,
                                sub: `${adminData.active_challenges} challenges · ${adminData.active_projects} projects`,
                                icon: Building2,
                                color: 'text-purple-600',
                            },
                        ].map(({ label, value, sub, icon: Icon, color }) => (
                            <div key={label} className="bg-card border rounded-xl p-5">
                                <div className="flex items-center justify-between mb-3">
                                    <span className="text-sm text-muted-foreground">{label}</span>
                                    <Icon className={`h-5 w-5 ${color}`} />
                                </div>
                                <div className="text-2xl font-bold">{value.toLocaleString()}</div>
                                <p className="text-xs text-muted-foreground mt-1">{sub}</p>
                            </div>
                        ))}
                    </div>

                    {/* Quick Admin Links */}
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                        {[
                            { to: '/analytics', label: 'AI Analytics', icon: Brain },
                            { to: '/admin/users', label: 'User Management', icon: Users },
                            { to: '/challenges', label: 'Challenges', icon: Trophy },
                            { to: '/projects', label: 'Projects & IRL', icon: FolderKanban },
                        ].map(({ to, label, icon: Icon }) => (
                            <Link
                                key={to}
                                to={to}
                                className="bg-card border rounded-xl p-4 flex items-center gap-3 hover:border-primary/40 transition-colors text-sm font-medium"
                            >
                                <Icon className="h-4 w-4 text-primary shrink-0" />
                                <span>{label}</span>
                            </Link>
                        ))}
                    </div>
                </>
            ) : (
                /* Citizen Stats grid */
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                    {[
                        { label: 'Total Feedback', value: stats?.total_feedback ?? 0, icon: MessageSquare, color: 'text-blue-600' },
                        { label: 'Active Citizens', value: stats?.active_citizens ?? 0, icon: Users, color: 'text-green-600' },
                        { label: 'Response Rate', value: stats?.response_rate ?? '0%', icon: TrendingUp, color: 'text-purple-600' },
                        { label: 'Resolved', value: stats?.resolved_count ?? 0, icon: CheckCircle, color: 'text-emerald-600' },
                    ].map(({ label, value, icon: Icon, color }) => (
                        <div key={label} className="bg-card border rounded-xl p-5">
                            <div className="flex items-center justify-between mb-3">
                                <span className="text-sm text-muted-foreground">{label}</span>
                                <Icon className={`h-5 w-5 ${color}`} />
                            </div>
                            <div className="text-2xl font-bold">{value}</div>
                        </div>
                    ))}
                </div>
            )}

            {/* Feedback by type */}
            {data?.feedback_by_type && data.feedback_by_type.length > 0 && (
                <div className="bg-card border rounded-xl p-6">
                    <h2 className="font-semibold mb-4 flex items-center gap-2">
                        <BarChart3 className="h-4 w-4" /> Feedback by Type
                    </h2>
                    <div className="flex flex-wrap gap-3">
                        {data.feedback_by_type.map((item) => (
                            <div key={item.name} className="flex items-center gap-2 bg-muted/50 rounded-lg px-3 py-2">
                                <span
                                    className="w-3 h-3 rounded-full"
                                    style={{ backgroundColor: item.color }}
                                />
                                <span className="text-sm font-medium">{item.name}</span>
                                <span className="text-sm text-muted-foreground">({item.value})</span>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Recent feedback */}
            <div className="bg-card border rounded-xl p-6">
                <h2 className="font-semibold mb-4 flex items-center gap-2">
                    <Clock className="h-4 w-4" /> Recent Feedback
                </h2>
                {!data?.recent_feedback?.length ? (
                    <p className="text-muted-foreground text-sm">No feedback yet.</p>
                ) : (
                    <div className="divide-y">
                        {data.recent_feedback.map((fb) => (
                            <div key={fb.id} className="py-3 flex items-start justify-between gap-4">
                                <div className="flex-1 min-w-0">
                                    <p className="font-medium text-sm truncate">{fb.title}</p>
                                    <p className="text-xs text-muted-foreground mt-0.5">
                                        {fb.user.name} · {fb.department} · {formatDateTime(fb.created_at)}
                                    </p>
                                </div>
                                <span
                                    className={`text-xs px-2 py-1 rounded-full font-medium whitespace-nowrap ${
                                        statusColors[fb.status] ?? 'bg-gray-100 text-gray-800'
                                    }`}
                                >
                                    {fb.status}
                                </span>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* Sentiment distribution */}
            {data?.sentiment_distribution && data.sentiment_distribution.length > 0 && (
                <div className="bg-card border rounded-xl p-6">
                    <h2 className="font-semibold mb-4 flex items-center gap-2">
                        <AlertTriangle className="h-4 w-4" /> Sentiment Distribution
                    </h2>
                    <div className="space-y-3">
                        {data.sentiment_distribution.map((item) => (
                            <div key={item.name} className="flex items-center gap-3">
                                <span className="text-sm w-20 text-muted-foreground">{item.name}</span>
                                <div className="flex-1 bg-muted rounded-full h-2">
                                    <div
                                        className="h-2 rounded-full"
                                        style={{ width: `${item.value}%`, backgroundColor: item.color }}
                                    />
                                </div>
                                <span className="text-sm font-medium w-10 text-right">{item.value}%</span>
                            </div>
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
}
