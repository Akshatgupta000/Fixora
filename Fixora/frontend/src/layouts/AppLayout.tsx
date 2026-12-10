import { useEffect, useState } from 'react';
import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { cn } from '@/lib/utils';
import {
    LayoutDashboard,
    MessageSquare,
    BarChart3,
    Map,
    Bot,
    Settings,
    Layers,
    Trophy,
    Sparkles,
    GraduationCap,
    FolderKanban,
    Bell,
    LogOut,
    UserCog,
    Menu,
    X,
    Shield,
    Users,
    HandHelping,
    PanelLeftClose,
    PanelLeftOpen,
    UserRound,
    HelpCircle,
    ChevronDown,
} from 'lucide-react';

interface NavItem {
    href: string;
    label: string;
    icon: React.ComponentType<{ className?: string }>;
}

const mainNavItems: NavItem[] = [
    { href: '/dashboard', label: 'Home', icon: LayoutDashboard },
    { href: '/feedback', label: 'Issues', icon: MessageSquare },
    { href: '/groups', label: 'Communities', icon: Users },
    { href: '/community-projects', label: 'Projects', icon: FolderKanban },
    { href: '/volunteer', label: 'Volunteer', icon: HandHelping },
    { href: '/map', label: 'Map', icon: Map },
    { href: '/chat', label: 'AI Assistant', icon: Bot },
    { href: '/community-analytics', label: 'Analytics', icon: BarChart3 },
];

const adminNavItems: NavItem[] = [
    { href: '/analytics', label: 'Admin AI Analytics', icon: BarChart3 },
    { href: '/clusters', label: 'Clusters', icon: Layers },
    { href: '/challenges', label: 'Challenges', icon: Trophy },
    { href: '/matching', label: 'Smart Matching', icon: Sparkles },
    { href: '/universities', label: 'Partners', icon: GraduationCap },
    { href: '/projects', label: 'Projects & IRL', icon: FolderKanban },
    { href: '/admin/group-verifications', label: 'Group Verifications', icon: Shield },
    { href: '/admin/users', label: 'User Management', icon: UserCog },
];

function isRouteActive(pathname: string, href: string): boolean {
    return pathname === href || pathname.startsWith(href + '/');
}

