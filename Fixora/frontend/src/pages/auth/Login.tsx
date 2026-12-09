import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { CheckCircle2, Eye, EyeOff, ShieldCheck, User as UserIcon } from 'lucide-react';
import { useAuthStore } from '@/store/auth';
import api from '@/services/api';
import { toast } from 'sonner';

type LoginRole = 'citizen' | 'admin';

const ROLE_OPTIONS: Array<{
    id: LoginRole;
    title: string;
    description: string;
    icon: typeof UserIcon;
}> = [
    {
        id: 'citizen',
        title: 'Citizen Login',
        description: 'Report civic issues, track complaints and participate in community improvement.',
        icon: UserIcon,
    },
    {
        id: 'admin',
        title: 'Admin Login',
        description: 'Manage civic feedback, monitor platform activity and oversee operations.',
        icon: ShieldCheck,
    },
];

export default function LoginPage() {
    const setUser = useAuthStore((s) => s.setUser);
    const navigate = useNavigate();
    const [selectedRole, setSelectedRole] = useState<LoginRole>('citizen');
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [showPassword, setShowPassword] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [loading, setLoading] = useState(false);

    const handleRoleSelect = (role: LoginRole) => {
        setSelectedRole(role);
        setError(null);
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError(null);
        setLoading(true);
        try {
            const { data } = await api.post('/api/v1/auth/login', {
                email: email.trim().toLowerCase(),
                password,
                expected_role: selectedRole,
            });

            if (data?.user?.role !== selectedRole) {
                await api.post('/api/v1/auth/logout').catch(() => {});
                setUser(null);
                const mismatchMsg = `This account is not authorized for ${selectedRole === 'admin' ? 'Admin' : 'Citizen'} Login.`;
                setError(mismatchMsg);
                toast.error(mismatchMsg);
                return;
            }

            setUser(data.user);
            toast.success(selectedRole === 'admin' ? 'Welcome back, Admin!' : 'Welcome back!');
            navigate('/dashboard', { replace: true });
        } catch (err: unknown) {
            const msg = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail ?? 'The provided credentials are incorrect.';
            const text = typeof msg === 'string' ? msg : 'Login failed. Please check your credentials.';
            setError(text);
            toast.error(text);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="bg-card border rounded-xl shadow-sm p-6 sm:p-8">
            <div className="mb-6">
                <h1 className="text-2xl font-bold tracking-tight">Welcome to Fixora</h1>
                <p className="text-sm text-muted-foreground mt-1">
                    Choose how you want to access the platform.
                </p>
            </div>

            <div role="radiogroup" aria-label="Login role selection" className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-6">
                {ROLE_OPTIONS.map((option) => {
                    const Icon = option.icon;
                    const isSelected = selectedRole === option.id;
                    return (
                        <button
                            key={option.id}
                            type="button"
                            role="radio"
                            aria-checked={isSelected}
                            onClick={() => handleRoleSelect(option.id)}
                            className={`relative text-left rounded-xl border p-4 transition-all focus:outline-none focus:ring-2 focus:ring-ring ${
                                isSelected
                                    ? 'border-primary bg-primary/5 ring-1 ring-primary shadow-sm'
                                    : 'border-border bg-background hover:border-primary/40 hover:bg-muted/40'
                            }`}
                        >
                            <div className="flex items-start justify-between gap-2 mb-2">
                                <div
                                    className={`p-2 rounded-lg ${
                                        isSelected
                                            ? 'bg-primary text-primary-foreground'
                                            : 'bg-muted text-muted-foreground'
                                    }`}
                                >
                                    <Icon className="h-4 w-4" />
                                </div>
                                {isSelected && (
                                    <CheckCircle2 className="h-4 w-4 text-primary shrink-0" aria-hidden="true" />
                                )}
                            </div>
                            <div className="font-semibold text-sm">{option.title}</div>
                            <p className="text-xs text-muted-foreground mt-1 leading-relaxed">
                                {option.description}
                            </p>
                        </button>
                    );
                })}
            </div>

            <div className="mb-4">
                <h2 className="text-base font-semibold">
                    {selectedRole === 'admin' ? 'Sign in as Admin' : 'Sign in as Citizen'}
                </h2>
                <p className="text-xs text-muted-foreground">
                    {selectedRole === 'admin'
                        ? 'Enter your administrator credentials to access platform operations.'
                        : 'Enter your citizen credentials to report and track civic issues.'}
                </p>
            </div>

            {error && (
                <div
                    role="alert"
                    className="mb-4 rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive"
                >
                    {error}
                </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                    <label className="block text-sm font-medium mb-1" htmlFor="login-email">
                        Email address
                    </label>
                    <input
                        id="login-email"
                        type="email"
                        autoComplete="email"
                        required
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        className="w-full border rounded-md px-3 py-2 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                        placeholder="you@example.com"
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium mb-1" htmlFor="login-password">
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
                            className="w-full border rounded-md px-3 py-2 pr-10 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                            placeholder="••••••••"
                        />
                        <button
                            type="button"
                            onClick={() => setShowPassword((prev) => !prev)}
                            aria-label={showPassword ? 'Hide password' : 'Show password'}
                            className="absolute inset-y-0 right-0 flex items-center px-3 text-muted-foreground hover:text-foreground"
                        >
                            {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                        </button>
                    </div>
                </div>
                <button
                    type="submit"
                    disabled={loading}
                    className="w-full bg-primary text-primary-foreground rounded-md py-2 text-sm font-medium hover:bg-primary/90 disabled:opacity-50 transition-colors"
                >
                    {loading
                        ? 'Signing in…'
                        : selectedRole === 'admin'
                          ? 'Sign in as Admin'
                          : 'Sign in as Citizen'}
                </button>
            </form>
            <p className="text-center text-sm text-muted-foreground mt-6">
                Don't have an account?{' '}
                <Link to="/register" className="text-primary font-medium hover:underline">
                    Create account
                </Link>
            </p>
        </div>
    );
}
