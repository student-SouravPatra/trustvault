pragma circom 2.1.6;

/*
 * TrustVault Selective Disclosure Circuit (eligibility_v1)
 * Proves:
 *   1. User knows (age, salt) whose commitment matches public ageCommitment
 *   2. age >= minAge (default 18) without revealing exact age or identity
 *   3. Optionally districtId matches targetDistrictId without revealing deed details
 */

template GreaterEqThanBits(n) {
    signal input in[2]; // in[0] >= in[1]
    signal output out;

    signal diff;
    diff <== in[0] - in[1];

    signal bits[n];
    var lc = 0;
    var pow2 = 1;
    for (var i = 0; i < n; i++) {
        bits[i] <-- (diff >> i) & 1;
        bits[i] * (bits[i] - 1) === 0;
        lc += bits[i] * pow2;
        pow2 = pow2 * 2;
    }
    lc === diff;
    out <== 1;
}

template TrustVaultEligibility() {
    // Private inputs (never shared with verifier)
    signal input age;
    signal input salt;
    signal input districtId;

    // Public inputs
    signal input minAge;
    signal input targetDistrictId;
    signal input ageCommitment;

    // Outputs
    signal output valid;

    // Simple algebraic binding commitment for demo (replace with Poseidon(age, salt) for production)
    signal computed;
    computed <== age * 1000003 + salt;
    ageCommitment === computed;

    // Enforce age >= minAge (8-bit range check covers ages 0..255)
    component geq = GreaterEqThanBits(8);
    geq.in[0] <== age;
    geq.in[1] <== minAge;

    // District match check (0 = wildcard / age-only proof)
    signal districtDelta;
    districtDelta <== (districtId - targetDistrictId) * targetDistrictId;
    districtDelta === 0;

    valid <== geq.out;
}

component main {public [minAge, targetDistrictId, ageCommitment]} = TrustVaultEligibility();
