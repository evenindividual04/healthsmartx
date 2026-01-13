/**
 * Zero-Knowledge Proof Library for Age Verification
 *
 * This module implements a Schnorr-style proof of knowledge protocol for
 * proving age eligibility without revealing the exact date of birth.
 *
 * ## Cryptographic Assumptions
 *
 * - **Curve Parameters**: Uses Curve25519 prime (P = 2^255 - 19) with generator G = 9
 * - **Hash Function**: SHA-256 for commitments and challenge derivation
 * - **Security Model**: Discrete logarithm hardness in the multiplicative group mod P
 *
 * ## Protocol Overview
 *
 * 1. **Commitment Phase**: Patient commits to DOB using a blinding factor
 *    - `value_hash = SHA256(dob || blinding_factor)`
 *    - `public_commitment = g^blinding_factor mod p`
 *
 * 2. **Challenge Phase**: Verifier issues a random nonce (replay protection)
 *
 * 3. **Response Phase**: Patient proves knowledge of blinding factor via Schnorr proof
 *    - Choose random r, compute R = g^r mod p
 *    - Compute c = H(commitment || R || nonce || threshold)
 *    - Compute s = r + c * blinding_factor mod (p-1)
 *
 * 4. **Verification**: Verifier checks g^s == R * commitment^c mod p
 *
 * ## Important Limitations
 *
 * - This is a proof of KNOWLEDGE, not a range proof
 * - The claimed_age is transmitted in plaintext (verifier learns exact age)
 * - Verifier trusts that the commitment was honestly constructed
 *
 * @see Backend implementation: app/zkp/age.py, app/zkp/verify.py
 */

/**
 * Represents a Pedersen-style commitment to a date of birth.
 */
export interface Commitment {
    /** SHA-256 hash of `dob || blinding_factor` */
    value_hash: string;
    /** g^blinding_factor mod p, serialized as decimal string */
    public_commitment: string;
}

/**
 * Schnorr-style proof of knowledge for age verification.
 */
export interface AgeProof {
    /** The commitment being proven */
    commitment: Commitment;
    /** Schnorr response: s = r + c * blinding_factor mod (p-1) */
    challenge_response: string;
    /** Schnorr public nonce: R = g^r mod p */
    public_nonce: string;
    /** The patient's actual age (transmitted in plaintext) */
    claimed_age: number;
    /** The threshold being proven against (e.g., 18) */
    threshold: number;
    /** SHA-256 hash of challenge input for binding verification */
    challenge_hash: string;
}

/**
 * Result of local proof verification.
 */
export interface VerificationResult {
    valid: boolean;
    reason: string;
}

// Curve25519 Prime: 2^255 - 19
const P = BigInt(2) ** BigInt(255) - BigInt(19);
const G = BigInt(9);

/**
 * Modular exponentiation using square-and-multiply algorithm.
 * Computes base^exp mod m efficiently.
 *
 * @param base - Base value
 * @param exp - Exponent (must be non-negative)
 * @param mod - Modulus
 * @returns base^exp mod m
 */
function modPow(base: bigint, exp: bigint, mod: bigint): bigint {
    let result = BigInt(1);
    base = base % mod;
    while (exp > BigInt(0)) {
        if (exp % BigInt(2) === BigInt(1)) {
            result = (result * base) % mod;
        }
        exp = exp / BigInt(2);
        base = (base * base) % mod;
    }
    return result;
}

/**
 * Computes SHA-256 hash of a message.
 *
 * @param message - Input string
 * @returns Hex-encoded hash (64 characters)
 */
async function sha256(message: string): Promise<string> {
    const msgBuffer = new TextEncoder().encode(message);
    const hashBuffer = await crypto.subtle.digest('SHA-256', msgBuffer);
    const hashArray = Array.from(new Uint8Array(hashBuffer));
    return hashArray.map((b) => b.toString(16).padStart(2, '0')).join('');
}

