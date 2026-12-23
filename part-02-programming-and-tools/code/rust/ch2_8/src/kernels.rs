//! Reductions over slices: sums and dot products, from the obvious loop to explicit SIMD.

/// `n` floats whose first element sits on a 64-byte boundary, the start of a cache line.
/// A plain `Vec<f32>` only promises 4-byte alignment; the allocator here gives 16.
pub struct Aligned {
    buf: Vec<f32>,
    start: usize,
    len: usize,
}

impl Aligned {
    /// Copies `x` into a fresh buffer, starting `offset_bytes` (a multiple of 4) past a
    /// 64-byte boundary. Use an offset of 0 for aligned data.
    pub fn new(x: &[f32], offset_bytes: usize) -> Self {
        assert!(offset_bytes.is_multiple_of(4) && offset_bytes < 64);
        let mut buf = vec![0.0f32; x.len() + 32];
        let start = buf.as_ptr().align_offset(64) + offset_bytes / 4;
        buf[start..start + x.len()].copy_from_slice(x);
        Aligned {
            buf,
            start,
            len: x.len(),
        }
    }

    pub fn as_slice(&self) -> &[f32] {
        &self.buf[self.start..self.start + self.len]
    }
}

/// One running sum, added to in order. This is what `iter().sum()` does.
pub fn sum_naive(x: &[f32]) -> f32 {
    x.iter().sum()
}

/// Pairwise summation: split in half, sum each half, add. The error grows like log n, not n.
pub fn sum_pairwise(x: &[f32]) -> f32 {
    if x.len() <= 128 {
        return x.iter().sum();
    }
    let (left, right) = x.split_at(x.len() / 2);
    sum_pairwise(left) + sum_pairwise(right)
}

/// Kahan summation: carry the rounding error of each addition into the next one.
pub fn sum_kahan(x: &[f32]) -> f32 {
    let mut sum = 0.0f32;
    let mut lost = 0.0f32; // what rounding threw away so far
    for &v in x {
        let y = v - lost;
        let t = sum + y;
        lost = (t - sum) - y;
        sum = t;
    }
    sum
}

/// The obvious dot product: one running sum, so one addition must finish before the next.
pub fn dot_naive(a: &[f32], b: &[f32]) -> f32 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

/// `L` independent running sums. The compiler maps them onto SIMD registers.
pub fn dot_lanes<const L: usize>(a: &[f32], b: &[f32]) -> f32 {
    assert_eq!(a.len(), b.len(), "dot of slices of different lengths");
    let (ca, ra) = a.as_chunks::<L>();
    let (cb, rb) = b.as_chunks::<L>();
    let mut acc = [0.0f32; L];
    for (x, y) in ca.iter().zip(cb) {
        for ((s, p), q) in acc.iter_mut().zip(x).zip(y) {
            *s += p * q;
        }
    }
    acc.iter().sum::<f32>() + dot_naive(ra, rb)
}

/// The fastest kernel this CPU supports, chosen at run time.
pub fn dot_best(a: &[f32], b: &[f32]) -> f32 {
    #[cfg(target_arch = "x86_64")]
    {
        if is_x86_feature_detected!("avx512f") {
            // SAFETY: the CPU supports AVX-512F, checked on the line above.
            return unsafe { x86::dot_avx512(a, b) };
        }
        if is_x86_feature_detected!("avx2") && is_x86_feature_detected!("fma") {
            // SAFETY: the CPU supports AVX2 and FMA, checked on the line above.
            return unsafe { x86::dot_avx2(a, b) };
        }
    }
    dot_lanes::<16>(a, b)
}

#[cfg(target_arch = "x86_64")]
pub mod x86 {
    //! Explicit SIMD with Intel's intrinsics. Each function may only run on a CPU
    //! with the named features, so calling one is `unsafe` unless the caller has them too.
    use std::arch::x86_64::*;

