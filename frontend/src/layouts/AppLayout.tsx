import { Suspense, useEffect, useState } from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import api, { invalidateApiCache } from '@/services/api';
import { useAuthStore } from '@/store/auth';
import { cn } from '@/lib/utils';
import { FixoraAIDrawer } from '@/components/FixoraAIDrawer';
import { LogoMark } from '@/components/landing/art';
import {
    LayoutDashboard,
    MessageSquare,
    BarChart3,
    Map,
    Bot,
    Settings,
    Layers,
    Trophy,
    Target,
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
    ChevronRight,
    Folder,
    FolderOpen,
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
    { href: '/community-analytics', label: 'Analytics', icon: BarChart3 },
];

const adminNavItems: NavItem[] = [
    { href: '/analytics', label: 'Admin AI Analytics', icon: BarChart3 },
    { href: '/clusters', label: 'Clusters', icon: Layers },
    { href: '/challenges', label: 'Challenges', icon: Trophy },
    { href: '/matching', label: 'Smart Matching', icon: Target },
    { href: '/universities', label: 'Partners', icon: GraduationCap },
    { href: '/projects', label: 'Projects & IRL', icon: FolderKanban },
    { href: '/admin/group-verifications', label: 'Group Verifications', icon: Shield },
    { href: '/admin/users', label: 'User Management', icon: UserCog },
];

const ROUTE_PRELOADERS: Record<string, () => Promise<unknown>> = {
    '/dashboard': () => import('@/pages/Dashboard'),
    '/feedback': () => import('@/pages/Feedback/Index'),
    '/groups': () => import('@/pages/Groups/Index'),
    '/community-projects': () => import('@/pages/CommunityProjects/Index'),
    '/volunteer': () => import('@/pages/Volunteer'),
    '/map': () => import('@/pages/Map'),
    '/community-analytics': () => import('@/pages/CommunityAnalytics'),
    '/analytics': () => import('@/pages/Analytics'),
    '/clusters': () => import('@/pages/Clusters'),
    '/challenges': () => import('@/pages/Challenges'),
    '/matching': () => import('@/pages/Matching'),
    '/universities': () => import('@/pages/Universities'),
    '/projects': () => import('@/pages/Projects'),
    '/admin/group-verifications': () => import('@/pages/AdminGroupVerifications'),
    '/admin/users': () => import('@/pages/AdminUsers'),
    '/notifications': () => import('@/pages/Notifications'),
    '/chat': () => import('@/pages/Chat'),
    '/settings/profile': () => import('@/pages/settings/Profile'),
    '/settings/password': () => import('@/pages/settings/Password'),
};

const preloadedRoutes = new Set<string>();

function preloadRoute(href: string): void {
    if (preloadedRoutes.has(href)) return;
    const loader = ROUTE_PRELOADERS[href];
    if (loader) {
        preloadedRoutes.add(href);
        void loader();
    }
}

function isRouteActive(pathname: string, href: string): boolean {
    return pathname === href || pathname.startsWith(href + '/');
}