/**
 * Generates a cryptographically random BigInt in range [0, limit).
 *
 * **Note**: This uses simple modular reduction which has slight bias.
 * For production, implement rejection sampling for uniform distribution.
 *
 * @param limit - Upper bound (exclusive)
 * @returns Random BigInt in [0, limit)
 */
function randBelow(limit: bigint): bigint {
    const hex = Array.from(crypto.getRandomValues(new Uint8Array(32)))
        .map((b) => b.toString(16).padStart(2, '0'))
        .join('');
    return BigInt('0x' + hex) % limit;
}

/**
 * Hashes a string to an integer mod (P-1).
 * Matches backend `_hash_to_int` function exactly.
 *
 * @param data - Input string
 * @returns Integer in range [0, P-2]
 */
async function hashToInt(data: string): Promise<bigint> {
    const hash = await sha256(data);
    return BigInt('0x' + hash) % (P - BigInt(1));
}

/**
 * Computes age in years from date of birth.
 * Handles birthday edge cases (returns lower age if birthday hasn't occurred yet this year).
 *
 * @param dob - Date of birth
 * @returns Age in complete years
 */
function computeAge(dob: Date): number {
    const today = new Date();
    let age = today.getFullYear() - dob.getFullYear();
    const m = today.getMonth() - dob.getMonth();
    if (m < 0 || (m === 0 && today.getDate() < dob.getDate())) {
        age--;
    }
    return age;
}

/**
 * Formats a Date object to ISO date string (YYYY-MM-DD).
 * Uses UTC to avoid timezone-related inconsistencies with the backend.
 *
 * @param date - Date object
 * @returns ISO date string (e.g., "2000-01-15")
 */
