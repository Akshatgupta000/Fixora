import { Outlet } from 'react-router-dom';

export default function AuthLayout() {
    return (
        <div className="min-h-screen flex items-center justify-center bg-muted/40 p-4">
            <div className="w-full max-w-md">
                <div className="text-center mb-8">
                    <div className="inline-flex items-center justify-center w-12 h-12 bg-primary rounded-xl mb-4">
                        <span className="text-primary-foreground font-bold text-lg">F</span>
                    </div>
                    <h1 className="text-2xl font-bold">Fixora</h1>
                    <p className="text-muted-foreground text-sm mt-1">From Problems to Progress.</p>
                </div>
                <Outlet />
            </div>
        </div>
    );
}

