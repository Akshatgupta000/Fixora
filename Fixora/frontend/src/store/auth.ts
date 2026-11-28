import { create } from 'zustand';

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
    isAuthReady: boolean;
    setUser: (user: AuthUser | null) => void;
    setAuthReady: (ready: boolean) => void;
    logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
    user: null,
    isAuthReady: false,
    setUser: (user) => set({ user }),
    setAuthReady: (isAuthReady) => set({ isAuthReady }),
    logout: () => set({ user: null }),
}));
