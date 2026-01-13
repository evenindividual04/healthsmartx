"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import api from "@/lib/api";
import { Logo } from "@/components/Logo";
import { Button } from "@/components/Button";
import { Input } from "@/components/Input";
import { GlassCard } from "@/components/GlassCard";
import { StatusBadge } from "@/components/StatusBadge";
import { CardSkeleton } from "@/components/Skeleton";
import { useToast } from "@/components/Toast";

interface User {
    user_id: string;
    username: string;
    role: string;
}

interface LedgerEvent {
    event_id: string;
    event_type: string;
    timestamp: string;
    actor_id: string | null;
    payload: Record<string, unknown>;
}

export default function DashboardPage() {
    const router = useRouter();
    const { addToast } = useToast();
    const [user, setUser] = useState<User | null>(null);
    const [ledgerEvents, setLedgerEvents] = useState<LedgerEvent[]>([]);
    const [loading, setLoading] = useState(true);
    const [activeTab, setActiveTab] = useState<"overview" | "consents" | "access" | "ledger">("overview");

    useEffect(() => {
        const loadData = async () => {
            const userResult = await api.getMe();
            if (userResult.error) {
                router.push("/login");
                return;
            }
            setUser(userResult.data!);

            const ledgerResult = await api.getLedgerEvents(10);
            if (ledgerResult.data) {
                setLedgerEvents(ledgerResult.data);
            }

            setLoading(false);
        };

        loadData();
    }, [router]);

    if (loading) {
        return (
            <main className="min-h-screen">
                <header className="border-b border-dark-800 bg-dark-950/80 backdrop-blur-xl sticky top-0 z-50">
                    <div className="max-w-7xl mx-auto px-6 py-4">
                        <div className="flex items-center justify-between">
                            <Logo size="md" href="/" />
                            <div className="h-8 w-32 bg-dark-800 rounded animate-pulse" />
                        </div>
                    </div>
                </header>
                <div className="max-w-7xl mx-auto px-6 py-8">
                    <div className="h-8 w-64 bg-dark-800 rounded animate-pulse mb-8" />
                    <div className="grid lg:grid-cols-3 gap-6">
                        <CardSkeleton />
                        <CardSkeleton />
                        <CardSkeleton />
                    </div>
                </div>
            </main>
        );
    }

    return (
        <main className="min-h-screen">
            {/* Header */}
            <header className="border-b border-dark-800 bg-dark-950/80 backdrop-blur-xl sticky top-0 z-50">
                <div className="max-w-7xl mx-auto px-6 py-4">
                    <div className="flex items-center justify-between">
                        <Logo size="md" href="/" />

                        <div className="flex items-center gap-4">
                            <div className="flex items-center gap-2 text-sm">
                                <div className="w-8 h-8 rounded-full bg-primary-900/50 flex items-center justify-center text-primary-400">
                                    {user?.username.charAt(0).toUpperCase()}
                                </div>
                                <span className="text-dark-300">{user?.username}</span>
                                <StatusBadge variant="info">{user?.role}</StatusBadge>
                            </div>
                            <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => { api.logout(); router.push("/"); }}
                            >
                                Sign Out
                            </Button>
                        </div>
                    </div>
                </div>
            </header>

            <div className="max-w-7xl mx-auto px-6 py-8">
                {/* Welcome Section */}
                <div className="mb-8 animate-fade-in">
                    <h1 className="text-3xl font-display font-bold text-white mb-2">
                        Welcome back, <span className="gradient-text">{user?.username}</span>
                    </h1>
                    <p className="text-dark-400">
                        Manage your healthcare consents and view the audit trail.
                    </p>
                </div>

                {/* Tab Navigation */}
                <div className="flex gap-2 mb-8 p-1 glass-card w-fit overflow-x-auto">
                    {[
                        { id: "overview", label: "Overview", icon: "📊" },
                        { id: "consents", label: "Consents", icon: "✓" },
                        { id: "access", label: "Access Requests", icon: "🔑" },
                        { id: "ledger", label: "Audit Ledger", icon: "📋" },
                    ].map((tab) => (
                        <button
                            key={tab.id}
                            onClick={() => setActiveTab(tab.id as typeof activeTab)}
                            className={`px-4 py-2 rounded-lg text-sm font-medium transition-all whitespace-nowrap ${activeTab === tab.id
                                ? "bg-primary-600 text-white shadow-lg"
                                : "text-dark-400 hover:text-white"
                                }`}
                        >
                            <span className="mr-2">{tab.icon}</span>
                            {tab.label}
                        </button>
                    ))}
                </div>

                {/* Tab Content */}
                <div className="animate-fade-in">
                    {activeTab === "overview" && (
                        <OverviewTab user={user!} ledgerEvents={ledgerEvents} />
                    )}
                    {activeTab === "consents" && <ConsentsTab user={user!} addToast={addToast} />}
                    {activeTab === "access" && <AccessTab user={user!} addToast={addToast} />}
                    {activeTab === "ledger" && <LedgerTab events={ledgerEvents} />}
                </div>
            </div>
        </main>
    );
}

