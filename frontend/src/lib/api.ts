const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface ApiResponse<T> {
    data?: T;
    error?: string;
}

class ApiClient {
    private token: string | null = null;

    setToken(token: string | null) {
        this.token = token;
        if (token) {
            localStorage.setItem('auth_token', token);
        } else {
            localStorage.removeItem('auth_token');
        }
    }

    getToken(): string | null {
        if (typeof window !== 'undefined' && !this.token) {
            this.token = localStorage.getItem('auth_token');
        }
        return this.token;
    }

    private async request<T>(
        endpoint: string,
        options: RequestInit = {}
    ): Promise<ApiResponse<T>> {
        const headers: Record<string, string> = {
            'Content-Type': 'application/json',
        };

        const token = this.getToken();
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        try {
            const response = await fetch(`${API_BASE}${endpoint}`, {
                ...options,
                headers,
            });

            const data = await response.json();

            if (!response.ok) {
                return { error: data.detail || 'Request failed' };
            }

            return { data };
        } catch (error) {
            return { error: 'Network error' };
        }
    }

    // Auth endpoints
    async login(username: string, password: string) {
        const formData = new URLSearchParams();
        formData.append('username', username);
        formData.append('password', password);

        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: formData,
        });

        const data = await response.json();
        if (response.ok && data.access_token) {
            this.setToken(data.access_token);
            return { data };
        }
        return { error: data.detail || 'Login failed' };
    }

    async getMe() {
        return this.request<{ user_id: string; username: string; role: string }>('/auth/me');
    }

    logout() {
        this.setToken(null);
    }

    // Consent endpoints
    async createConsent(patientId: string, granteeId: string, scopes: string[], expiresAt: string) {
        return this.request<{ consent_id: string }>('/consents', {
            method: 'POST',
            body: JSON.stringify({
                patient_id: patientId,
                grantee_id: granteeId,
                scopes,
                expires_at: expiresAt,
            }),
        });
    }

    async revokeConsent(consentId: string) {
        return this.request<{ consent_id: string }>(`/consents/${consentId}/revoke`, {
            method: 'POST',
        });
    }

    async getConsents(patientId: string) {
        return this.request<any[]>(`/consents?patient_id=${patientId}`);
    }

    // Access endpoints
    async checkAccess(doctorId: string, patientId: string, bundleType: string) {
        return this.request<{
            allowed: boolean;
            access_token?: string;
            region?: string;
            reason?: string;
        }>('/access/check', {
            method: 'POST',
            body: JSON.stringify({
                doctor_id: doctorId,
                patient_id: patientId,
                bundle_type: bundleType,
            }),
        });
    }

    // Ledger endpoints
    async getLedgerEvents(limit: number = 20) {
        return this.request<any[]>(`/ledger/events?limit=${limit}`);
    }

    async verifyLedgerChain() {
        return this.request<{ valid: boolean; entries_verified: number }>('/ledger/verify');
    }

    // Eligibility endpoints
    async requestChallenge(verifierId: string, threshold: number) {
        return this.request<{ nonce: string; threshold: number; expires_in_seconds: number }>('/eligibility/challenge', {
            method: 'POST',
            body: JSON.stringify({
                verifier_id: verifierId,
                threshold,
            }),
        });
    }

    async verifyAge(submission: any) {
        return this.request<{ verified: boolean; proof_id: string | null; reason: string }>('/eligibility/verify/age', {
            method: 'POST',
            body: JSON.stringify(submission),
        });
    }

    // Health check
    async getHealth() {
        return this.request<{ status: string; database: string }>('/health');
    }
}

export const api = new ApiClient();
export default api;
