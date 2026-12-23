//! Chapter 2.8, layer 7: the memory hierarchy, measured. Latency by pointer chasing,
//! bandwidth by streaming, for working sets from 4 KiB to 512 MiB.

use ch2_8::rng::SplitMix64;
use std::fs::File;
use std::hint::black_box;
use std::io::Write;
use std::time::Instant;

/// A single random cycle through all `n` slots (Sattolo's algorithm): following
/// `next[i]` from any start visits every slot once before coming back.
fn random_cycle(n: usize, rng: &mut SplitMix64) -> Vec<usize> {
    let mut next: Vec<usize> = (0..n).collect();
    for i in (1..n).rev() {
        let j = rng.below(i); // j < i, which is what makes it one cycle
        next.swap(i, j);
    }
    next
}

/// Nanoseconds per step of `p = next[p]`. Each load needs the previous one's result,
/// so nothing overlaps: this is the latency of one access.
fn chase_ns(next: &[usize], steps: usize) -> f64 {
    let mut p = 0;
    let t = Instant::now();
    for _ in 0..steps {
        p = next[p];
    }
    black_box(p);
    t.elapsed().as_secs_f64() * 1e9 / steps as f64
}

/// Gigabytes per second for summing `x` again and again, `bytes_total` in all.
/// Eight independent sums, so the loads can overlap: this is bandwidth.
fn stream_gbs(x: &[f64], bytes_total: usize) -> f64 {
    let reps = (bytes_total / (x.len() * 8)).max(1);
    let mut best = f64::INFINITY;
    for _ in 0..3 {
        let t = Instant::now();
        for _ in 0..reps {
            let (chunks, _) = black_box(x).as_chunks::<8>();
            let mut acc = [0.0f64; 8];
            for c in chunks {
                for (s, v) in acc.iter_mut().zip(c) {
                    *s += v;
                }
            }
            black_box(acc);
        }
        best = best.min(t.elapsed().as_secs_f64());
    }
    (reps * x.len() * 8) as f64 / best / 1e9
}

fn main() -> std::io::Result<()> {
    let mut rng = SplitMix64::new(11);
    let mut csv = File::create("ch2_8_memory.csv")?;
    writeln!(csv, "size_kib,latency_ns,bandwidth_gbs")?;
    println!(
        "{:>10} {:>12} {:>12}",
        "working set", "latency", "bandwidth"
    );
    for log2 in 12..=29 {
        let bytes = 1usize << log2;
        let n = bytes / 8;
        let next = random_cycle(n, &mut rng);
        chase_ns(&next, n.min(1 << 20)); // warm up: bring the data into cache once
        let lat = (0..3)
            .map(|_| chase_ns(&next, 1 << 23))
            .fold(f64::INFINITY, f64::min);
        drop(next);
        let x = rng.vec_f64(n);
        let bw = stream_gbs(&x, 1 << 31);
        let size = if bytes < 1 << 20 {
            format!("{} KiB", bytes >> 10)
        } else {
            format!("{} MiB", bytes >> 20)
        };
        println!("{size:>10} {lat:>9.2} ns {bw:>7.1} GB/s");
        writeln!(csv, "{},{lat:.3},{bw:.2}", bytes >> 10)?;
    }
    Ok(())
}
