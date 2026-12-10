import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Eye, EyeOff, ShieldCheck, Users } from 'lucide-react';
import { toast } from 'sonner';
import api from '@/services/api';
import { useAuthStore, type AuthUser } from '@/store/auth';

type LoginRole = 'citizen' | 'admin';

interface LoginResponse {
    access_token: string;
    token_type: string;
    user: AuthUser;
}

const cardSurface =
    'rounded-3xl border border-white/80 bg-white/90 shadow-[0_12px_36px_-12px_rgba(30,64,175,0.20)] backdrop-blur-sm';

export default function LoginPage() {
    const setUser = useAuthStore((s) => s.setUser);
    const setToken = useAuthStore((s) => s.setToken);
    const navigate = useNavigate();

    const [selectedRole, setSelectedRole] = useState<LoginRole | null>(null);
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [showPassword, setShowPassword] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [loading, setLoading] = useState(false);

    const handleSelectRole = (role: LoginRole) => {
        setSelectedRole(role);
        setError(null);
        setPassword('');
        setShowPassword(false);
    };

    const handleBackToRoleSelection = () => {
        if (loading) return;
        setSelectedRole(null);
        setError(null);
        setPassword('');
        setShowPassword(false);
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!selectedRole || loading) return;

        const trimmedEmail = email.trim().toLowerCase();
        if (!trimmedEmail || !password) {
            setError('Please enter both your email address and password.');
            return;
        }

        setError(null);
        setLoading(true);
        try {
            const { data } = await api.post<LoginResponse>('/api/v1/auth/login', {
                email: trimmedEmail,
                password,
                expected_role: selectedRole,
            });

            const actualRole = data.user?.role;
            if (actualRole !== selectedRole) {
                try {
                    await api.post('/api/v1/auth/logout');
                } catch {
                    // Ignore logout cleanup errors so the role mismatch message is always shown
                }

                const mismatchMessage =
                    actualRole === 'admin'
                        ? 'This account is registered as an Administrator. Please select Admin login.'
                        : 'This account is registered as a Citizen. Please select Citizen login.';
                setError(mismatchMessage);
                toast.error(mismatchMessage);
                return;
            }

            setToken(data.access_token);
            setUser(data.user);
            toast.success(
                selectedRole === 'admin' ? 'Welcome back, Administrator.' : 'Welcome back!',
            );
            navigate('/dashboard', { replace: true });
        } catch (err: unknown) {
            const msg =
                (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail ??
                'The provided credentials are incorrect.';
            const text =
                typeof msg === 'string' ? msg : 'Login failed. Please check your credentials.';
            setError(text);
            toast.error(text);
        } finally {
            setLoading(false);
        }
    };

    if (!selectedRole) {
        return (
            <div className="space-y-6 motion-safe:animate-[landing-rise_0.35s_ease-out_both]">
                <div className="text-center">
                    <h2 className="font-serif text-3xl font-normal tracking-tight text-blue-950 sm:text-4xl">
                        How would you like to access Fixora?
                    </h2>
                    <p className="mt-1.5 text-sm text-slate-600">
                        Choose how you want to access your workspace.
                    </p>
                </div>

                <div className="grid gap-5 sm:grid-cols-2">
                    {/* Citizen Card */}
                    <button
                        type="button"
                        onClick={() => handleSelectRole('citizen')}
                        className={`group flex flex-col justify-between p-6 text-left transition-all duration-200 hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-[0_18px_44px_-12px_rgba(30,64,175,0.28)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700 ${cardSurface}`}
                    >
                        <div>
                            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-700 ring-1 ring-blue-100 transition-colors group-hover:bg-blue-700 group-hover:text-white">
                                <Users className="h-6 w-6" />
                            </div>
                            <h3 className="mt-4 font-serif text-2xl text-blue-950">Citizen</h3>
                            <p className="mt-1 text-xs font-medium text-blue-700">
                                Participate in your community.
                            </p>
                            <p className="mt-2 text-sm leading-relaxed text-slate-600">
                                Report local issues, share ideas, track community feedback, and help
                                improve your neighbourhood.
                            </p>
                        </div>

                        <div className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-full bg-yellow-400 px-4 py-2.5 text-sm font-semibold text-slate-900 shadow-xs transition-colors group-hover:bg-yellow-300">
                            Continue as Citizen <ArrowRight className="h-4 w-4" />
                        </div>
                    </button>

                    {/* Administrator Card */}
                    <button
                        type="button"
                        onClick={() => handleSelectRole('admin')}
                        className={`group flex flex-col justify-between p-6 text-left transition-all duration-200 hover:-translate-y-0.5 hover:border-blue-400 hover:shadow-[0_18px_44px_-12px_rgba(30,64,175,0.28)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700 ${cardSurface}`}
                    >
                        <div>
                            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-950 text-white ring-1 ring-blue-900/20 transition-colors group-hover:bg-blue-800">
                                <ShieldCheck className="h-6 w-6" />
                            </div>
                            <h3 className="mt-4 font-serif text-2xl text-blue-950">
                                Administrator
                            </h3>
                            <p className="mt-1 text-xs font-medium text-blue-700">
                                Manage and oversee civic engagement.
                            </p>
                            <p className="mt-2 text-sm leading-relaxed text-slate-600">
                                Manage civic feedback, monitor community activity, analyze reports,
                                and oversee platform operations.
                            </p>
                        </div>

                        <div className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-full bg-blue-700 px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition-colors group-hover:bg-blue-800">
                            Continue as Admin <ArrowRight className="h-4 w-4" />
                        </div>
                    </button>
                </div>

                <p className="text-center text-sm text-slate-600">
                    New to Fixora?{' '}
                    <Link to="/register" className="font-semibold text-blue-700 hover:underline">
                        Register as a Citizen
                    </Link>
                </p>
            </div>
        );
    }

    const isAdminFlow = selectedRole === 'admin';

    return (
        <div
            className={`mx-auto max-w-md p-8 motion-safe:animate-[landing-rise_0.3s_ease-out_both] ${cardSurface} ${
                isAdminFlow ? 'ring-1 ring-blue-200' : ''
            }`}
        >
            <button
                type="button"
                onClick={handleBackToRoleSelection}
                disabled={loading}
                className="mb-5 inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 transition-colors hover:text-blue-800 disabled:opacity-50"
            >
                <ArrowLeft className="h-3.5 w-3.5" /> Back to role selection
            </button>

            <div className="mb-6 flex items-start gap-3">
                <div
                    className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl ${
                        isAdminFlow
                            ? 'bg-blue-950 text-white'
                            : 'bg-blue-50 text-blue-700 ring-1 ring-blue-100'
                    }`}
                >
                    {isAdminFlow ? (
                        <ShieldCheck className="h-5 w-5" />
                    ) : (
                        <Users className="h-5 w-5" />
                    )}
                </div>
                <div>
                    <h2 className="font-serif text-2xl font-normal text-blue-950">
                        {isAdminFlow ? 'Administrator Login' : 'Welcome back, Citizen'}
                    </h2>
                    <p className="mt-0.5 text-xs text-slate-600 sm:text-sm">
                        {isAdminFlow
                            ? 'Sign in to access the Fixora administration workspace.'
                            : 'Sign in to stay connected with your community.'}
                    </p>
                </div>
            </div>

            {error && (
                <div
                    role="alert"
                    className="mb-4 rounded-2xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700"
                >
                    {error}
                </div>
            )}

            <form onSubmit={handleSubmit} noValidate className="space-y-4">
                <div>
                    <label
                        className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600"
                        htmlFor="login-email"
                    >
                        {isAdminFlow ? 'Admin email' : 'Email address'}
                    </label>
                    <input
                        id="login-email"
                        type="email"
                        autoComplete="email"
                        required
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 transition-colors focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                        placeholder={isAdminFlow ? 'admin@fixora.gov' : 'you@example.com'}
                    />
                </div>

                <div>
                    <label
                        className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600"
                        htmlFor="login-password"
                    >
                        Password
                    </label>
                    <div className="relative">
                        <input
                            id="login-password"
                            type={showPassword ? 'text' : 'password'}
                            autoComplete="current-password"
                            required
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 pr-10 text-sm text-slate-900 transition-colors focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                            placeholder="••••••••"
                        />
                        <button
                            type="button"
                            onClick={() => setShowPassword((prev) => !prev)}
                            aria-label={showPassword ? 'Hide password' : 'Show password'}
                            className="absolute inset-y-0 right-0 flex items-center px-3 text-slate-400 hover:text-slate-700"
                        >
                            {showPassword ? (
                                <EyeOff className="h-4 w-4" />
                            ) : (
                                <Eye className="h-4 w-4" />
                            )}
                        </button>
                    </div>
                </div>

                <button
                    type="submit"
                    disabled={loading}
                    className={`w-full rounded-full py-2.5 text-sm font-semibold shadow-sm transition-all disabled:cursor-not-allowed disabled:opacity-50 ${
                        isAdminFlow
                            ? 'bg-blue-700 text-white hover:bg-blue-800'
                            : 'bg-yellow-400 text-slate-900 hover:bg-yellow-300'
                    }`}
                >
                    {loading
                        ? 'Signing in…'
                        : isAdminFlow
                          ? 'Admin Sign In'
                          : 'Sign In'}
                </button>
            </form>

            {!isAdminFlow && (
                <p className="mt-6 text-center text-sm text-slate-600">
                    Don't have an account?{' '}
                    <Link
                        to="/register"
                        className="font-semibold text-blue-700 hover:underline"
                    >
                        Register as a Citizen
                    </Link>
                </p>
            )}
        </div>
    );
}