export default function AppLayout() {
    const { user, logout } = useAuthStore();
    const location = useLocation();
    const navigate = useNavigate();
    const displayName = user?.name || 'Guest';
    const isAdmin = user?.role === 'admin';

    const [collapsed, setCollapsed] = useState(false);
    const [mobileOpen, setMobileOpen] = useState(false);
    const [adminOpen, setAdminOpen] = useState(true);
    const [helpOpen, setHelpOpen] = useState(false);

    useEffect(() => {
        setMobileOpen(false);
    }, [location.pathname]);

    useEffect(() => {
        const handleKeyDown = (e: KeyboardEvent) => {
            if (e.key === 'Escape') {
                setMobileOpen(false);
                setHelpOpen(false);
            }
        };
        document.addEventListener('keydown', handleKeyDown);
        return () => document.removeEventListener('keydown', handleKeyDown);
    }, []);

    const handleLogout = async () => {
        try {
            await api.post('/api/v1/auth/logout');
        } catch {
            // Clear local auth state even if network fails
        } finally {
            navigate('/', { replace: true });
            logout();
        }
    };

    const renderNavContent = (isMobileDrawer: boolean) => {
        const isCompact = !isMobileDrawer && collapsed;

        return (
            <div className="flex h-full flex-col bg-[#0F172A] text-slate-200">
                {/* Brand + Collapse Toggle */}
                <div
                    className={cn(
                        'flex h-16 shrink-0 items-center border-b border-white/10 px-4',
                        isCompact ? 'justify-center' : 'justify-between'
                    )}
                >
                    <Link
                        to="/dashboard"
                        className="flex items-center gap-2.5 overflow-hidden"
                        title="Fixora Home"
                    >
                        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-violet-600 text-sm font-bold text-white shadow-sm">
                            F
                        </div>
                        {!isCompact && (
                            <div className="min-w-0">
                                <span className="block font-serif text-xl leading-none tracking-tight text-white">
                                    Fixora
                                </span>
                                <span className="mt-0.5 block text-[10px] font-medium uppercase tracking-wider text-slate-400">
                                    Civic Workspace
                                </span>
                            </div>
                        )}
                    </Link>

                    {isMobileDrawer ? (
                        <button
                            type="button"
                            onClick={() => setMobileOpen(false)}
                            aria-label="Close navigation menu"
                            className="rounded-lg p-1.5 text-slate-400 hover:bg-white/10 hover:text-white"
                        >
                            <X className="h-5 w-5" />
                        </button>
                    ) : (
                        !isCompact && (
                            <button
                                type="button"
                                onClick={() => setCollapsed(true)}
                                aria-label="Collapse sidebar"
                                title="Collapse sidebar"
                                className="rounded-lg p-1.5 text-slate-400 transition-colors hover:bg-white/10 hover:text-white"
                            >
                                <PanelLeftClose className="h-4 w-4" />
                            </button>
                        )
                    )}
                </div>

                {isCompact && !isMobileDrawer && (
                    <div className="flex justify-center border-b border-white/10 py-2">
                        <button
                            type="button"
                            onClick={() => setCollapsed(false)}
                            aria-label="Expand sidebar"
                            title="Expand sidebar"
                            className="rounded-lg p-1.5 text-slate-400 transition-colors hover:bg-white/10 hover:text-white"
                        >
                            <PanelLeftOpen className="h-4 w-4" />
                        </button>
                    </div>
                )}

                {/* Scrollable Main + Admin Navigation */}
                <div className="flex-1 overflow-y-auto px-3 py-4">
                    {!isCompact && (
                        <p className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                            Workspace
                        </p>
                    )}
                    <nav aria-label="Main navigation" className="space-y-1">
                        {mainNavItems.map(({ href, label, icon: Icon }) => {
                            const active = isRouteActive(location.pathname, href);
                            return (
                                <Link
                                    key={href}
                                    to={href}
                                    title={isCompact ? label : undefined}
                                    className={cn(
                                        'flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors',
                                        isCompact && 'justify-center px-2',
                                        active
                                            ? 'bg-violet-600 text-white shadow-sm'
                                            : 'text-slate-300 hover:bg-white/8 hover:text-white'
                                    )}
                                >
                                    <Icon className="h-4 w-4 shrink-0" />
                                    {!isCompact && <span className="truncate">{label}</span>}
                                </Link>
                            );
                        })}
                    </nav>

                    {isAdmin && (
                        <div className="mt-6 border-t border-white/10 pt-4">
                            {!isCompact ? (
                                <button
                                    type="button"
                                    onClick={() => setAdminOpen((v) => !v)}
                                    className="mb-2 flex w-full items-center justify-between px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400 hover:text-slate-200"
                                >
                                    <span>Administration</span>
                                    <ChevronDown
                                        className={cn(
                                            'h-3.5 w-3.5 transition-transform',
                                            adminOpen && 'rotate-180'
                                        )}
                                    />
                                </button>
                            ) : (
                                <div className="mb-2 text-center text-[10px] font-semibold uppercase text-slate-500">
                                    Adm
                                </div>
                            )}

                            {(adminOpen || isCompact) && (
                                <nav aria-label="Admin navigation" className="space-y-1">
                                    {adminNavItems.map(({ href, label, icon: Icon }) => {
                                        const active = isRouteActive(location.pathname, href);
                                        return (
                                            <Link
                                                key={href}
                                                to={href}
                                                title={isCompact ? label : undefined}
                                                className={cn(
                                                    'flex items-center gap-3 rounded-xl px-3 py-2 text-xs font-medium transition-colors',
                                                    isCompact && 'justify-center px-2',
                                                    active
                                                        ? 'bg-violet-600 text-white shadow-sm'
                                                        : 'text-slate-400 hover:bg-white/8 hover:text-white'
                                                )}
                                            >
                                                <Icon className="h-4 w-4 shrink-0" />
                                                {!isCompact && <span className="truncate">{label}</span>}
                                            </Link>
                                        );
                                    })}
                                </nav>
                            )}
                        </div>
                    )}
                </div>

                {/* Bottom Navigation */}
                <div className="shrink-0 border-t border-white/10 px-3 py-3 space-y-1">
                    <Link
                        to="/settings/profile"
                        title={isCompact ? 'My Profile' : undefined}
                        className={cn(
                            'flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium transition-colors',
                            isCompact && 'justify-center px-2',
                            isRouteActive(location.pathname, '/settings/profile')
                                ? 'bg-violet-600 text-white'
                                : 'text-slate-300 hover:bg-white/8 hover:text-white'
                        )}
                    >
                        <UserRound className="h-4 w-4 shrink-0" />
                        {!isCompact && <span className="truncate">My Profile</span>}
                    </Link>

                    <Link
                        to="/settings/password"
                        title={isCompact ? 'Settings' : undefined}
                        className={cn(
                            'flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium transition-colors',
                            isCompact && 'justify-center px-2',
                            isRouteActive(location.pathname, '/settings/password')
                                ? 'bg-violet-600 text-white'
                                : 'text-slate-300 hover:bg-white/8 hover:text-white'
                        )}
                    >
                        <Settings className="h-4 w-4 shrink-0" />
                        {!isCompact && <span className="truncate">Settings</span>}
                    </Link>

                    <button
                        type="button"
                        onClick={() => setHelpOpen(true)}
                        title={isCompact ? 'Help & Support' : undefined}
                        className={cn(
                            'flex w-full items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium text-slate-300 transition-colors hover:bg-white/8 hover:text-white',
                            isCompact && 'justify-center px-2'
                        )}
                    >
                        <HelpCircle className="h-4 w-4 shrink-0" />
                        {!isCompact && <span className="truncate">Help & Support</span>}
                    </button>

                    <button
                        type="button"
                        onClick={handleLogout}
                        title={isCompact ? 'Logout' : undefined}
                        className={cn(
                            'flex w-full items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium text-rose-300 transition-colors hover:bg-rose-500/15 hover:text-rose-200',
                            isCompact && 'justify-center px-2'
                        )}
                    >
                        <LogOut className="h-4 w-4 shrink-0" />
                        {!isCompact && <span className="truncate">Logout</span>}
                    </button>
                </div>
            </div>
        );
    };

    return (
        <div className="flex min-h-screen bg-[#F5F7FB] text-slate-900">
            {/* Desktop Persistent Left Sidebar */}
            <aside
                className={cn(
                    'hidden shrink-0 transition-[width] duration-200 lg:sticky lg:top-0 lg:block lg:h-screen',
                    collapsed ? 'w-20' : 'w-64'
                )}
            >
                {renderNavContent(false)}
            </aside>

            {/* Mobile Slide-Out Drawer */}
            {mobileOpen && (
                <div className="fixed inset-0 z-50 flex lg:hidden">
                    <div
                        className="fixed inset-0 bg-slate-950/50 backdrop-blur-xs"
                        onClick={() => setMobileOpen(false)}
                        aria-hidden="true"
                    />
                    <aside className="relative z-10 h-full w-72 max-w-[85vw] shadow-2xl">
                        {renderNavContent(true)}
                    </aside>
                </div>
            )}

            {/* Right Main Workspace */}
            <div className="flex min-w-0 flex-1 flex-col">
                {/* Compact Mobile / Utility Top Bar */}
                <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-slate-200/80 bg-white/90 px-4 backdrop-blur-md sm:px-6 lg:hidden">
                    <div className="flex items-center gap-3">
                        <button
                            type="button"
                            onClick={() => setMobileOpen(true)}
                            aria-label="Open navigation menu"
                            className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                        >
                            <Menu className="h-5 w-5" />
                        </button>
                        <Link to="/dashboard" className="flex items-center gap-2">
                            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-violet-600 text-xs font-bold text-white">
                                F
                            </div>
                            <span className="font-serif text-lg text-slate-900">Fixora</span>
                        </Link>
                    </div>

                    <div className="flex items-center gap-2">
                        <Link
                            to="/notifications"
                            aria-label="Notifications"
                            className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                        >
                            <Bell className="h-4 w-4" />
                        </Link>
                        <Link
                            to="/settings/profile"
                            aria-label="My Profile"
                            className="flex h-8 w-8 items-center justify-center rounded-full bg-violet-600 text-xs font-semibold text-white"
                        >
                            {displayName.charAt(0).toUpperCase()}
                        </Link>
                    </div>
                </header>

                {/* Single Main Content Scroll Area */}
                <main className="flex-1 min-w-0">
                    <Outlet />
                </main>
            </div>

            {/* Help & Support Modal */}
            {helpOpen && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-xs">
                    <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-xl">
                        <div className="flex items-center justify-between">
                            <h2 className="font-serif text-2xl text-slate-900">Help & Support</h2>
                            <button
                                type="button"
                                onClick={() => setHelpOpen(false)}
                                aria-label="Close help dialog"
                                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                            >
                                <X className="h-4 w-4" />
                            </button>
                        </div>
                        <p className="mt-2 text-sm text-slate-600">
                            Need assistance navigating Fixora or reporting a civic issue?
                        </p>
                        <div className="mt-4 space-y-2.5 text-sm text-slate-700">
                            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
                                <p className="font-semibold text-slate-900">Report & Track Issues</p>
                                <p className="mt-0.5 text-xs text-slate-600">
                                    Use the <strong>Issues</strong> workspace to submit public or private reports, upvote community concerns, and follow updates.
                                </p>
                            </div>
                            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
                                <p className="font-semibold text-slate-900">Ask Fixora AI</p>
                                <p className="mt-0.5 text-xs text-slate-600">
                                    Open the <strong>AI Assistant</strong> to explore local civic trends or draft project plans.
                                </p>
                            </div>
                        </div>
                        <div className="mt-5 flex justify-end gap-2">
                            <Link
                                to="/chat"
                                onClick={() => setHelpOpen(false)}
                                className="rounded-xl bg-violet-600 px-4 py-2 text-xs font-semibold text-white hover:bg-violet-700"
                            >
                                Open AI Assistant
                            </Link>
                            <button
                                type="button"
                                onClick={() => setHelpOpen(false)}
                                className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
                            >
                                Close
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