    /// 4 accumulators of 8 floats each, combined with fused multiply-add.
    ///
    /// # Safety
    /// Calling it from code compiled without AVX2 and FMA is `unsafe`: the caller must
    /// first check that the CPU has both, for example with `is_x86_feature_detected!`.
    #[target_feature(enable = "avx2,fma")]
    pub fn dot_avx2(a: &[f32], b: &[f32]) -> f32 {
        assert_eq!(a.len(), b.len(), "dot of slices of different lengths");
        let (ca, ra) = a.as_chunks::<32>();
        let (cb, rb) = b.as_chunks::<32>();
        let mut acc = [_mm256_setzero_ps(); 4];
        for (x, y) in ca.iter().zip(cb) {
            for (k, s) in acc.iter_mut().enumerate() {
                // SAFETY: each chunk holds 32 floats, so offsets 0, 8, 16 and 24 leave 8 to read.
                let (vx, vy) = unsafe {
                    (
                        _mm256_loadu_ps(x.as_ptr().add(8 * k)),
                        _mm256_loadu_ps(y.as_ptr().add(8 * k)),
                    )
                };
                *s = _mm256_fmadd_ps(vx, vy, *s);
            }
        }
        let v = _mm256_add_ps(_mm256_add_ps(acc[0], acc[1]), _mm256_add_ps(acc[2], acc[3]));
        let mut lanes = [0.0f32; 8];
        // SAFETY: `lanes` has room for 8 floats.
        unsafe { _mm256_storeu_ps(lanes.as_mut_ptr(), v) };
        lanes.iter().sum::<f32>() + super::dot_naive(ra, rb)
    }

    /// 4 accumulators of 16 floats each.
    ///
    /// # Safety
    /// As for `dot_avx2`, with AVX-512F.
    #[target_feature(enable = "avx512f")]
    pub fn dot_avx512(a: &[f32], b: &[f32]) -> f32 {
        assert_eq!(a.len(), b.len(), "dot of slices of different lengths");
        let (ca, ra) = a.as_chunks::<64>();
        let (cb, rb) = b.as_chunks::<64>();
        let mut acc = [_mm512_setzero_ps(); 4];
        for (x, y) in ca.iter().zip(cb) {
            for (k, s) in acc.iter_mut().enumerate() {
                // SAFETY: each chunk holds 64 floats, so each offset leaves 16 to read.
                let (vx, vy) = unsafe {
                    (
                        _mm512_loadu_ps(x.as_ptr().add(16 * k)),
                        _mm512_loadu_ps(y.as_ptr().add(16 * k)),
                    )
                };
                *s = _mm512_fmadd_ps(vx, vy, *s);
            }
        }
        let v = _mm512_add_ps(_mm512_add_ps(acc[0], acc[1]), _mm512_add_ps(acc[2], acc[3]));
        _mm512_reduce_add_ps(v) + super::dot_naive(ra, rb)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::rng::SplitMix64;

    #[test]
    fn all_dots_agree() {
        let mut rng = SplitMix64::new(1);
        for n in [0, 1, 7, 31, 32, 33, 64, 1000, 4099] {
            let a = rng.vec_f32(n);
            let b = rng.vec_f32(n);
            let exact: f64 = a.iter().zip(&b).map(|(x, y)| *x as f64 * *y as f64).sum();
            for d in [dot_naive(&a, &b), dot_lanes::<8>(&a, &b), dot_best(&a, &b)] {
                assert!((d as f64 - exact).abs() < 1e-3, "n={n}: {d} vs {exact}");
            }
        }
    }

    #[test]
    fn aligned_buffers_start_on_a_cache_line() {
        let x: Vec<f32> = (0..100).map(|i| i as f32).collect();
        for off in [0, 4, 32] {
            let a = Aligned::new(&x, off);
            assert_eq!(a.as_slice().as_ptr() as usize % 64, off);
            assert_eq!(a.as_slice(), &x[..]);
        }
    }

    #[test]
    fn compensated_sums_beat_the_naive_one() {
        let x = vec![0.1f32; 1_000_000];
        let exact = 0.1f32 as f64 * 1e6;
        let err = |s: f32| (s as f64 - exact).abs();
        assert!(err(sum_kahan(&x)) < err(sum_naive(&x)) / 100.0);
        assert!(err(sum_pairwise(&x)) < err(sum_naive(&x)) / 100.0);
    }
}
