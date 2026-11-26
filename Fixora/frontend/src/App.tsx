import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Toaster } from 'sonner';
import { useAuthStore } from '@/store/auth';
import AppLayout from '@/layouts/AppLayout';
import AuthLayout from '@/layouts/AuthLayout';
import LoginPage from '@/pages/auth/Login';
import RegisterPage from '@/pages/auth/Register';
import DashboardPage from '@/pages/Dashboard';
import FeedbackPage from '@/pages/Feedback/Index';
import FeedbackShowPage from '@/pages/Feedback/Show';
import AnalyticsPage from '@/pages/Analytics';
import ChatPage from '@/pages/Chat';
import MapPage from '@/pages/Map';
import ClustersPage from '@/pages/Clusters';
import ChallengesPage from '@/pages/Challenges';
import UniversitiesPage from '@/pages/Universities';
import ProjectsPage from '@/pages/Projects';
import NotificationsPage from '@/pages/Notifications';
import ProfilePage from '@/pages/settings/Profile';
import PasswordPage from '@/pages/settings/Password';

function RequireAuth({ children }: { children: React.ReactNode }) {
    const token = useAuthStore((s) => s.token);
    if (!token) return <Navigate to="/login" replace />;
    return <>{children}</>;
}

function RequireGuest({ children }: { children: React.ReactNode }) {
    const token = useAuthStore((s) => s.token);
    if (token) return <Navigate to="/dashboard" replace />;
    return <>{children}</>;
}

export default function App() {
    return (
        <BrowserRouter>
            <Toaster position="top-right" richColors closeButton />
            <Routes>
                {/* Auth routes */}
                <Route element={<AuthLayout />}>
                    <Route path="/login" element={<RequireGuest><LoginPage /></RequireGuest>} />
                    <Route path="/register" element={<RequireGuest><RegisterPage /></RequireGuest>} />
                </Route>

                {/* Protected app routes */}
                <Route element={<RequireAuth><AppLayout /></RequireAuth>}>
                    <Route index element={<Navigate to="/dashboard" replace />} />
                    <Route path="/dashboard" element={<DashboardPage />} />
                    <Route path="/feedback" element={<FeedbackPage />} />
                    <Route path="/feedback/:id" element={<FeedbackShowPage />} />
                    <Route path="/clusters" element={<ClustersPage />} />
                    <Route path="/challenges" element={<ChallengesPage />} />
                    <Route path="/universities" element={<UniversitiesPage />} />
                    <Route path="/projects" element={<ProjectsPage />} />
                    <Route path="/notifications" element={<NotificationsPage />} />
                    <Route path="/analytics" element={<AnalyticsPage />} />
                    <Route path="/chat" element={<ChatPage />} />
                    <Route path="/map" element={<MapPage />} />
                    <Route path="/settings/profile" element={<ProfilePage />} />
                    <Route path="/settings/password" element={<PasswordPage />} />
                </Route>

                {/* Fallback */}
                <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
        </BrowserRouter>
    );
}

