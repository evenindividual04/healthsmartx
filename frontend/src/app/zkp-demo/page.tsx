"use client";

import { useState } from "react";
import Link from "next/link";
import api from "@/lib/api";
import { generateAgeProof, commitDob, type AgeProof } from "@/lib/zkp";

export default function ZKPDemoPage() {
    const [step, setStep] = useState<1 | 2 | 3 | 4>(1);
    const [dob, setDob] = useState("");
    const [threshold] = useState(18);
    const [nonce, setNonce] = useState("");
    const [proofResult, setProofResult] = useState<AgeProof | null>(null);
    const [verificationResult, setVerificationResult] = useState<{ verified: boolean; reason: string } | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const handleRequestChallenge = async () => {
        setLoading(true);
        setError(null);
        try {
            const res = await api.requestChallenge("demo-client", threshold);
            if (res.error) throw new Error(res.error);
            if (!res.data) throw new Error("No data received");

            setNonce(res.data.nonce);
            setStep(2);
        } catch (err: any) {
            setError(err.message || "Failed to request challenge");
        } finally {
            setLoading(false);
        }
    };

    const handleGenerateProof = async () => {
        if (!dob) return;
        setLoading(true);
        setError(null);
        try {
            // 1. Commit to DOB (Patient side)
            const { commitment, blindingFactor } = await commitDob(dob);

            // 2. Generate Proof (Patient side)
            const proof = await generateAgeProof(
                dob,
                blindingFactor,
                commitment,
                threshold,
                nonce
            );

            if (!proof) {
                throw new Error(`Age is below the threshold of ${threshold}`);
            }

            setProofResult(proof);
            setStep(3);
        } catch (err: any) {
            setError(err.message || "Failed to generate proof");
        } finally {
            setLoading(false);
        }
    };

    const handleVerifyProof = async () => {
        if (!proofResult) return;
        setLoading(true);
        setError(null);
        try {
            // Construct submission payload
            const submission = {
                nonce: nonce,
                commitment_value_hash: proofResult.commitment.value_hash,
                commitment_public: proofResult.commitment.public_commitment,
                challenge_response: proofResult.challenge_response,
                public_nonce: proofResult.public_nonce,
                claimed_age: proofResult.claimed_age,
                threshold: proofResult.threshold,
                challenge_hash: proofResult.challenge_hash,
            };

            const res = await api.verifyAge(submission);

            if (res.error) {
                setVerificationResult({
                    verified: false,
                    reason: res.error
                });
            } else if (res.data) {
                setVerificationResult({
                    verified: res.data.verified,
                    reason: res.data.reason
                });
            }

            setStep(4);
        } catch (err: any) {
            setVerificationResult({
                verified: false,
                reason: err.message || "Network error"
            });
            setStep(4);
        } finally {
            setLoading(false);
        }
    };

    const reset = () => {
        setStep(1);
        setDob("");
        setNonce("");
        setProofResult(null);
        setVerificationResult(null);
        setError(null);
    };

    return (
        <main className="min-h-screen py-12 px-6">
            <div className="max-w-3xl mx-auto">
                {/* Header */}
                <div className="flex items-center justify-between mb-12">
                    <Link href="/" className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-primary-500 to-primary-700 flex items-center justify-center shadow-lg shadow-primary-500/20">
                            <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
                            </svg>
                        </div>
                        <span className="text-xl font-display font-bold gradient-text">HealthSmart</span>
                    </Link>
                    <Link href="/dashboard" className="text-dark-400 hover:text-white transition-colors">
                        ← Back to Dashboard
                    </Link>
                </div>

                {/* Title */}
                <div className="text-center mb-12 animate-fade-in">
                    <h1 className="text-4xl font-display font-bold text-white mb-4">
                        Zero-Knowledge <span className="gradient-text">Age Verification</span>
                    </h1>
                    <p className="text-dark-400 max-w-xl mx-auto">
                        Prove you're 18+ without revealing your date of birth.
                        The backend only learns "yes" or "no" — never your actual age.
                    </p>
                </div>

                {/* Progress Steps */}
                <div className="flex justify-between mb-12">
                    {[
                        { num: 1, label: "Request Challenge" },
                        { num: 2, label: "Generate Proof" },
                        { num: 3, label: "Submit Proof" },
                        { num: 4, label: "Verified" },
                    ].map((s, i) => (
                        <div key={s.num} className="flex items-center">
                            <div className={`flex items-center gap-2 ${step >= s.num ? "" : "opacity-40"}`}>
                                <div
                                    className={`w-10 h-10 rounded-full flex items-center justify-center font-semibold transition-all ${step > s.num
                                        ? "bg-primary-600 text-white"
                                        : step === s.num
                                            ? "bg-primary-600 text-white animate-glow"
                                            : "bg-dark-800 text-dark-500"
                                        }`}
                                >
                                    {step > s.num ? "✓" : s.num}
                                </div>
                                <span className="text-sm text-dark-300 hidden sm:block">{s.label}</span>
                            </div>
                            {i < 3 && (
                                <div className={`w-12 sm:w-24 h-0.5 mx-2 ${step > s.num ? "bg-primary-600" : "bg-dark-800"}`} />
                            )}
                        </div>
                    ))}
                </div>

                {/* Error Banner */}
                {error && (
                    <div className="mb-8 p-4 bg-red-500/10 border border-red-500/20 rounded-lg text-red-400 text-center animate-fade-in">
                        {error}
                    </div>
                )}

                {/* Step Content */}
                <div className="glass-card p-8 animate-slide-up">
                    {step === 1 && (
                        <div className="text-center">
                            <div className="w-20 h-20 mx-auto mb-6 rounded-2xl bg-primary-900/50 flex items-center justify-center text-primary-400 text-4xl">
                                🔐
                            </div>
                            <h2 className="text-2xl font-semibold text-white mb-4">Step 1: Request Challenge</h2>
                            <p className="text-dark-400 mb-8 max-w-md mx-auto">
                                The verifier (clinic) requests a one-time challenge nonce.
                                This binds the proof to this specific session and prevents replay attacks.
                            </p>
                            <button
                                onClick={handleRequestChallenge}
                                disabled={loading}
                                className="glow-button px-8 py-4 bg-gradient-to-r from-primary-600 to-primary-700 rounded-xl font-semibold text-white"
                            >
                                {loading ? "Generating Challenge..." : "Request Challenge Nonce"}
                            </button>
                        </div>
                    )}

                    {step === 2 && (
                        <div>
                            <div className="text-center mb-8">
                                <div className="w-20 h-20 mx-auto mb-6 rounded-2xl bg-accent-900/50 flex items-center justify-center text-accent-400 text-4xl">
                                    🎂
                                </div>
                                <h2 className="text-2xl font-semibold text-white mb-2">Step 2: Generate Proof</h2>
                                <p className="text-dark-400 max-w-md mx-auto">
                                    Enter your date of birth. This stays on <strong>your device</strong> —
                                    only the cryptographic proof is sent, not your DOB.
                                </p>
                            </div>

                            <div className="max-w-sm mx-auto mb-6">
                                <div className="p-4 bg-dark-800/50 rounded-lg mb-6">
                                    <p className="text-xs text-dark-500 uppercase tracking-wider mb-2">Challenge Nonce</p>
                                    <code className="text-primary-400 text-sm break-all">{nonce}</code>
                                </div>

                                <label className="block text-sm font-medium text-dark-300 mb-2">
                                    Your Date of Birth (stays on device)
                                </label>
                                <input
                                    type="date"
                                    value={dob}
                                    onChange={(e) => setDob(e.target.value)}
                                    max={new Date().toISOString().split("T")[0]}
                                    className="w-full px-4 py-3 bg-dark-800/50 border border-dark-700 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-primary-500"
                                />
                            </div>

                            <div className="flex justify-center gap-4">
                                <button onClick={reset} className="px-6 py-3 text-dark-400 hover:text-white">
                                    Cancel
                                </button>
                                <button
                                    onClick={handleGenerateProof}
                                    disabled={loading || !dob}
                                    className="glow-button px-8 py-3 bg-gradient-to-r from-primary-600 to-primary-700 rounded-xl font-semibold text-white disabled:opacity-50"
                                >
                                    {loading ? "Generating Schnorr Proof..." : "Generate Proof"}
                                </button>
                            </div>

                            <div className="mt-8 p-4 bg-green-500/10 border border-green-500/20 rounded-lg">
                                <p className="text-green-400 text-sm flex items-center gap-2">
                                    <span>🔒</span>
                                    <span>Your DOB will NOT be sent to the server — only the proof</span>
                                </p>
                            </div>
                        </div>
                    )}

                    {step === 3 && (
                        <div className="text-center">
                            <div className="w-20 h-20 mx-auto mb-6 rounded-2xl bg-primary-900/50 flex items-center justify-center text-primary-400 text-4xl">
                                📤
                            </div>
                            <h2 className="text-2xl font-semibold text-white mb-2">Step 3: Submit Proof</h2>
                            <p className="text-dark-400 mb-8 max-w-md mx-auto">
                                The proof has been generated. Submit it to the verifier for verification.
                            </p>

                            <div className="max-w-md mx-auto mb-8 text-left">
                                <div className="p-4 bg-dark-800/50 rounded-lg space-y-3">
                                    <div className="flex justify-between">
                                        <span className="text-dark-500">Proof Generated:</span>
                                        <span className={proofResult ? "text-green-400" : "text-red-400"}>
                                            {proofResult ? "✓ Yes" : "✕ No"}
                                        </span>
                                    </div>
                                    <div className="flex justify-between">
                                        <span className="text-dark-500">Claimed Age:</span>
                                        <span className="text-white">{proofResult?.claimed_age} years</span>
                                    </div>
                                    <div className="flex justify-between">
                                        <span className="text-dark-500">Threshold:</span>
                                        <span className="text-white">≥ {threshold}</span>
                                    </div>
                                    <div className="flex justify-between">
                                        <span className="text-dark-500">DOB Sent:</span>
                                        <span className="text-green-400">✕ Never</span>
                                    </div>
                                    <div className="flex justify-between">
                                        <span className="text-dark-500">Proof Size:</span>
                                        <span className="text-white">~300 bytes</span>
                                    </div>
                                </div>
                            </div>

                            <div className="flex justify-center gap-4">
                                <button onClick={reset} className="px-6 py-3 text-dark-400 hover:text-white">
                                    Start Over
                                </button>
                                <button
                                    onClick={handleVerifyProof}
                                    disabled={loading}
                                    className="glow-button px-8 py-3 bg-gradient-to-r from-primary-600 to-primary-700 rounded-xl font-semibold text-white"
                                >
                                    {loading ? "Verifying Schnorr Proof..." : "Submit & Verify"}
                                </button>
                            </div>
                        </div>
                    )}

                    {step === 4 && (
                        <div className="text-center">
                            <div
                                className={`w-24 h-24 mx-auto mb-6 rounded-full flex items-center justify-center text-5xl ${verificationResult?.verified
                                    ? "bg-green-500/20 text-green-400"
                                    : "bg-red-500/20 text-red-400"
                                    }`}
                            >
                                {verificationResult?.verified ? "✓" : "✕"}
                            </div>
                            <h2 className="text-2xl font-semibold text-white mb-2">
                                {verificationResult?.verified ? "Verification Passed!" : "Verification Failed"}
                            </h2>
                            <p className="text-dark-400 mb-8 max-w-md mx-auto">
                                {verificationResult?.reason}
                            </p>

                            <div className="max-w-md mx-auto mb-8">
                                <div className={`p-6 rounded-lg ${verificationResult?.verified
                                    ? "bg-green-500/10 border border-green-500/30"
                                    : "bg-red-500/10 border border-red-500/30"
                                    }`}>
                                    <div className="space-y-3 text-left">
                                        <div className="flex justify-between">
                                            <span className="text-dark-400">Result:</span>
                                            <span className={verificationResult?.verified ? "text-green-400" : "text-red-400"}>
                                                {verificationResult?.verified ? "Age ≥ 18 Confirmed" : "Verification Failed"}
                                            </span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-dark-400">Backend learned:</span>
                                            <span className="text-primary-400">Pass/Fail only</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-dark-400">DOB revealed:</span>
                                            <span className="text-green-400">Never</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-dark-400">Logged to ledger:</span>
                                            <span className="text-primary-400">Metadata only</span>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <button onClick={reset} className="glow-button px-8 py-3 bg-gradient-to-r from-primary-600 to-primary-700 rounded-xl font-semibold text-white">
                                Try Again
                            </button>
                        </div>
                    )}
                </div>

                {/* How It Works */}
                <div className="mt-12 glass-card p-8">
                    <h3 className="text-xl font-semibold text-white mb-6">How Zero-Knowledge Proofs Work</h3>
                    <div className="grid md:grid-cols-3 gap-6">
                        <div className="text-center">
                            <div className="w-12 h-12 mx-auto mb-4 rounded-lg bg-primary-900/50 flex items-center justify-center text-primary-400">
                                🔐
                            </div>
                            <h4 className="font-medium text-white mb-2">Commitment</h4>
                            <p className="text-sm text-dark-400">
                                Patient creates a cryptographic commitment to their DOB without revealing it.
                            </p>
                        </div>
                        <div className="text-center">
                            <div className="w-12 h-12 mx-auto mb-4 rounded-lg bg-primary-900/50 flex items-center justify-center text-primary-400">
                                🎲
                            </div>
                            <h4 className="font-medium text-white mb-2">Challenge-Response</h4>
                            <p className="text-sm text-dark-400">
                                Verifier sends nonce, patient proves knowledge without revealing the secret.
                            </p>
                        </div>
                        <div className="text-center">
                            <div className="w-12 h-12 mx-auto mb-4 rounded-lg bg-primary-900/50 flex items-center justify-center text-primary-400">
                                ✓
                            </div>
                            <h4 className="font-medium text-white mb-2">Verification</h4>
                            <p className="text-sm text-dark-400">
                                Math proves the claim is true, without leaking any private information.
                            </p>
                        </div>
                    </div>
                </div>
            </div>
        </main>
    );
}