function OverviewTab({ user, ledgerEvents }: { user: User; ledgerEvents: LedgerEvent[] }) {
    return (
        <div className="grid lg:grid-cols-3 gap-6">
            {/* Stats Cards */}
            <GlassCard hover>
                <div className="flex items-center justify-between mb-4">
                    <span className="text-dark-400 text-sm">Your Role</span>
                    <div className="w-10 h-10 rounded-lg bg-primary-900/50 flex items-center justify-center text-primary-400">
                        👤
                    </div>
                </div>
                <p className="text-2xl font-bold text-white capitalize">{user.role}</p>
                <p className="text-sm text-dark-500 mt-1">
                    {user.role === "patient" && "Manage your consent grants"}
                    {user.role === "doctor" && "Request patient data access"}
                    {user.role === "admin" && "Full system access"}
                </p>
            </GlassCard>

            <GlassCard hover>
                <div className="flex items-center justify-between mb-4">
                    <span className="text-dark-400 text-sm">Recent Events</span>
                    <div className="w-10 h-10 rounded-lg bg-accent-900/50 flex items-center justify-center text-accent-400">
                        📋
                    </div>
                </div>
                <p className="text-2xl font-bold text-white">{ledgerEvents.length}</p>
                <p className="text-sm text-dark-500 mt-1">Audit entries logged</p>
            </GlassCard>

            <GlassCard hover>
                <div className="flex items-center justify-between mb-4">
                    <span className="text-dark-400 text-sm">System Status</span>
                    <div className="status-dot success" />
                </div>
                <p className="text-2xl font-bold text-white">Healthy</p>
                <p className="text-sm text-dark-500 mt-1">All systems operational</p>
            </GlassCard>

            {/* Recent Activity */}
            <div className="lg:col-span-3">
                <GlassCard>
                    <h3 className="text-lg font-semibold text-white mb-4">Recent Activity</h3>
                    <div className="space-y-3">
                        {ledgerEvents.slice(0, 5).map((event) => (
                            <div key={event.event_id} className="ledger-entry pl-4 py-2">
                                <div className="flex items-center justify-between">
                                    <div>
                                        <StatusBadge
                                            variant={getEventVariant(event.event_type)}
                                            size="sm"
                                        >
                                            {event.event_type.replace(/_/g, " ")}
                                        </StatusBadge>
                                        <p className="text-xs text-dark-500 mt-1">
                                            {event.actor_id || "System"} • {new Date(event.timestamp).toLocaleString()}
                                        </p>
                                    </div>
                                    <code className="text-xs text-dark-600 font-mono">
                                        {event.event_id.slice(0, 8)}...
                                    </code>
                                </div>
                            </div>
                        ))}
                        {ledgerEvents.length === 0 && (
                            <p className="text-dark-500 text-sm">No events yet. Actions will appear here.</p>
                        )}
                    </div>
                </GlassCard>
            </div>
        </div>
    );
}

