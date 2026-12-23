//! Feature hashing, chapter 3.5: MurmurHash3 (x86, 32-bit) and scikit-learn's FeatureHasher rule.

/// MurmurHash3, x86 32-bit variant, by Austin Appleby (public domain).
pub fn murmur3_32(key: &[u8], seed: u32) -> u32 {
    const C1: u32 = 0xcc9e_2d51;
    const C2: u32 = 0x1b87_3593;
    let mut h = seed;
    let (blocks, tail) = key.as_chunks::<4>(); // whole 4-byte blocks, then 0 to 3 bytes
    for &block in blocks {
        let mut k = u32::from_le_bytes(block);
        k = k.wrapping_mul(C1).rotate_left(15).wrapping_mul(C2);
        h ^= k;
        h = h.rotate_left(13).wrapping_mul(5).wrapping_add(0xe654_6b64);
    }
    let mut k: u32 = 0;
    for (i, &byte) in tail.iter().enumerate() {
        k ^= u32::from(byte) << (8 * i);
    }
    if !tail.is_empty() {
        h ^= k.wrapping_mul(C1).rotate_left(15).wrapping_mul(C2);
    }
    h ^= key.len() as u32; // the length mixed in modulo 2^32, as in the reference code
    h ^= h >> 16;
    h = h.wrapping_mul(0x85eb_ca6b);
    h ^= h >> 13;
    h = h.wrapping_mul(0xc2b2_ae35);
    h ^ (h >> 16)
}

/// Column and sign for one feature name, following scikit-learn's FeatureHasher:
/// the hash read as a signed 32-bit number h, column |h| mod n, sign + when h >= 0.
pub fn hashed_column(name: &str, n_features: u32) -> (u32, i8) {
    let h = murmur3_32(name.as_bytes(), 0) as i32;
    let column = match h.checked_abs() {
        Some(a) => a as u32 % n_features,
        None => (i32::MAX as u32 - (n_features - 1)) % n_features, // h = -2^31 has no absolute value in i32
    };
    (column, if h >= 0 { 1 } else { -1 })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn matches_reference_values() {
        // values from sklearn.utils.murmurhash3_32(..., positive=True)
        assert_eq!(murmur3_32(b"", 0), 0);
        assert_eq!(murmur3_32(b"", 1), 0x514e_28b7);
        assert_eq!(murmur3_32(b"hello", 0), 0x248b_fa47);
        assert_eq!(
            murmur3_32(b"The quick brown fox jumps over the lazy dog", 0),
            0x2e4f_f723
        );
        assert_eq!(murmur3_32(b"aaaa", 0x9747_b28c), 0x5a97_808a);
    }

    #[test]
    fn columns_stay_in_range() {
        for i in 0..10_000 {
            let (column, sign) = hashed_column(&format!("Z{i:04}"), 256);
            assert!(column < 256 && (sign == 1 || sign == -1));
        }
    }
}
