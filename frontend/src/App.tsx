import { lazy, Suspense, useEffect } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Toaster } from 'sonner';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import AppLayout from '@/layouts/AppLayout';
import AuthLayout from '@/layouts/AuthLayout';
import LandingPage from '@/pages/Landing';

const LoginPage = lazy(() => import('@/pages/auth/Login'));
const RegisterPage = lazy(() => import('@/pages/auth/Register'));
const DashboardPage = lazy(() => import('@/pages/Dashboard'));
const CommunityAnalyticsPage = lazy(() => import('@/pages/CommunityAnalytics'));
const FeedbackPage = lazy(() => import('@/pages/Feedback/Index'));
const FeedbackShowPage = lazy(() => import('@/pages/Feedback/Show'));
const AnalyticsPage = lazy(() => import('@/pages/Analytics'));
const ChatPage = lazy(() => import('@/pages/Chat'));
const MapPage = lazy(() => import('@/pages/Map'));
const ClustersPage = lazy(() => import('@/pages/Clusters'));
const ChallengesPage = lazy(() => import('@/pages/Challenges'));
const MatchingPage = lazy(() => import('@/pages/Matching'));
const UniversitiesPage = lazy(() => import('@/pages/Universities'));
const ProjectsPage = lazy(() => import('@/pages/Projects'));
const GroupsPage = lazy(() => import('@/pages/Groups/Index'));
const GroupDetailPage = lazy(() => import('@/pages/Groups/Detail'));
const CommunityProjectsPage = lazy(() => import('@/pages/CommunityProjects/Index'));
const CommunityProjectDetailPage = lazy(() => import('@/pages/CommunityProjects/Detail'));
const VolunteerPage = lazy(() => import('@/pages/Volunteer'));
const NotificationsPage = lazy(() => import('@/pages/Notifications'));
const AdminUsersPage = lazy(() => import('@/pages/AdminUsers'));
const AdminGroupVerificationsPage = lazy(() => import('@/pages/AdminGroupVerifications'));
const ProfilePage = lazy(() => import('@/pages/settings/Profile'));
const PasswordPage = lazy(() => import('@/pages/settings/Password'));

function RouteSkeleton() {
    return (
        <div className="mx-auto max-w-7xl space-y-4 p-6">
            <div className="h-8 w-56 animate-pulse rounded-xl bg-blue-100/70" />
            <div className="grid gap-4 sm:grid-cols-3">
                <div className="h-28 animate-pulse rounded-2xl bg-white/80" />
                <div className="h-28 animate-pulse rounded-2xl bg-white/80" />
                <div className="h-28 animate-pulse rounded-2xl bg-white/80" />
            </div>
            <div className="h-64 animate-pulse rounded-3xl bg-white/80" />
        </div>
    );
}

function AuthLoadingScreen() {
    return (
        <div className="min-h-screen flex flex-col items-center justify-center bg-background text-foreground">
            <div className="w-10 h-10 bg-primary rounded-xl flex items-center justify-center mb-3 animate-pulse">
                <span className="text-primary-foreground font-bold text-base">F</span>
            </div>
            <p className="text-sm text-muted-foreground">Verifying session…</p>
        </div>
    );
}

function RequireAuth({ children }: { children: React.ReactNode }) {
    const user = useAuthStore((s) => s.user);
    const isAuthReady = useAuthStore((s) => s.isAuthReady);
    if (!isAuthReady) return <AuthLoadingScreen />;
    if (!user) return <Navigate to="/login" replace />;
    return <>{children}</>;
}

function RequireAdmin({ children }: { children: React.ReactNode }) {
    const user = useAuthStore((s) => s.user);
    const isAuthReady = useAuthStore((s) => s.isAuthReady);
    if (!isAuthReady) return <AuthLoadingScreen />;
    if (!user) return <Navigate to="/login" replace />;
    if (user.role !== 'admin') return <Navigate to="/dashboard" replace />;
    return <>{children}</>;
}

function RequireGuest({ children }: { children: React.ReactNode }) {
    const user = useAuthStore((s) => s.user);
    const isAuthReady = useAuthStore((s) => s.isAuthReady);
    if (!isAuthReady) return <AuthLoadingScreen />;
    if (user) return <Navigate to="/dashboard" replace />;
    return <>{children}</>;
}

export default function App() {
    const setUser = useAuthStore((s) => s.setUser);
    const setToken = useAuthStore((s) => s.setToken);
    const setAuthReady = useAuthStore((s) => s.setAuthReady);

    useEffect(() => {
        let active = true;
        const token = useAuthStore.getState().token;

        if (!token) {
            setUser(null);
            setAuthReady(true);
            return () => {
                active = false;
            };
        }

        api.get('/api/v1/auth/me')
            .then((res) => {
                if (active) {
                    setUser(res.data);
                    void import('@/pages/Dashboard');
                }
            })
            .catch(() => {
                if (active) {
                    setToken(null);
                    setUser(null);
                }
            })
            .finally(() => {
                if (active) setAuthReady(true);
            });
        return () => {
            active = false;
        };
    }, [setUser, setToken, setAuthReady]);

    return (
        <BrowserRouter>
            <Toaster position="top-right" richColors closeButton />
            <Suspense fallback={<RouteSkeleton />}>
                <Routes>
                {/* Public landing page */}
                <Route path="/" element={<LandingPage />} />

                {/* Auth routes */}
                <Route element={<AuthLayout />}>
                    <Route path="/login" element={<RequireGuest><LoginPage /></RequireGuest>} />
                    <Route path="/register" element={<RequireGuest><RegisterPage /></RequireGuest>} />
                </Route>

                {/* Protected app routes */}
                <Route element={<RequireAuth><AppLayout /></RequireAuth>}>
                    <Route path="/dashboard" element={<DashboardPage />} />
                    <Route path="/community-analytics" element={<CommunityAnalyticsPage />} />
                    <Route path="/feedback" element={<FeedbackPage />} />
                    <Route path="/feedback/:id" element={<FeedbackShowPage />} />
                    <Route path="/groups" element={<GroupsPage />} />
                    <Route path="/groups/:id" element={<GroupDetailPage />} />
                    <Route path="/community-projects" element={<CommunityProjectsPage />} />
                    <Route path="/community-projects/:id" element={<CommunityProjectDetailPage />} />
                    <Route path="/volunteer" element={<VolunteerPage />} />
                    <Route path="/clusters" element={<RequireAdmin><ClustersPage /></RequireAdmin>} />
                    <Route path="/challenges" element={<RequireAdmin><ChallengesPage /></RequireAdmin>} />
                    <Route path="/matching" element={<RequireAdmin><MatchingPage /></RequireAdmin>} />
                    <Route path="/universities" element={<RequireAdmin><UniversitiesPage /></RequireAdmin>} />
                    <Route path="/projects" element={<RequireAdmin><ProjectsPage /></RequireAdmin>} />
                    <Route path="/analytics" element={<RequireAdmin><AnalyticsPage /></RequireAdmin>} />
                    <Route path="/admin/users" element={<RequireAdmin><AdminUsersPage /></RequireAdmin>} />
                    <Route path="/admin/group-verifications" element={<RequireAdmin><AdminGroupVerificationsPage /></RequireAdmin>} />
                    <Route path="/map" element={<MapPage />} />
                    <Route path="/chat" element={<ChatPage />} />
                    <Route path="/notifications" element={<NotificationsPage />} />
                    <Route path="/settings/profile" element={<ProfilePage />} />
                    <Route path="/settings/password" element={<PasswordPage />} />
                </Route>

                {/* Fallback */}
                <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
            </Suspense>
        </BrowserRouter>
    );
}