function formatDateISO(date: Date): string {
    // Use UTC components to avoid timezone shifts
    const year = date.getUTCFullYear();
    const month = String(date.getUTCMonth() + 1).padStart(2, '0');
    const day = String(date.getUTCDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
}

/**
 * Creates a commitment to a date of birth.
 *
 * This runs on the PATIENT SIDE. The backend never sees the DOB.
 *
 * The commitment scheme:
 * - value_hash = SHA256(dob_iso || "||" || blinding_factor)
 * - public_commitment = g^blinding_factor mod p
 *
 * @param dob - Date of birth in YYYY-MM-DD format
 * @returns Commitment and blinding factor (keep blinding factor secret!)
 *
 * @example
 * ```typescript
 * const { commitment, blindingFactor } = await commitDob("2000-01-15");
 * // Keep blindingFactor private, send only commitment to verifier
 * ```
 */
export async function commitDob(dob: string): Promise<{ commitment: Commitment; blindingFactor: string }> {
    const dobDate = new Date(dob);

    // Format date consistently with backend's date.isoformat()
    // Backend uses YYYY-MM-DD format via date.isoformat()
    const dobStr = formatDateISO(dobDate);

    // Generate random blinding factor
    const blindingFactor = randBelow(P - BigInt(1));

    // Compute commitment: H(dob || blinding_factor)
    const valueHash = await sha256(`${dobStr}||${blindingFactor}`);

    // Public commitment: g^blinding mod p
    const publicCommitment = modPow(G, blindingFactor, P);

    return {
        commitment: {
            value_hash: valueHash,
            public_commitment: publicCommitment.toString(),
        },
        blindingFactor: blindingFactor.toString(),
    };
}

/**
 * Generates a Schnorr-style proof for age verification.
 *
 * This runs on the PATIENT SIDE. The backend never executes this.
 *
 * The proof demonstrates knowledge of the blinding factor used in the commitment,
 * bound to the verifier's challenge nonce for replay protection.
 *
 * @param dob - Patient's date of birth (SECRET - never leaves device)
 * @param blindingFactorStr - The secret from commitment (SECRET)
 * @param commitment - The public commitment
 * @param threshold - Age threshold to prove (e.g., 18)
 * @param verifierNonce - Challenge nonce from verifier (for replay protection)
 * @returns AgeProof if age >= threshold, null if age is below threshold
 *
 * @example
 * ```typescript
 * const proof = await generateAgeProof(
 *     "2000-01-15",
 *     blindingFactor,
 *     commitment,
 *     18,
 *     challengeNonce
 * );
 * if (proof) {
 *     // Submit proof to verifier
 * } else {
 *     // Age is below threshold, cannot prove
 * }
 * ```
 */
export async function generateAgeProof(
    dob: string,
    blindingFactorStr: string,
    commitment: Commitment,
    threshold: number,
    verifierNonce: string
): Promise<AgeProof | null> {
    const dobDate = new Date(dob);
    const age = computeAge(dobDate);

    if (age < threshold) {
        return null; // Cannot prove what isn't true
    }

    const blindingFactor = BigInt(blindingFactorStr);
    const publicCommitment = BigInt(commitment.public_commitment);

    // Step 1: Choose random nonce r
    const r = randBelow(P - BigInt(1));

    // Step 2: Compute public nonce R = g^r mod p
    const publicNonce = modPow(G, r, P);

    // Step 3: Compute challenge c = H(commitment || R || verifier_nonce || threshold)
    const challengeInput = `${publicCommitment}||${publicNonce}||${verifierNonce}||${threshold}`;
    const challenge = await hashToInt(challengeInput);
    const challengeHash = await sha256(challengeInput);

    // Step 4: Compute response s = r + c * blinding_factor mod (p-1)
    const challengeResponse = (r + challenge * blindingFactor) % (P - BigInt(1));

    return {
        commitment,
        challenge_response: challengeResponse.toString(),
        public_nonce: publicNonce.toString(),
        claimed_age: age,
        threshold,
        challenge_hash: challengeHash,
    };
}

/**
 * Verifies a Schnorr proof locally (for debugging purposes).
 *
 * This performs the same verification as the backend, allowing
 * client-side debugging without network round-trips.
 *
 * Verification equation: g^s == R * commitment^c mod p
 *
 * @param proof - The proof to verify
 * @param verifierNonce - The challenge nonce used during proof generation
 * @returns Verification result with reason
 *
 * @example
 * ```typescript
 * const result = await verifyProofLocally(proof, nonce);
 * if (!result.valid) {
 *     console.error("Local verification failed:", result.reason);
 * }
 * ```
 */
export async function verifyProofLocally(
    proof: AgeProof,
    verifierNonce: string
): Promise<VerificationResult> {
    try {
        // Parse BigInt values
        const publicCommitment = BigInt(proof.commitment.public_commitment);
        const publicNonce = BigInt(proof.public_nonce);
        const challengeResponse = BigInt(proof.challenge_response);

        // Step 1: Verify threshold
        if (proof.claimed_age < proof.threshold) {
            return { valid: false, reason: 'Claimed age below threshold' };
        }

        // Step 2: Recompute challenge hash
        const challengeInput = `${publicCommitment}||${publicNonce}||${verifierNonce}||${proof.threshold}`;
        const expectedHash = await sha256(challengeInput);

        if (proof.challenge_hash !== expectedHash) {
            return { valid: false, reason: 'Challenge hash mismatch - possible tampering' };
        }

        // Step 3: Verify Schnorr equation: g^s == R * commitment^c mod p
        const c = await hashToInt(challengeInput);

        // Left side: g^s mod p
        const left = modPow(G, challengeResponse, P);

        // Right side: R * commitment^c mod p
        const right = (publicNonce * modPow(publicCommitment, c, P)) % P;

        if (left !== right) {
            return { valid: false, reason: 'Schnorr verification failed - invalid proof' };
        }

        return { valid: true, reason: 'Proof verified successfully' };
    } catch (error) {
        return { valid: false, reason: `Verification error: ${error}` };
    }
}
