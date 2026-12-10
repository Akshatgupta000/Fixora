import { useEffect } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Toaster } from 'sonner';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';
import AppLayout from '@/layouts/AppLayout';
import AuthLayout from '@/layouts/AuthLayout';
import LandingPage from '@/pages/Landing';
import LoginPage from '@/pages/auth/Login';
import RegisterPage from '@/pages/auth/Register';
import DashboardPage from '@/pages/Dashboard';
import CommunityAnalyticsPage from '@/pages/CommunityAnalytics';
import FeedbackPage from '@/pages/Feedback/Index';
import FeedbackShowPage from '@/pages/Feedback/Show';
import AnalyticsPage from '@/pages/Analytics';
import ChatPage from '@/pages/Chat';
import MapPage from '@/pages/Map';
import ClustersPage from '@/pages/Clusters';
import ChallengesPage from '@/pages/Challenges';
import MatchingPage from '@/pages/Matching';
import UniversitiesPage from '@/pages/Universities';
import ProjectsPage from '@/pages/Projects';
import GroupsPage from '@/pages/Groups/Index';
import GroupDetailPage from '@/pages/Groups/Detail';
import CommunityProjectsPage from '@/pages/CommunityProjects/Index';
import CommunityProjectDetailPage from '@/pages/CommunityProjects/Detail';
import VolunteerPage from '@/pages/Volunteer';
import NotificationsPage from '@/pages/Notifications';
import AdminUsersPage from '@/pages/AdminUsers';
import AdminGroupVerificationsPage from '@/pages/AdminGroupVerifications';
import ProfilePage from '@/pages/settings/Profile';
import PasswordPage from '@/pages/settings/Password';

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
                if (active) setUser(res.data);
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
        </BrowserRouter>
    );
}
