//! Chapter 2.8, layer 5: SIMD. The same f32 dot product written six ways, at three sizes.

use ch2_8::kernels::{Aligned, dot_lanes, dot_naive, x86};
use ch2_8::rng::SplitMix64;
use ndarray::ArrayView1;
use std::hint::black_box;
use std::time::Instant;

// One non-inlined wrapper per kernel, so each has its own symbol to disassemble.
#[inline(never)]
fn naive(a: &[f32], b: &[f32]) -> f32 {
    dot_naive(a, b)
}
#[inline(never)]
fn lanes8(a: &[f32], b: &[f32]) -> f32 {
    dot_lanes::<8>(a, b)
}
#[inline(never)]
fn lanes32(a: &[f32], b: &[f32]) -> f32 {
    dot_lanes::<32>(a, b)
}
#[inline(never)]
fn ndarray_dot(a: &[f32], b: &[f32]) -> f32 {
    ArrayView1::from(a).dot(&ArrayView1::from(b))
}
#[inline(never)]
fn avx2(a: &[f32], b: &[f32]) -> f32 {
    // SAFETY: main checks that the CPU has AVX2 and FMA before calling this.
    unsafe { x86::dot_avx2(a, b) }
}
#[inline(never)]
fn avx512(a: &[f32], b: &[f32]) -> f32 {
    // SAFETY: main checks that the CPU has AVX-512F before calling this.
    unsafe { x86::dot_avx512(a, b) }
}

type Kernel = fn(&[f32], &[f32]) -> f32;

fn main() {
    assert!(is_x86_feature_detected!("avx2") && is_x86_feature_detected!("fma"));
    assert!(is_x86_feature_detected!("avx512f"));
    let kernels: [(&str, Kernel); 6] = [
        ("naive", naive),
        ("lanes::<8>", lanes8),
        ("lanes::<32>", lanes32),
        ("ndarray dot", ndarray_dot),
        ("avx2 + fma", avx2),
        ("avx-512", avx512),
    ];
    let target = if cfg!(target_feature = "avx512f") {
        "native"
    } else {
        "x86-64 baseline"
    };
    println!("compiled for: {target}");
    println!(
        "{:<12} {:>22} {:>22} {:>22}",
        "kernel", "n = 2^12 (in L1)", "2^16 (in L2)", "2^26 (512 MB)"
    );
    let mut rng = SplitMix64::new(3);
    let sizes = [(1usize << 12, 50_000usize), (1 << 16, 3_000), (1 << 26, 2)];
    // Both inputs start on a 64-byte boundary (see the alignment table below).
    let data: Vec<(Aligned, Aligned)> = sizes
        .iter()
        .map(|&(n, _)| {
            (
                Aligned::new(&rng.vec_f32(n), 0),
                Aligned::new(&rng.vec_f32(n), 0),
            )
        })
        .collect();
    for (name, f) in kernels {
        let mut cells = Vec::new();
        for (&(n, reps), (a, b)) in sizes.iter().zip(&data) {
            let ns = time_ns(f, a.as_slice(), b.as_slice(), reps);
            cells.push(format!("{ns:>9.0} ns {:>6.1} GF/s", 2.0 * n as f64 / ns));
        }
        println!("{name:<12} {}", cells.join(" "));
    }
    let (a, b) = (data[1].0.as_slice(), data[1].1.as_slice());
    let exact: f64 = a.iter().zip(b).map(|(x, y)| *x as f64 * *y as f64).sum();
    let results: Vec<String> = kernels
        .iter()
        .map(|(_, f)| format!("{:.4}", f(a, b)))
        .collect();
    println!(
        "results at 2^16: exact {exact:.4}, kernels {}",
        results.join(" ")
    );

    // The same 2^16 inputs, shifted so they start 0, 4, 16 or 32 bytes past a cache line.
    println!("alignment at 2^16, ns per dot:   0 B     4 B    16 B    32 B");
    for (name, f) in [kernels[2], kernels[4], kernels[5]] {
        let cells: Vec<String> = [0, 4, 16, 32]
            .iter()
            .map(|&off| {
                let (x, y) = (Aligned::new(a, off), Aligned::new(b, off));
                format!("{:>7.0}", time_ns(f, x.as_slice(), y.as_slice(), 3_000))
            })
            .collect();
        println!("  {name:<29} {}", cells.join(" "));
    }
}

/// Best of 5 timings of `reps` calls, in nanoseconds per call.
fn time_ns(f: Kernel, a: &[f32], b: &[f32], reps: usize) -> f64 {
    let mut best = f64::INFINITY;
    for _ in 0..5 {
        let t = Instant::now();
        for _ in 0..reps {
            black_box(f(black_box(a), black_box(b)));
        }
        best = best.min(t.elapsed().as_secs_f64() / reps as f64);
    }
    best * 1e9
}
