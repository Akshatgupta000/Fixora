import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from '@/App';
import AppLayout from '@/layouts/AppLayout';
import FeedbackPage from '@/pages/Feedback/Index';
import LoginPage from '@/pages/auth/Login';
import RegisterPage from '@/pages/auth/Register';
import api from '@/services/api';
import { useAuthStore } from '@/store/auth';

describe('Fixora Frontend Smoke & Component Tests', () => {
    beforeEach(() => {
        vi.restoreAllMocks();
        useAuthStore.setState({ user: null });
        vi.spyOn(api, 'get').mockResolvedValue({ data: { data: [], meta: { total: 0, page: 1, per_page: 10, total_pages: 1 } } });
    });

    it('renders the landing page at root route without crashing', () => {
        window.history.pushState({}, '', '/');
        render(<App />);
        expect(screen.getAllByText(/Fixora/i).length).toBeGreaterThan(0);
    });

    it('redirects unauthenticated users from protected routes to /login', async () => {
        window.history.pushState({}, '', '/dashboard');
        render(<App />);
        await waitFor(() => {
            expect(screen.getByRole('button', { name: /Sign In/i })).toBeInTheDocument();
        });
    });

    it('renders Login and Register forms with password mismatch validation', async () => {
        const { unmount } = render(
            <MemoryRouter>
                <LoginPage />
            </MemoryRouter>
        );
        expect(screen.getByPlaceholderText(/you@example\.com/i)).toBeInTheDocument();
        expect(screen.getByRole('button', { name: /Sign In/i })).toBeInTheDocument();
        unmount();

        render(
            <MemoryRouter>
                <RegisterPage />
            </MemoryRouter>
        );
        fireEvent.change(screen.getByLabelText(/Full name/i), { target: { value: 'Test User' } });
        fireEvent.change(screen.getByPlaceholderText(/you@example\.com/i), { target: { value: 'test@example.com' } });
        fireEvent.change(screen.getByLabelText(/^Password$/i), { target: { value: 'password123' } });
        fireEvent.change(screen.getByLabelText(/Confirm password/i), { target: { value: 'different123' } });
        fireEvent.click(screen.getByRole('button', { name: /Create Account/i }));

        await waitFor(() => {
            expect(screen.getByText(/Passwords do not match/i)).toBeInTheDocument();
        });
    });

    it('renders role-appropriate navigation links for citizen vs admin', () => {
        useAuthStore.setState({
            user: {
                id: 2,
                name: 'Citizen',
                email: 'c@example.com',
                role: 'citizen',
                is_active: true,
                email_verified_at: null,
                created_at: '2026-12-01T00:00:00Z',
            },
        });
        const { unmount } = render(
            <MemoryRouter initialEntries={['/dashboard']}>
                <AppLayout />
            </MemoryRouter>
        );
        expect(screen.getByText('Feedback')).toBeInTheDocument();
        expect(screen.queryByText('User Management')).not.toBeInTheDocument();
        unmount();

        useAuthStore.setState({
            user: {
                id: 1,
                name: 'Admin',
                email: 'a@example.com',
                role: 'admin',
                is_active: true,
                email_verified_at: null,
                created_at: '2026-12-01T00:00:00Z',
            },
        });
        render(
            <MemoryRouter initialEntries={['/dashboard']}>
                <AppLayout />
            </MemoryRouter>
        );
        expect(screen.getByText('Partners')).toBeInTheDocument();
        expect(screen.getByText('User Management')).toBeInTheDocument();
    });

    it('renders citizen FeedbackPage with mocked feedback items and report form toggle', async () => {
        useAuthStore.setState({
            user: {
                id: 2,
                name: 'Citizen',
                email: 'c@example.com',
                role: 'citizen',
                is_active: true,
                email_verified_at: null,
                created_at: '2026-12-01T00:00:00Z',
            },
        });
        vi.spyOn(api, 'get').mockResolvedValue({
            data: {
                data: [
                    {
                        id: 10,
                        title: 'Waterlogging near Sector 4',
                        body: 'Drainage blocked after rain',
                        location: 'Sector 4',
                        status: 'submitted',
                        sentiment: 'negative',
                        urgency_level: 'high',
                        feedback_type: 'problem',
                        upvotes: 3,
                        downvotes: 0,
                        created_at: '2026-12-01T10:00:00Z',
                    },
                ],
                meta: { total: 1, page: 1, per_page: 10, total_pages: 1 },
            },
        });

        render(
            <MemoryRouter>
                <FeedbackPage />
            </MemoryRouter>
        );

        await waitFor(() => {
            expect(screen.getByText('Waterlogging near Sector 4')).toBeInTheDocument();
        });
        fireEvent.click(screen.getByRole('button', { name: /Report a Problem/i }));
        expect(screen.getByText(/Problem Details/i)).toBeInTheDocument();
    });

    it('supports Citizen/Admin role selection, login submission, and role mismatch denial', async () => {
        const postSpy = vi.spyOn(api, 'post').mockRejectedValueOnce({
            response: { data: { detail: 'This account is not authorized for Admin Login.' } },
        });

        render(
            <MemoryRouter>
                <LoginPage />
            </MemoryRouter>
        );

        const citizenCard = screen.getByRole('radio', { name: /Citizen Login/i });
        const adminCard = screen.getByRole('radio', { name: /Admin Login/i });
        expect(citizenCard).toHaveAttribute('aria-checked', 'true');
        expect(adminCard).toHaveAttribute('aria-checked', 'false');

        fireEvent.click(adminCard);
        expect(adminCard).toHaveAttribute('aria-checked', 'true');
        expect(screen.getByRole('heading', { name: /Sign in as Admin/i })).toBeInTheDocument();

        fireEvent.change(screen.getByLabelText(/Email address/i), { target: { value: 'c@example.com' } });
        fireEvent.change(screen.getByLabelText(/^Password$/i), { target: { value: 'password123' } });
        fireEvent.click(screen.getByRole('button', { name: /Sign in as Admin/i }));

        await waitFor(() => {
            expect(screen.getByRole('alert')).toHaveTextContent(/not authorized for Admin Login/i);
        });
        expect(postSpy).toHaveBeenCalledWith('/api/v1/auth/login', {
            email: 'c@example.com',
            password: 'password123',
            expected_role: 'admin',
        });
        expect(useAuthStore.getState().user).toBeNull();
    });
});