function ConsentsTab({ user, addToast }: { user: User; addToast: (type: "success" | "error", msg: string) => void }) {
    const [granteeId, setGranteeId] = useState("");
    const [scopes, setScopes] = useState<string[]>([]);
    const [expiryDays, setExpiryDays] = useState(30);
    const [loading, setLoading] = useState(false);

    const availableScopes = ["diabetes", "prescriptions", "lab_results", "vitals", "mental_health"];

    const handleCreateConsent = async () => {
        if (!granteeId || scopes.length === 0) {
            addToast("error", "Please fill in all fields");
            return;
        }

        setLoading(true);
        const expiresAt = new Date();
        expiresAt.setDate(expiresAt.getDate() + expiryDays);

        const result = await api.createConsent(user.user_id, granteeId, scopes, expiresAt.toISOString());
        setLoading(false);

        if (result.error) {
            addToast("error", result.error);
        } else {
            addToast("success", `Consent granted! ID: ${result.data?.consent_id.slice(0, 8)}...`);
            setGranteeId("");
            setScopes([]);
        }
    };

    return (
        <div className="max-w-2xl">
            <GlassCard>
                <h3 className="text-lg font-semibold text-white mb-6">Grant New Consent</h3>

                <div className="space-y-6">
                    <Input
                        label="Grantee ID (Doctor/Clinic)"
                        value={granteeId}
                        onChange={(e) => setGranteeId(e.target.value)}
                        placeholder="e.g., doctor-001"
                    />

                    <div>
                        <label className="block text-sm font-medium text-dark-300 mb-2">
                            Data Scopes
                        </label>
                        <div className="flex flex-wrap gap-2">
                            {availableScopes.map((scope) => (
                                <button
                                    key={scope}
                                    onClick={() =>
                                        setScopes((prev) =>
                                            prev.includes(scope)
                                                ? prev.filter((s) => s !== scope)
                                                : [...prev, scope]
                                        )
                                    }
                                    className={`px-3 py-1.5 rounded-lg text-sm transition-all ${scopes.includes(scope)
                                        ? "bg-primary-600 text-white"
                                        : "bg-dark-800 text-dark-400 hover:bg-dark-700"
                                        }`}
                                >
                                    {scope.replace(/_/g, " ")}
                                </button>
                            ))}
                        </div>
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-dark-300 mb-2">
                            Expires In: {expiryDays} days
                        </label>
                        <input
                            type="range"
                            min="1"
                            max="365"
                            value={expiryDays}
                            onChange={(e) => setExpiryDays(Number(e.target.value))}
                            className="w-full accent-primary-500"
                        />
                    </div>

                    <Button onClick={handleCreateConsent} loading={loading} fullWidth>
                        Grant Consent
                    </Button>
                </div>
            </GlassCard>
        </div>
    );
}

