import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Eye, EyeOff } from 'lucide-react';
import { useAuthStore } from '@/store/auth';
import api from '@/services/api';
import { toast } from 'sonner';

export default function LoginPage() {
    const setUser = useAuthStore((s) => s.setUser);
    const navigate = useNavigate();
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [showPassword, setShowPassword] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError(null);
        setLoading(true);
        try {
            const { data } = await api.post('/api/v1/auth/login', {
                email: email.trim().toLowerCase(),
                password,
            });
            setUser(data.user);
            toast.success('Welcome back!');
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
        <div className="bg-card border rounded-xl shadow-sm p-8">
            <h2 className="text-xl font-semibold mb-1">Welcome back</h2>
            <p className="text-sm text-muted-foreground mb-6">Sign in to your Fixora account</p>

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
                    {loading ? 'Signing in…' : 'Sign in'}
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
