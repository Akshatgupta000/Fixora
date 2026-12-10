import { useEffect, useRef, useState } from 'react';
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
    ChevronDown,
    KeyRound,
    Menu,
    X,
    Shield,
    Users,
    HandHelping,
} from 'lucide-react';

const primaryNavItems = [
    { href: '/dashboard', label: 'Home', icon: LayoutDashboard },
    { href: '/feedback', label: 'Issues', icon: MessageSquare },
    { href: '/groups', label: 'Communities', icon: Users },
    { href: '/community-projects', label: 'Projects', icon: FolderKanban },
    { href: '/volunteer', label: 'Volunteer', icon: HandHelping },
    { href: '/map', label: 'Map', icon: Map },
    { href: '/chat', label: 'AI Assistant', icon: Bot },
];

const adminNavItems = [
    { href: '/analytics', label: 'Analytics', icon: BarChart3 },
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

    const [adminMenuOpen, setAdminMenuOpen] = useState(false);
    const [userMenuOpen, setUserMenuOpen] = useState(false);
    const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

    const adminMenuRef = useRef<HTMLDivElement>(null);
    const userMenuRef = useRef<HTMLDivElement>(null);

    // Close menus on route change
    useEffect(() => {
        setAdminMenuOpen(false);
        setUserMenuOpen(false);
        setMobileMenuOpen(false);
    }, [location.pathname]);

    // Close dropdowns on outside click or Escape
    useEffect(() => {
        const handlePointerDown = (e: MouseEvent) => {
            if (adminMenuRef.current && !adminMenuRef.current.contains(e.target as Node)) {
                setAdminMenuOpen(false);
            }
            if (userMenuRef.current && !userMenuRef.current.contains(e.target as Node)) {
                setUserMenuOpen(false);
            }
        };
        const handleKeyDown = (e: KeyboardEvent) => {
            if (e.key === 'Escape') {
                setAdminMenuOpen(false);
                setUserMenuOpen(false);
                setMobileMenuOpen(false);
            }
        };
        document.addEventListener('mousedown', handlePointerDown);
        document.addEventListener('keydown', handleKeyDown);
        return () => {
            document.removeEventListener('mousedown', handlePointerDown);
            document.removeEventListener('keydown', handleKeyDown);
        };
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

    const anyAdminRouteActive = adminNavItems.some((item) => isRouteActive(location.pathname, item.href));

    return (
        <div className="flex h-screen flex-col bg-[#DBEAFE]">
            {/* Floating Rounded Horizontal Top Navigation */}
            <header className="sticky top-0 z-40 px-3 pt-3 sm:px-6 lg:px-8">
                <div className="mx-auto flex h-14 max-w-[1520px] items-center justify-between gap-4 rounded-full border border-white/80 bg-white/95 px-4 shadow-[0_10px_30px_-10px_rgba(30,64,175,0.18)] backdrop-blur-md sm:px-6">
                    {/* Left: Brand */}
                    <Link to="/dashboard" className="flex shrink-0 items-center gap-2.5">
                        <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-blue-700 text-sm font-bold text-white shadow-xs">
                            F
                        </div>
                        <span className="font-serif text-xl tracking-tight text-blue-950">Fixora</span>
                    </Link>

                    {/* Center: Primary Navigation (Desktop) */}
                    <nav aria-label="Main navigation" className="hidden items-center gap-1 md:flex">
                        {primaryNavItems.map(({ href, label, icon: Icon }) => {
                            const active = isRouteActive(location.pathname, href);
                            return (
                                <Link
                                    key={href}
                                    to={href}
                                    className={cn(
                                        'inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-sm font-medium transition-colors',
                                        active
                                            ? 'bg-blue-700 text-white shadow-xs'
                                            : 'text-slate-600 hover:bg-blue-50 hover:text-blue-900'
                                    )}
                                >
                                    <Icon className="h-3.5 w-3.5" />
                                    {label}
                                </Link>
                            );
                        })}

                        {isAdmin && (
                            <div className="relative" ref={adminMenuRef}>
                                <button
                                    type="button"
                                    onClick={() => {
                                        setAdminMenuOpen((v) => !v);
                                        setUserMenuOpen(false);
                                    }}
                                    aria-expanded={adminMenuOpen}
                                    className={cn(
                                        'inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-sm font-medium transition-colors',
                                        anyAdminRouteActive
                                            ? 'bg-blue-700 text-white shadow-xs'
                                            : 'text-slate-600 hover:bg-blue-50 hover:text-blue-900'
                                    )}
                                >
                                    <Shield className="h-3.5 w-3.5" />
                                    Admin
                                    <ChevronDown
                                        className={cn(
                                            'h-3.5 w-3.5 transition-transform',
                                            adminMenuOpen && 'rotate-180'
                                        )}
                                    />
                                </button>

                                {adminMenuOpen && (
                                    <div className="absolute left-0 mt-2 w-56 rounded-2xl border border-blue-100 bg-white p-1.5 shadow-[0_16px_40px_-12px_rgba(30,64,175,0.25)]">
                                        {adminNavItems.map(({ href, label, icon: Icon }) => {
                                            const active = isRouteActive(location.pathname, href);
                                            return (
                                                <Link
                                                    key={href}
                                                    to={href}
                                                    className={cn(
                                                        'flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium transition-colors',
                                                        active
                                                            ? 'bg-blue-50 text-blue-800'
                                                            : 'text-slate-700 hover:bg-slate-50 hover:text-blue-900'
                                                    )}
                                                >
                                                    <Icon className="h-4 w-4 text-blue-600" />
                                                    {label}
                                                </Link>
                                            );
                                        })}
                                    </div>
                                )}
                            </div>
                        )}
                    </nav>

                    {/* Right: Role Pill + Profile Menu + Mobile Toggle */}
                    <div className="flex items-center gap-2.5">
                        {user?.role && (
                            <span
                                className={cn(
                                    'hidden rounded-full px-2.5 py-1 text-xs font-medium capitalize sm:inline-flex',
                                    isAdmin
                                        ? 'bg-blue-950 text-white'
                                        : 'bg-blue-50 text-blue-800 ring-1 ring-blue-200/70'
                                )}
                            >
                                {user.role}
                            </span>
                        )}

                        <Link
                            to="/notifications"
                            aria-label="Notifications"
                            className="hidden h-9 w-9 items-center justify-center rounded-full border border-blue-100 bg-white text-slate-600 transition-colors hover:bg-blue-50 hover:text-blue-900 lg:inline-flex"
                        >
                            <Bell className="h-4 w-4" />
                        </Link>

                        <div className="relative" ref={userMenuRef}>
                            <button
                                type="button"
                                onClick={() => {
                                    setUserMenuOpen((v) => !v);
                                    setAdminMenuOpen(false);
                                }}
                                aria-expanded={userMenuOpen}
                                className="flex items-center gap-2 rounded-full border border-blue-100 bg-white py-1 pl-1 pr-2.5 text-sm font-medium text-slate-800 transition-colors hover:border-blue-200 hover:bg-blue-50/50"
                            >
                                <span className="flex h-7 w-7 items-center justify-center rounded-full bg-blue-700 text-xs font-semibold text-white">
                                    {displayName.charAt(0).toUpperCase()}
                                </span>
                                <span className="hidden max-w-[120px] truncate sm:inline">{displayName}</span>
                                <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
                            </button>

                            {userMenuOpen && (
                                <div className="absolute right-0 mt-2 w-56 rounded-2xl border border-blue-100 bg-white p-1.5 shadow-[0_16px_40px_-12px_rgba(30,64,175,0.25)]">
                                    <div className="border-b border-slate-100 px-3 py-2">
                                        <p className="truncate text-sm font-semibold text-slate-900">{displayName}</p>
                                        <p className="truncate text-xs text-slate-500">{user?.email || 'visitor'}</p>
                                    </div>
                                    <div className="py-1">
                                        <Link
                                            to="/settings/profile"
                                            className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm text-slate-700 transition-colors hover:bg-blue-50 hover:text-blue-900"
                                        >
                                            <Settings className="h-4 w-4 text-blue-600" />
                                            Profile
                                        </Link>
                                        <Link
                                            to="/settings/password"
                                            className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm text-slate-700 transition-colors hover:bg-blue-50 hover:text-blue-900"
                                        >
                                            <KeyRound className="h-4 w-4 text-blue-600" />
                                            Password
                                        </Link>
                                    </div>
                                    <div className="border-t border-slate-100 pt-1">
                                        <button
                                            type="button"
                                            onClick={handleLogout}
                                            className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium text-rose-600 transition-colors hover:bg-rose-50"
                                        >
                                            <LogOut className="h-4 w-4" />
                                            Sign out
                                        </button>
                                    </div>
                                </div>
                            )}
                        </div>

                        {/* Mobile Menu Toggle */}
                        <button
                            type="button"
                            onClick={() => setMobileMenuOpen((v) => !v)}
                            aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
                            aria-expanded={mobileMenuOpen}
                            className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-blue-100 bg-white text-slate-700 transition-colors hover:bg-blue-50 md:hidden"
                        >
                            {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
                        </button>
                    </div>
                </div>

                {/* Mobile Navigation Drawer */}
                {mobileMenuOpen && (
                    <div className="mx-auto mt-2 max-w-[1520px] rounded-3xl border border-white/80 bg-white/95 px-4 py-3 shadow-[0_14px_36px_-12px_rgba(30,64,175,0.2)] backdrop-blur-md md:hidden">
                        <nav aria-label="Mobile navigation" className="space-y-1">
                            {primaryNavItems.map(({ href, label, icon: Icon }) => {
                                const active = isRouteActive(location.pathname, href);
                                return (
                                    <Link
                                        key={href}
                                        to={href}
                                        className={cn(
                                            'flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium transition-colors',
                                            active
                                                ? 'bg-blue-700 text-white'
                                                : 'text-slate-700 hover:bg-blue-50 hover:text-blue-900'
                                        )}
                                    >
                                        <Icon className="h-4 w-4" />
                                        {label}
                                    </Link>
                                );
                            })}

                            {isAdmin && (
                                <div className="mt-2 border-t border-slate-100 pt-2">
                                    <p className="px-3 pb-1 text-xs font-semibold uppercase tracking-wider text-slate-400">
                                        Administration
                                    </p>
                                    {adminNavItems.map(({ href, label, icon: Icon }) => {
                                        const active = isRouteActive(location.pathname, href);
                                        return (
                                            <Link
                                                key={href}
                                                to={href}
                                                className={cn(
                                                    'flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium transition-colors',
                                                    active
                                                        ? 'bg-blue-700 text-white'
                                                        : 'text-slate-700 hover:bg-blue-50 hover:text-blue-900'
                                                )}
                                            >
                                                <Icon className="h-4 w-4" />
                                                {label}
                                            </Link>
                                        );
                                    })}
                                </div>
                            )}
                        </nav>
                    </div>
                )}
            </header>

            {/* Main content */}
            <main className="flex-1 overflow-auto">
                <Outlet />
            </main>
        </div>
    );
}