function AccessTab({ user, addToast }: { user: User; addToast: (type: "success" | "error", msg: string) => void }) {
    const [patientId, setPatientId] = useState("");
    const [bundleType, setBundleType] = useState("diabetes");
    const [result, setResult] = useState<{
        allowed?: boolean;
        region?: string;
        access_token?: string;
        reason?: string;
        error?: string;
    } | null>(null);
    const [loading, setLoading] = useState(false);

    const handleCheckAccess = async () => {
        setLoading(true);
        setResult(null);

        const response = await api.checkAccess(user.user_id, patientId, bundleType);
        setResult(response.data || { error: response.error });
        setLoading(false);

        if (response.data?.allowed) {
            addToast("success", "Access granted!");
        } else {
            addToast("error", response.data?.reason || response.error || "Access denied");
        }
    };

    return (
        <div className="max-w-2xl">
            <GlassCard>
                <h3 className="text-lg font-semibold text-white mb-6">Request Data Access</h3>

                <div className="space-y-6">
                    <Input
                        label="Patient ID"
                        value={patientId}
                        onChange={(e) => setPatientId(e.target.value)}
                        placeholder="e.g., patient-001"
                    />

                    <div>
                        <label className="block text-sm font-medium text-dark-300 mb-2">
                            Data Bundle
                        </label>
                        <select
                            value={bundleType}
                            onChange={(e) => setBundleType(e.target.value)}
                            className="w-full px-4 py-3 bg-dark-800/50 border border-dark-700 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-primary-500"
                        >
                            <option value="diabetes">Diabetes Records</option>
                            <option value="prescriptions">Prescriptions</option>
                            <option value="lab_results">Lab Results</option>
                            <option value="vitals">Vitals</option>
                        </select>
                    </div>

                    <Button
                        onClick={handleCheckAccess}
                        loading={loading}
                        disabled={!patientId}
                        fullWidth
                    >
                        Check Access
                    </Button>

                    {result && (
                        <div className={`p-4 rounded-lg ${result.allowed
                            ? "bg-green-500/10 border border-green-500/30"
                            : "bg-red-500/10 border border-red-500/30"
                            }`}>
                            <div className="flex items-center gap-2 mb-2">
                                <StatusBadge variant={result.allowed ? "success" : "error"}>
                                    {result.allowed ? "✓ Access Granted" : "✕ Access Denied"}
                                </StatusBadge>
                            </div>
                            {result.allowed ? (
                                <div className="text-sm text-dark-300">
                                    <p>Region: <code className="text-primary-400">{result.region}</code></p>
                                    <p className="mt-2">Token: <code className="text-xs break-all">{result.access_token?.slice(0, 50)}...</code></p>
                                </div>
                            ) : (
                                <p className="text-sm text-dark-400">{result.reason || result.error}</p>
                            )}
                        </div>
                    )}
                </div>
            </GlassCard>
        </div>
    );
}

function LedgerTab({ events }: { events: LedgerEvent[] }) {
    return (
        <GlassCard>
            <div className="flex items-center justify-between mb-6">
                <h3 className="text-lg font-semibold text-white">Audit Ledger</h3>
                <span className="text-sm text-dark-500">{events.length} entries</span>
            </div>

            <div className="space-y-4">
                {events.map((event, index) => (
                    <div
                        key={event.event_id}
                        className="ledger-entry pl-4 py-3 bg-dark-800/30 rounded-lg animate-slide-up"
                        style={{ animationDelay: `${index * 50}ms` }}
                    >
                        <div className="flex items-start justify-between">
                            <div className="flex-1">
                                <div className="flex items-center gap-3">
                                    <StatusBadge variant={getEventVariant(event.event_type)} size="sm">
                                        {event.event_type}
                                    </StatusBadge>
                                    <span className="text-xs text-dark-500">
                                        {new Date(event.timestamp).toLocaleString()}
                                    </span>
                                </div>
                                <p className="text-sm text-dark-400 mt-2">
                                    Actor: <code className="text-primary-400">{event.actor_id || "system"}</code>
                                </p>
                                <details className="mt-2">
                                    <summary className="text-xs text-dark-600 cursor-pointer hover:text-dark-400">
                                        View payload
                                    </summary>
                                    <pre className="mt-2 p-2 bg-dark-900 rounded text-xs text-dark-400 overflow-x-auto">
                                        {JSON.stringify(event.payload, null, 2)}
                                    </pre>
                                </details>
                            </div>
                            <code className="text-xs text-dark-600 font-mono ml-4">
                                {event.event_id.slice(0, 8)}
                            </code>
                        </div>
                    </div>
                ))}

                {events.length === 0 && (
                    <p className="text-dark-500 text-center py-8">
                        No ledger events yet. Perform actions to see the audit trail.
                    </p>
                )}
            </div>
        </GlassCard>
    );
}

function getEventVariant(type: string): "success" | "error" | "info" | "neutral" {
    if (type.includes("GRANTED") || type.includes("VERIFIED")) return "success";
    if (type.includes("DENIED") || type.includes("REVOKED") || type.includes("FAILED")) return "error";
    return "neutral";
}
