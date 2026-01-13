"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import api from "@/lib/api";
import { Logo } from "@/components/Logo";
import { Button } from "@/components/Button";
import { GlassCard } from "@/components/GlassCard";

export default function Home() {
    const [health, setHealth] = useState<{ status: string; database: string } | null>(null);
    const [user, setUser] = useState<{ username: string; role: string } | null>(null);

    useEffect(() => {
        api.getHealth().then((res) => {
            if (res.data) setHealth(res.data);
        });

        if (api.getToken()) {
            api.getMe().then((res) => {
                if (res.data) setUser(res.data);
            });
        }
    }, []);

    return (
        <main className="min-h-screen">
            {/* Hero Section */}
            <div className="relative px-6 lg:px-8">
                <div className="mx-auto max-w-4xl py-24 sm:py-32">
                    {/* Logo & Status */}
                    <div className="flex items-center justify-between mb-12">
                        <Logo size="lg" />

                        {/* System Status */}
                        <GlassCard padding="none" className="px-4 py-2">
                            <div className="flex items-center gap-3">
                                <div className={`status-dot ${health?.status === 'healthy' ? 'success' : 'warning'}`} />
                                <span className="text-sm text-dark-300">
                                    {health?.status === 'healthy' ? 'All Systems Operational' : 'Connecting...'}
                                </span>
                            </div>
                        </GlassCard>
                    </div>

                    {/* Main Content */}
                    <div className="text-center animate-fade-in">
                        <h1 className="text-5xl sm:text-7xl font-display font-bold tracking-tight mb-6">
                            Trust-Critical
                            <span className="block gradient-text">Healthcare Platform</span>
                        </h1>
                        <p className="text-xl text-dark-400 max-w-2xl mx-auto mb-12">
                            Consent-driven access control with immutable audit trails.
                            Your data, your rules, completely verifiable.
                        </p>

                        {/* CTA Buttons */}
                        <div className="flex flex-col sm:flex-row gap-4 justify-center mb-16">
                            {user ? (
                                <>
                                    <Link href="/dashboard">
                                        <Button size="lg">Go to Dashboard</Button>
                                    </Link>
                                    <Button
                                        variant="secondary"
                                        size="lg"
                                        onClick={() => { api.logout(); setUser(null); }}
                                    >
                                        Sign Out
                                    </Button>
                                </>
                            ) : (
                                <>
                                    <Link href="/login">
                                        <Button size="lg">Sign In</Button>
                                    </Link>
                                    <Link href="/zkp-demo">
                                        <Button variant="secondary" size="lg">
                                            Try ZKP Demo
                                        </Button>
                                    </Link>
                                </>
                            )}
                        </div>
                    </div>

                    {/* Feature Cards */}
                    <div className="grid md:grid-cols-3 gap-6 animate-slide-up" style={{ animationDelay: '0.2s' }}>
                        <FeatureCard
                            icon={
                                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                                </svg>
                            }
                            title="Consent-Driven"
                            description="No access without explicit patient authorization. Time-bound, scope-restricted permissions."
                        />
                        <FeatureCard
                            icon={
                                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
                                </svg>
                            }
                            title="Immutable Ledger"
                            description="Hash-chained audit trail. Every decision is reconstructable and tamper-evident."
                        />
                        <FeatureCard
                            icon={
                                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3.055 11H5a2 2 0 012 2v1a2 2 0 002 2 2 2 0 012 2v2.945M8 3.935V5.5A2.5 2.5 0 0010.5 8h.5a2 2 0 012 2 2 2 0 104 0 2 2 0 012-2h1.064M15 20.488V18a2 2 0 012-2h3.064" />
                                </svg>
                            }
                            title="Region-Aware"
                            description="Data residency compliance. Your data stays where regulations require."
                        />
                    </div>

                    {/* Logged in user info */}
                    {user && (
                        <GlassCard className="mt-12 text-center" animate="slide-up" animationDelay="0.4s">
                            <p className="text-dark-400">
                                Signed in as <span className="text-primary-400 font-semibold">{user.username}</span>
                                <span className="mx-2">•</span>
                                <span className="capitalize px-2 py-1 bg-primary-900/50 rounded text-primary-300 text-sm">
                                    {user.role}
                                </span>
                            </p>
                        </GlassCard>
                    )}
                </div>
            </div>
        </main>
    );
}

function FeatureCard({ icon, title, description }: { icon: React.ReactNode; title: string; description: string }) {
    return (
        <GlassCard hover padding="md">
            <div className="w-12 h-12 rounded-lg bg-primary-900/50 flex items-center justify-center text-primary-400 mb-4">
                {icon}
            </div>
            <h3 className="text-lg font-semibold text-white mb-2">{title}</h3>
            <p className="text-dark-400 text-sm">{description}</p>
        </GlassCard>
    );
}
