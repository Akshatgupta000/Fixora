import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuthStore } from '@/store/auth';
import { cn } from '@/lib/utils';
import {
    LayoutDashboard,
    MessageSquare,
    BarChart3,
    Map,
    Bot,
    Settings,
    LogOut,
    ChevronRight,
    Layers,
    Trophy,
    GraduationCap,
    FolderKanban,
    Bell,
} from 'lucide-react';

const navItems = [
    { href: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { href: '/feedback', label: 'Feedback', icon: MessageSquare },
    { href: '/clusters', label: 'Clusters', icon: Layers },
    { href: '/challenges', label: 'Challenges', icon: Trophy },
    { href: '/universities', label: 'Partners', icon: GraduationCap },
    { href: '/projects', label: 'Projects & IRL', icon: FolderKanban },
    { href: '/analytics', label: 'Analytics', icon: BarChart3 },
    { href: '/map', label: 'Map', icon: Map },
    { href: '/chat', label: 'AI Chat', icon: Bot },
    { href: '/notifications', label: 'Notifications', icon: Bell },
];

const settingsItems = [
    { href: '/settings/profile', label: 'Profile', icon: Settings },
];

export default function AppLayout() {
    const { user, logout } = useAuthStore();
    const location = useLocation();
    const navigate = useNavigate();

    const handleLogout = async () => {
        try {
            const { default: api } = await import('@/services/api');
            await api.post('/api/v1/auth/logout');
        } catch {}
        logout();
        navigate('/login');
    };

    return (
        <div className="flex h-screen bg-background">
            {/* Sidebar */}
            <aside className="w-64 border-r bg-sidebar flex flex-col shrink-0">
                <div className="p-6 border-b">
                    <Link to="/dashboard" className="flex items-center gap-2">
                        <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
                            <span className="text-primary-foreground font-bold text-sm">F</span>
                        </div>
                        <span className="font-semibold text-sidebar-foreground">Fixora</span>
                    </Link>
                </div>

                <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
                    {navItems.map(({ href, label, icon: Icon }) => (
                        <Link
                            key={href}
                            to={href}
                            className={cn(
                                'flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium transition-colors',
                                location.pathname === href || location.pathname.startsWith(href + '/')
                                    ? 'bg-sidebar-accent text-sidebar-accent-foreground'
                                    : 'text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground'
                            )}
                        >
                            <Icon className="h-4 w-4" />
                            {label}
                            {(location.pathname === href || location.pathname.startsWith(href + '/')) && (
                                <ChevronRight className="ml-auto h-3 w-3" />
                            )}
                        </Link>
                    ))}

                    <div className="pt-4 border-t mt-4">
                        {settingsItems.map(({ href, label, icon: Icon }) => (
                            <Link
                                key={href}
                                to={href}
                                className={cn(
                                    'flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium transition-colors',
                                    location.pathname === href
                                        ? 'bg-sidebar-accent text-sidebar-accent-foreground'
                                        : 'text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground'
                                )}
                            >
                                <Icon className="h-4 w-4" />
                                {label}
                            </Link>
                        ))}
                    </div>
                </nav>

                {/* User footer */}
                <div className="p-4 border-t">
                    <div className="flex items-center gap-3 mb-3">
                        <div className="w-8 h-8 bg-primary rounded-full flex items-center justify-center">
                            <span className="text-primary-foreground text-xs font-semibold">
                                {user?.name?.charAt(0).toUpperCase()}
                            </span>
                        </div>
                        <div className="flex-1 min-w-0">
                            <p className="text-sm font-medium text-sidebar-foreground truncate">{user?.name}</p>
                            <p className="text-xs text-muted-foreground capitalize">{user?.role}</p>
                        </div>
                    </div>
                    <button
                        onClick={handleLogout}
                        className="w-full flex items-center gap-2 px-3 py-2 rounded-md text-sm text-destructive hover:bg-destructive/10 transition-colors"
                    >
                        <LogOut className="h-4 w-4" />
                        Sign out
                    </button>
                </div>
            </aside>

            {/* Main content */}
            <main className="flex-1 overflow-auto">
                <Outlet />
            </main>
        </div>
    );
}

