"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import api from "@/lib/api";
import { Logo } from "@/components/Logo";
import { Button } from "@/components/Button";
import { Input } from "@/components/Input";
import { GlassCard } from "@/components/GlassCard";
import { useToast } from "@/components/Toast";

export default function LoginPage() {
    const router = useRouter();
    const { addToast } = useToast();
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        setLoading(true);

        const result = await api.login(username, password);
        setLoading(false);

        if (result.error) {
            setError(result.error);
            addToast("error", result.error);
        } else {
            addToast("success", "Login successful! Redirecting...");
            router.push("/dashboard");
        }
    };

    return (
        <main className="min-h-screen flex items-center justify-center px-6">
            <div className="w-full max-w-md">
                {/* Logo */}
                <div className="flex items-center justify-center mb-8">
                    <Logo size="lg" />
                </div>

                {/* Login Card */}
                <GlassCard padding="lg" animate="slide-up">
                    <h1 className="text-2xl font-display font-bold text-white text-center mb-2">
                        Welcome Back
                    </h1>
                    <p className="text-dark-400 text-center mb-8">
                        Sign in to access your healthcare dashboard
                    </p>

                    <form onSubmit={handleSubmit} className="space-y-6">
                        {error && (
                            <div className="p-4 bg-red-500/10 border border-red-500/30 rounded-lg text-red-400 text-sm animate-fade-in">
                                {error}
                            </div>
                        )}

                        <Input
                            label="Username"
                            type="text"
                            value={username}
                            onChange={(e) => setUsername(e.target.value)}
                            placeholder="Enter your username"
                            required
                        />

                        <Input
                            label="Password"
                            type="password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            placeholder="Enter your password"
                            required
                        />

                        <Button
                            type="submit"
                            loading={loading}
                            fullWidth
                            size="lg"
                        >
                            Sign In
                        </Button>
                    </form>

                    {/* Demo Credentials */}
                    <div className="mt-8 p-4 bg-dark-800/30 rounded-lg">
                        <p className="text-xs text-dark-500 uppercase tracking-wider mb-3">Demo Credentials</p>
                        <div className="space-y-2 text-sm">
                            <div className="flex justify-between text-dark-400">
                                <span>Patient:</span>
                                <code className="text-primary-400">patient1 / patient123</code>
                            </div>
                            <div className="flex justify-between text-dark-400">
                                <span>Doctor:</span>
                                <code className="text-primary-400">doctor1 / doctor123</code>
                            </div>
                            <div className="flex justify-between text-dark-400">
                                <span>Admin:</span>
                                <code className="text-primary-400">admin / admin123</code>
                            </div>
                        </div>
                    </div>
                </GlassCard>

                <p className="text-center text-dark-500 mt-6">
                    <Link href="/" className="text-primary-400 hover:text-primary-300 transition-colors">
                        ← Back to Home
                    </Link>
                </p>
            </div>
        </main>
    );
}
