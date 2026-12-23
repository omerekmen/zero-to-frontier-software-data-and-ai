//! Chapter 1.12: summation algorithms, bfloat16 rounding, and a stable log-sum-exp and softmax.

/// Adds the values one after another in f32.
pub fn naive_sum(xs: &[f32]) -> f32 {
    xs.iter().fold(0.0, |acc, &x| acc + x)
}

/// Pairwise (cascade) summation: split in halves until blocks of at most 128 values,
/// which are summed naively. The error grows like log n instead of n.
pub fn pairwise_sum(xs: &[f32]) -> f32 {
    if xs.len() <= 128 {
        naive_sum(xs)
    } else {
        let (left, right) = xs.split_at(xs.len() / 2);
        pairwise_sum(left) + pairwise_sum(right)
    }
}

/// Kahan's compensated summation: the rounding error of each addition is carried into the next.
pub fn kahan_sum(xs: &[f32]) -> f32 {
    let (mut sum, mut comp) = (0.0f32, 0.0f32);
    for &x in xs {
        let y = x - comp;
        let t = sum + y;
        comp = (t - sum) - y;
        sum = t;
    }
    sum
}

/// Neumaier's variant of Kahan summation, also correct when a term is larger than the running sum.
/// Its correction is accumulated separately, so it must stay small for f32 to hold it exactly.
pub fn neumaier_sum(xs: &[f32]) -> f32 {
    let (mut sum, mut comp) = (0.0f32, 0.0f32);
    for &x in xs {
        let t = sum + x;
        if sum.abs() >= x.abs() {
            comp += (sum - t) + x;
        } else {
            comp += (x - t) + sum;
        }
        sum = t;
    }
    sum + comp
}

/// Reference sum of f32 values computed in f64 with Neumaier compensation.
pub fn reference_sum(xs: &[f32]) -> f64 {
    let (mut sum, mut comp) = (0.0f64, 0.0f64);
    for &x in xs {
        let x = x as f64;
        let t = sum + x;
        comp += if sum.abs() >= x.abs() {
            (sum - t) + x
        } else {
            (x - t) + sum
        };
        sum = t;
    }
    sum + comp
}

/// Rounds an f32 to bfloat16 (the top 16 bits), to nearest with ties to even. NaN stays NaN.
pub fn f32_to_bf16(x: f32) -> u16 {
    let bits = x.to_bits();
    if x.is_nan() {
        return ((bits >> 16) as u16) | 0x0040; // keep the sign, force a quiet NaN
    }
    let rounding = 0x7FFF + ((bits >> 16) & 1);
    (bits.wrapping_add(rounding) >> 16) as u16
}

pub fn bf16_to_f32(b: u16) -> f32 {
    f32::from_bits((b as u32) << 16)
}

/// log(sum exp(z)) without overflow, by shifting by the maximum.
pub fn log_sum_exp(z: &[f64]) -> f64 {
    let m = z.iter().cloned().fold(f64::NEG_INFINITY, f64::max);
    if m == f64::NEG_INFINITY {
        return m;
    }
    m + z.iter().map(|&v| (v - m).exp()).sum::<f64>().ln()
}

/// Softmax computed as exp(z - max) / sum, which keeps every exponent at most 0.
pub fn softmax(z: &[f64]) -> Vec<f64> {
    let m = z.iter().cloned().fold(f64::NEG_INFINITY, f64::max);
    let e: Vec<f64> = z.iter().map(|&v| (v - m).exp()).collect();
    let total: f64 = e.iter().sum();
    e.iter().map(|v| v / total).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn bf16_rounds_to_nearest_even() {
        assert_eq!(f32_to_bf16(1.0), 0x3F80);
        assert_eq!(bf16_to_f32(f32_to_bf16(std::f32::consts::PI)), 3.140625);
        assert_eq!(f32_to_bf16(f32::from_bits(0x3F80_8000)), 0x3F80); // tie, even stays
        assert_eq!(f32_to_bf16(f32::from_bits(0x3F81_8000)), 0x3F82); // tie, odd rounds up
        assert_eq!(f32_to_bf16(f32::from_bits(0x3F80_8001)), 0x3F81); // above the tie
        assert_eq!(bf16_to_f32(f32_to_bf16(f32::INFINITY)), f32::INFINITY);
        assert!(bf16_to_f32(f32_to_bf16(f32::NAN)).is_nan());
        assert_eq!(bf16_to_f32(f32_to_bf16(f32::MAX)), f32::INFINITY); // overflows when rounding up
    }

    #[test]
    fn compensated_and_pairwise_sums_beat_naive() {
        let xs = vec![0.1f32; 1_000_000];
        let exact = reference_sum(&xs);
        let err = |s: f32| (s as f64 - exact).abs() / exact;
        assert!(err(naive_sum(&xs)) > 1e-3);
        assert!(err(pairwise_sum(&xs)) < 1e-6);
        assert!(err(kahan_sum(&xs)) < 1e-7);
        // Neumaier's correction term grows to the size of the naive error (about -958 here) and,
        // accumulated in f32, it rounds too: the result is far better than naive but worse than Kahan.
        let e = err(neumaier_sum(&xs));
        assert!(e < 1e-4 && e > 1e-6);
    }

    #[test]
    fn neumaier_handles_a_large_term_that_kahan_misses() {
        let xs = [1.0f32, 1e8, 1.0, -1e8];
        assert_eq!(neumaier_sum(&xs), 2.0);
        assert_eq!(kahan_sum(&xs), 0.0);
        assert_eq!(naive_sum(&xs), 0.0);
    }

    #[test]
    fn log_sum_exp_and_softmax_do_not_overflow() {
        let z = [1000.0, 1001.0, 1002.0];
        assert!((log_sum_exp(&z) - 1002.4076059644).abs() < 1e-9);
        let p = softmax(&z);
        assert!((p.iter().sum::<f64>() - 1.0).abs() < 1e-15 && (p[2] - 0.6652409558).abs() < 1e-9);
        assert_eq!(log_sum_exp(&[f64::NEG_INFINITY; 3]), f64::NEG_INFINITY);
    }
}
