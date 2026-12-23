//! Chapter 2.8, layer 6: benchmarking the dot kernels with criterion.
//! Run with `cargo bench --bench dot`. Setting CH2_8_SLOW=1 swaps a slower kernel
//! in under the name "lanes16", to show how criterion reports a regression.

use ch2_8::kernels::{Aligned, dot_best, dot_lanes, dot_naive};
use ch2_8::rng::SplitMix64;
use criterion::{BenchmarkId, Criterion, Throughput, criterion_group, criterion_main};
use std::hint::black_box;

fn dots(c: &mut Criterion) {
    let slow = std::env::var_os("CH2_8_SLOW").is_some();
    let mut group = c.benchmark_group("dot");
    for n in [1 << 10, 1 << 16, 1 << 22] {
        let mut rng = SplitMix64::new(n as u64);
        // Cache-line-aligned inputs: otherwise the speed depends on where malloc put them.
        let (a, b) = (
            Aligned::new(&rng.vec_f32(n), 0),
            Aligned::new(&rng.vec_f32(n), 0),
        );
        let (a, b) = (a.as_slice(), b.as_slice());
        group.throughput(Throughput::Elements(n as u64));
        group.bench_with_input(BenchmarkId::new("naive", n), &n, |bench, _| {
            bench.iter(|| dot_naive(black_box(a), black_box(b)))
        });
        group.bench_with_input(BenchmarkId::new("lanes16", n), &n, |bench, _| {
            if slow {
                bench.iter(|| dot_lanes::<2>(black_box(a), black_box(b)))
            } else {
                bench.iter(|| dot_lanes::<16>(black_box(a), black_box(b)))
            }
        });
        group.bench_with_input(BenchmarkId::new("best", n), &n, |bench, _| {
            bench.iter(|| dot_best(black_box(a), black_box(b)))
        });
    }
    group.finish();
}

criterion_group!(benches, dots);
criterion_main!(benches);