export default function AppLayout() {
    const { user, setToken } = useAuthStore();
    const location = useLocation();
    const displayName = user?.name || 'Guest';
    const isAdmin = user?.role === 'admin';

    const [collapsed, setCollapsed] = useState(false);
    const [mobileOpen, setMobileOpen] = useState(false);
    const [workspaceOpen, setWorkspaceOpen] = useState(true);
    const [adminOpen, setAdminOpen] = useState(true);
    const [helpOpen, setHelpOpen] = useState(false);
    const [aiDrawerOpen, setAiDrawerOpen] = useState(false);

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
            invalidateApiCache();
            setToken(null);
            window.location.replace('/');
        }
    };

    const renderNavContent = (isMobileDrawer: boolean) => {
        const isCompact = !isMobileDrawer && collapsed;

        return (
            <div
                className={cn(
                    'flex h-full flex-col overflow-hidden bg-white/95 text-slate-700 backdrop-blur-md',
                    isMobileDrawer
                        ? 'rounded-r-3xl border-r border-blue-100/90'
                        : 'rounded-3xl border border-blue-100/90 shadow-[0_12px_36px_-14px_rgba(30,64,175,0.18)]'
                )}
            >
                {/* Brand + Collapse Toggle */}
                <div
                    className={cn(
                        'flex h-16 shrink-0 items-center border-b border-blue-100/80 px-4',
                        isCompact ? 'justify-center' : 'justify-between'
                    )}
                >
                    <Link
                        to="/dashboard"
                        className="flex items-center gap-2.5 overflow-hidden"
                        title="Fixora Home"
                    >
                        <LogoMark className="h-8 w-8 shrink-0 text-blue-600" />
                        {!isCompact && (
                            <div className="min-w-0">
                                <span className="block font-serif text-2xl leading-none tracking-tight text-blue-950">
                                    fixora
                                </span>
                                <span className="mt-0.5 block text-[10px] font-medium uppercase tracking-wider text-slate-500">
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
                            className="rounded-xl p-1.5 text-slate-500 hover:bg-blue-50 hover:text-blue-900"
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
                                className="rounded-xl p-1.5 text-slate-400 transition-colors hover:bg-blue-50 hover:text-blue-900"
                            >
                                <PanelLeftClose className="h-4 w-4" />
                            </button>
                        )
                    )}
                </div>

                {isCompact && !isMobileDrawer && (
                    <div className="flex justify-center border-b border-blue-100/80 py-2">
                        <button
                            type="button"
                            onClick={() => setCollapsed(false)}
                            aria-label="Expand sidebar"
                            title="Expand sidebar"
                            className="rounded-xl p-1.5 text-slate-400 transition-colors hover:bg-blue-50 hover:text-blue-900"
                        >
                            <PanelLeftOpen className="h-4 w-4" />
                        </button>
                    </div>
                )}

                {/* Scrollable Main + Admin Navigation */}
                <div className="flex-1 overflow-y-auto px-3 py-4">
                    {/* Workspace Folder Group */}
                    <div>
                        {!isCompact ? (
                            <button
                                type="button"
                                onClick={() => setWorkspaceOpen((v) => !v)}
                                className={cn(
                                    'mb-1.5 flex w-full items-center justify-between rounded-2xl px-3 py-2 text-xs font-semibold transition-colors',
                                    mainNavItems.some((item) => isRouteActive(location.pathname, item.href))
                                        ? 'bg-blue-600 text-white shadow-sm shadow-blue-600/20'
                                        : 'bg-blue-50/70 text-blue-950 hover:bg-blue-100/70'
                                )}
                            >
                                <span className="flex items-center gap-2.5">
                                    {workspaceOpen ? (
                                        <FolderOpen className="h-4 w-4 shrink-0" />
                                    ) : (
                                        <Folder className="h-4 w-4 shrink-0" />
                                    )}
                                    <span>Workspace</span>
                                </span>
                                {workspaceOpen ? (
                                    <ChevronDown className="h-3.5 w-3.5 shrink-0" />
                                ) : (
                                    <ChevronRight className="h-3.5 w-3.5 shrink-0" />
                                )}
                            </button>
                        ) : null}

                        {(workspaceOpen || isCompact) && (
                            <nav
                                aria-label="Main navigation"
                                className={cn(
                                    'space-y-0.5',
                                    !isCompact && 'ml-4 border-l-[1.5px] border-slate-400/80 pl-3 pt-1'
                                )}
                            >
                                {mainNavItems.map(({ href, label, icon: Icon }) => {
                                    const active = isRouteActive(location.pathname, href);
                                    return (
                                        <Link
                                            key={href}
                                            to={href}
                                            title={isCompact ? label : undefined}
                                            onMouseEnter={() => preloadRoute(href)}
                                            onFocus={() => preloadRoute(href)}
                                            className={cn(
                                                'group relative flex items-center justify-between gap-2 rounded-xl px-3 py-2 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-blue-600',
                                                isCompact && 'justify-center rounded-full px-2 py-2.5',
                                                active
                                                    ? 'bg-blue-50 text-blue-700 font-semibold'
                                                    : 'text-slate-600 hover:bg-blue-50/70 hover:text-blue-950'
                                            )}
                                        >
                                            {!isCompact && (
                                                <span
                                                    aria-hidden="true"
                                                    className="pointer-events-none absolute -left-3 top-1/2 h-3 w-2.5 -translate-y-full rounded-bl-lg border-b-[1.5px] border-l-[1.5px] border-slate-400/80"
                                                />
                                            )}
                                            <span className="flex min-w-0 items-center gap-2.5">
                                                <Icon className="h-4 w-4 shrink-0" />
                                                {!isCompact && <span className="truncate">{label}</span>}
                                            </span>
                                            {!isCompact && (
                                                <ChevronRight
                                                    className={cn(
                                                        'h-3.5 w-3.5 shrink-0 transition-opacity',
                                                        active
                                                            ? 'text-blue-700 opacity-100'
                                                            : 'text-slate-600 opacity-0 group-hover:opacity-100'
                                                    )}
                                                />
                                            )}
                                        </Link>
                                    );
                                })}
                            </nav>
                        )}
                    </div>

                    {isAdmin && (
                        <div className="mt-4 border-t border-blue-100/80 pt-4">
                            {!isCompact ? (
                                <button
                                    type="button"
                                    onClick={() => setAdminOpen((v) => !v)}
                                    className={cn(
                                        'mb-1.5 flex w-full items-center justify-between rounded-2xl px-3 py-2 text-xs font-semibold transition-colors',
                                        adminNavItems.some((item) => isRouteActive(location.pathname, item.href))
                                            ? 'bg-blue-600 text-white shadow-sm shadow-blue-600/20'
                                            : 'text-slate-700 hover:bg-blue-50/80 hover:text-blue-950'
                                    )}
                                >
                                    <span className="flex items-center gap-2.5">
                                        {adminOpen ? (
                                            <FolderOpen className="h-4 w-4 shrink-0" />
                                        ) : (
                                            <Folder className="h-4 w-4 shrink-0" />
                                        )}
                                        <span>Administration</span>
                                    </span>
                                    {adminOpen ? (
                                        <ChevronDown className="h-3.5 w-3.5 shrink-0" />
                                    ) : (
                                        <ChevronRight className="h-3.5 w-3.5 shrink-0" />
                                    )}
                                </button>
                            ) : (
                                <div className="mb-2 text-center text-[10px] font-semibold uppercase text-slate-400">
                                    Adm
                                </div>
                            )}

                            {(adminOpen || isCompact) && (
                                <nav
                                    aria-label="Admin navigation"
                                    className={cn(
                                        'space-y-0.5',
                                        !isCompact && 'ml-4 border-l border-blue-200/80 pl-3 pt-1'
                                    )}
                                >
                                    {adminNavItems.map(({ href, label, icon: Icon }) => {
                                        const active = isRouteActive(location.pathname, href);
                                        return (
                                            <Link
                                                key={href}
                                                to={href}
                                                title={isCompact ? label : undefined}
                                                onMouseEnter={() => preloadRoute(href)}
                                                onFocus={() => preloadRoute(href)}
                                                className={cn(
                                                    'group relative flex items-center justify-between gap-2 rounded-xl px-3 py-1.5 text-xs font-medium transition-colors',
                                                    isCompact && 'justify-center rounded-full px-2 py-2',
                                                    active
                                                        ? 'bg-blue-50 text-blue-700 font-semibold'
                                                        : 'text-slate-600 hover:bg-blue-50/70 hover:text-blue-950'
                                                )}
                                            >
                                                {!isCompact && (
                                                    <span
                                                        aria-hidden="true"
                                                        className="pointer-events-none absolute -left-3 top-1/2 h-3 w-2.5 -translate-y-full rounded-bl-lg border-b-[1.5px] border-l-[1.5px] border-slate-400/80"
                                                    />
                                                )}
                                                <span className="flex min-w-0 items-center gap-2.5">
                                                    <Icon className="h-4 w-4 shrink-0" />
                                                    {!isCompact && <span className="truncate">{label}</span>}
                                                </span>
                                                {!isCompact && (
                                                    <ChevronRight
                                                        className={cn(
                                                            'h-3 w-3 shrink-0 transition-opacity',
                                                            active
                                                                ? 'text-blue-600 opacity-100'
                                                                : 'text-slate-400 opacity-0 group-hover:opacity-100'
                                                        )}
                                                    />
                                                )}
                                            </Link>
                                        );
                                    })}
                                </nav>
                            )}
                        </div>
                    )}
                </div>

                {/* Bottom Navigation */}
                <div className="shrink-0 space-y-0.5 border-t border-blue-100/80 px-3 py-2">
                    <Link
                        to="/settings/profile"
                        title={isCompact ? 'My Profile' : undefined}
                        className={cn(
                            'flex items-center gap-2.5 rounded-xl px-3 py-1.5 text-xs font-medium transition-colors',
                            isCompact && 'justify-center px-2',
                            isRouteActive(location.pathname, '/settings/profile')
                                ? 'bg-blue-600 text-white shadow-sm shadow-blue-600/25'
                                : 'text-slate-700 hover:bg-blue-50/90 hover:text-blue-950'
                        )}
                    >
                        <UserRound className="h-3.5 w-3.5 shrink-0" />
                        {!isCompact && <span className="truncate">My Profile</span>}
                    </Link>

                    <Link
                        to="/settings/password"
                        title={isCompact ? 'Settings' : undefined}
                        className={cn(
                            'flex items-center gap-2.5 rounded-xl px-3 py-1.5 text-xs font-medium transition-colors',
                            isCompact && 'justify-center px-2',
                            isRouteActive(location.pathname, '/settings/password')
                                ? 'bg-blue-600 text-white shadow-sm shadow-blue-600/25'
                                : 'text-slate-700 hover:bg-blue-50/90 hover:text-blue-950'
                        )}
                    >
                        <Settings className="h-3.5 w-3.5 shrink-0" />
                        {!isCompact && <span className="truncate">Settings</span>}
                    </Link>

                    <button
                        type="button"
                        onClick={() => setHelpOpen(true)}
                        title={isCompact ? 'Help & Support' : undefined}
                        className={cn(
                            'flex w-full items-center gap-2.5 rounded-xl px-3 py-1.5 text-xs font-medium text-slate-700 transition-colors hover:bg-blue-50/90 hover:text-blue-950',
                            isCompact && 'justify-center px-2'
                        )}
                    >
                        <HelpCircle className="h-3.5 w-3.5 shrink-0" />
                        {!isCompact && <span className="truncate">Help & Support</span>}
                    </button>

                    <button
                        type="button"
                        onClick={handleLogout}
                        title={isCompact ? 'Logout' : undefined}
                        className={cn(
                            'flex w-full items-center gap-2.5 rounded-xl px-3 py-1.5 text-xs font-medium text-rose-700 transition-colors hover:bg-rose-50',
                            isCompact && 'justify-center px-2'
                        )}
                    >
                        <LogOut className="h-3.5 w-3.5 shrink-0" />
                        {!isCompact && <span className="truncate">Logout</span>}
                    </button>
                </div>
            </div>
        );
    };

    return (
        <div className="fixora-workspace-bg flex min-h-screen text-slate-900">
            {/* Desktop Persistent Left Sidebar */}
            <aside
                className={cn(
                    'hidden shrink-0 transition-[width] duration-200 lg:sticky lg:top-0 lg:block lg:h-screen lg:py-3 lg:pl-3',
                    collapsed ? 'w-[5.5rem]' : 'w-[17rem]'
                )}
            >
                {renderNavContent(false)}
            </aside>

            {/* Mobile Slide-Out Drawer */}
            {mobileOpen && (
                <div className="fixed inset-0 z-50 flex lg:hidden">
                    <div
                        className="fixed inset-0 bg-blue-950/30 backdrop-blur-xs"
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
                {/* Compact Mobile Top Bar */}
                <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-blue-100/80 bg-white/85 px-4 backdrop-blur-md sm:px-6 lg:hidden">
                    <div className="flex items-center gap-3">
                        <button
                            type="button"
                            onClick={() => setMobileOpen(true)}
                            aria-label="Open navigation menu"
                            className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-blue-100 bg-white text-blue-950 hover:bg-blue-50"
                        >
                            <Menu className="h-5 w-5" />
                        </button>
                        <Link to="/dashboard" className="flex items-center gap-2">
                            <LogoMark className="h-7 w-7 text-blue-600" />
                            <span className="font-serif text-xl text-blue-950">fixora</span>
                        </Link>
                    </div>

                    <div className="flex items-center gap-2">
                        <Link
                            to="/notifications"
                            aria-label="Notifications"
                            className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-blue-100 bg-white text-slate-600 hover:bg-blue-50"
                        >
                            <Bell className="h-4 w-4" />
                        </Link>
                        <Link
                            to="/settings/profile"
                            aria-label="My Profile"
                            className="flex h-8 w-8 items-center justify-center rounded-full bg-blue-600 text-xs font-semibold text-white"
                        >
                            {displayName.charAt(0).toUpperCase()}
                        </Link>
                    </div>
                </header>

                {/* Single Main Content Scroll Area */}
                <main className="min-w-0 flex-1">
                    <Suspense
                        fallback={
                            <div className="mx-auto max-w-7xl space-y-4 p-6">
                                <div className="h-8 w-52 animate-pulse rounded-xl bg-blue-100/70" />
                                <div className="grid gap-4 sm:grid-cols-3">
                                    <div className="h-28 animate-pulse rounded-2xl bg-white/80" />
                                    <div className="h-28 animate-pulse rounded-2xl bg-white/80" />
                                    <div className="h-28 animate-pulse rounded-2xl bg-white/80" />
                                </div>
                                <div className="h-64 animate-pulse rounded-3xl bg-white/80" />
                            </div>
                        }
                    >
                        <Outlet />
                    </Suspense>
                </main>
            </div>

            {/* Help & Support Modal */}
            {helpOpen && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-blue-950/35 p-4 backdrop-blur-xs">
                    <div className="w-full max-w-md rounded-3xl border border-white/85 bg-white p-6 shadow-2xl">
                        <div className="flex items-center justify-between">
                            <h2 className="font-serif text-2xl text-blue-950">Help & Support</h2>
                            <button
                                type="button"
                                onClick={() => setHelpOpen(false)}
                                aria-label="Close help dialog"
                                className="rounded-full p-1.5 text-slate-400 hover:bg-blue-50 hover:text-blue-900"
                            >
                                <X className="h-4 w-4" />
                            </button>
                        </div>
                        <p className="mt-2 text-sm text-slate-600">
                            Need assistance navigating Fixora or reporting a civic issue?
                        </p>
                        <div className="mt-4 space-y-2.5 text-sm text-slate-700">
                            <div className="rounded-2xl border border-blue-100 bg-blue-50/50 p-3.5">
                                <p className="font-semibold text-blue-950">Report & Track Issues</p>
                                <p className="mt-0.5 text-xs text-slate-600">
                                    Use the <strong>Issues</strong> workspace to submit public or private reports, upvote community concerns, and follow updates.
                                </p>
                            </div>
                            <div className="rounded-2xl border border-blue-100 bg-blue-50/50 p-3.5">
                                <p className="font-semibold text-blue-950">Ask Fixora AI</p>
                                <p className="mt-0.5 text-xs text-slate-600">
                                    Open the <strong>AI Assistant</strong> to explore local civic trends or draft project plans.
                                </p>
                            </div>
                        </div>
                        <div className="mt-5 flex justify-end gap-2">
                            <Link
                                to="/chat"
                                onClick={() => setHelpOpen(false)}
                                className="rounded-full bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
                            >
                                Open AI Assistant
                            </Link>
                            <button
                                type="button"
                                onClick={() => setHelpOpen(false)}
                                className="rounded-full border border-blue-200 px-4 py-2 text-xs font-medium text-blue-950 hover:bg-blue-50"
                            >
                                Close
                            </button>
                        </div>
                    </div>
                </div>
            )}
            {/* Floating Notion AI-style Fixora AI Launcher */}
            {!aiDrawerOpen && (
                <div className="group fixed bottom-5 right-5 z-40">
                    <div className="pointer-events-none absolute bottom-full right-0 mb-2.5 w-52 translate-y-1 rounded-xl border border-slate-200 bg-white px-3 py-2 text-left opacity-0 shadow-lg transition-all duration-150 group-hover:translate-y-0 group-hover:opacity-100 group-focus-within:translate-y-0 group-focus-within:opacity-100">
                        <div className="text-xs font-semibold text-slate-900">Ask Fixora AI</div>
                        <div className="text-[11px] text-slate-500">Ask, search, or make anything</div>
                    </div>
                    <button
                        type="button"
                        onClick={() => setAiDrawerOpen(true)}
                        aria-label="Ask Fixora AI"
                        className="flex h-12 w-12 items-center justify-center rounded-full border-[3px] border-black bg-white p-1.5 shadow-xl ring-1 ring-black/80 transition-all duration-150 hover:scale-105 hover:shadow-2xl focus:outline-none focus:ring-2 focus:ring-black focus:ring-offset-2 active:scale-95"
                    >
                        <img
                            src="/logo.png"
                            alt="Fixora AI"
                            className="h-full w-full rounded-full object-contain"
                        />
                    </button>
                </div>
            )}

            <FixoraAIDrawer open={aiDrawerOpen} onClose={() => setAiDrawerOpen(false)} />
        </div>
    );
}
