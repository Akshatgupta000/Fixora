import { create } from 'zustand';

const TOKEN_STORAGE_KEY = 'fixora_access_token';

function getStoredToken(): string | null {
    try {
        return typeof window !== 'undefined' ? window.localStorage.getItem(TOKEN_STORAGE_KEY) : null;
    } catch {
        return null;
    }
}

function persistToken(token: string | null): void {
    try {
        if (typeof window === 'undefined') return;
        if (token) {
            window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
        } else {
            window.localStorage.removeItem(TOKEN_STORAGE_KEY);
        }
    } catch {
        // Ignore storage errors in restricted environments
    }
}

export interface AuthUser {
    id: number;
    name: string;
    email: string;
    role: string;
    is_active: boolean;
    email_verified_at: string | null;
    created_at: string;
}

interface AuthState {
    user: AuthUser | null;
    token: string | null;
    isAuthReady: boolean;
    setUser: (user: AuthUser | null) => void;
    setToken: (token: string | null) => void;
    setAuthReady: (ready: boolean) => void;
    logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
    user: null,
    token: getStoredToken(),
    isAuthReady: false,
    setUser: (user) => set({ user }),
    setToken: (token) => {
        persistToken(token);
        set({ token });
    },
    setAuthReady: (isAuthReady) => set({ isAuthReady }),
    logout: () => {
        persistToken(null);
        set({ user: null, token: null });
    },
}));
