//! Chapter 2.8, layer 4: data parallelism with rayon, on two cores.

use ch2_8::rng::SplitMix64;
use ch2_8::{best_ms, data};
use ndarray::{Array1, Zip};
use rayon::ThreadPoolBuilder;
use rayon::prelude::*;

/// Times `f` inside a rayon pool with exactly `threads` worker threads.
fn in_pool<T: Send>(threads: usize, reps: usize, f: impl Fn() -> T + Sync) -> (f64, T) {
    let pool = ThreadPoolBuilder::new()
        .num_threads(threads)
        .build()
        .expect("thread pool");
    pool.install(|| best_ms(reps, &f))
}

/// One k-means step: assign each point to its nearest centre, then move each centre to the
/// mean of its points. Each thread folds its share of the points into its own partial sums;
/// `reduce` adds the partial sums of different threads together.
fn kmeans_step(pts: &[[f64; 2]], centres: &[[f64; 2]]) -> (Vec<[f64; 2]>, f64) {
    let k = centres.len();
    let zero = || (vec![[0.0f64; 3]; k], 0.0f64); // per centre: sum x, sum y, count; inertia
    let (sums, inertia) = pts
        .par_iter()
        .fold(zero, |(mut s, mut inertia), p| {
            let (best, d2) = centres
                .iter()
                .map(|c| (p[0] - c[0]).powi(2) + (p[1] - c[1]).powi(2))
                .enumerate()
                .fold(
                    (0, f64::INFINITY),
                    |b, (j, d)| if d < b.1 { (j, d) } else { b },
                );
            s[best][0] += p[0];
            s[best][1] += p[1];
            s[best][2] += 1.0;
            inertia += d2;
            (s, inertia)
        })
        .reduce(zero, |(mut a, ia), (b, ib)| {
            for (x, y) in a.iter_mut().zip(&b) {
                x[0] += y[0];
                x[1] += y[1];
                x[2] += y[2];
            }
            (a, ia + ib)
        });
    let moved = sums.iter().map(|s| [s[0] / s[2], s[1] / s[2]]).collect();
    (moved, inertia)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    println!(
        "1. rayon sees {} threads by default",
        rayon::current_num_threads()
    );
    let mut rng = SplitMix64::new(7);

    // 2. Memory-bound: sum of squares of 2^25 doubles (268 MB), a few operations per element.
    let big = rng.vec_f64(1 << 25);
    let (t_seq, s_seq) = best_ms(5, || big.iter().map(|v| v * v).sum::<f64>());
    let (t1, _) = in_pool(1, 5, || big.par_iter().map(|v| v * v).sum::<f64>());
    let (t2, s_par) = in_pool(2, 5, || big.par_iter().map(|v| v * v).sum::<f64>());
    println!(
        "2. sum of squares, 2^25 values: iter {t_seq:.1} ms, par_iter 1 thread {t1:.1} ms, 2 threads {t2:.1} ms"
    );
    println!("   sequential {s_seq:.6}, parallel {s_par:.6}");

    // 3. Compute-bound: sin then exp of every element of a 10-million-element ndarray.
    let x = Array1::from_vec(rng.vec_f64(10_000_000));
    let mut out = Array1::<f64>::zeros(x.len());
    let (t_seq, _) = best_ms(3, || {
        Zip::from(&mut out)
            .and(&x)
            .for_each(|o, &v| *o = v.sin().exp());
    });
    let mut out2 = Array1::<f64>::zeros(x.len());
    let pool = ThreadPoolBuilder::new().num_threads(2).build()?;
    let (t2, _) = pool.install(|| {
        best_ms(3, || {
            Zip::from(&mut out2)
                .and(&x)
                .par_for_each(|o, &v| *o = v.sin().exp())
        })
    });
    println!(
        "3. exp(sin(x)), 10^7 values: Zip::for_each {t_seq:.1} ms, par_for_each 2 threads {t2:.1} ms, same: {}",
        out == out2
    );

    // 4. Sorting 10^7 doubles.
    let v = rng.vec_f64(10_000_000);
    let (t_seq, _) = best_ms(3, || {
        let mut w = v.clone();
        w.sort_unstable_by(f64::total_cmp);
        w
    });
    let (t2, _) = in_pool(2, 3, || {
        let mut w = v.clone();
        w.par_sort_unstable_by(f64::total_cmp);
        w
    });
    println!(
        "4. sort 10^7 values: sort_unstable {t_seq:.0} ms, par_sort_unstable 2 threads {t2:.0} ms"
    );

    // 5. k-means on the rides: standardized distance and duration, k = 6, 10 steps.
    let rides = data::load(data::RIDES)?;
    let cols = [rides.x.column(0), rides.x.column(1)];
    let (mu, sd): (Vec<f64>, Vec<f64>) =
        cols.iter().map(|c| (c.mean().unwrap(), c.std(0.0))).unzip();
    let pts: Vec<[f64; 2]> = (0..rides.x.nrows())
        .map(|i| [(cols[0][i] - mu[0]) / sd[0], (cols[1][i] - mu[1]) / sd[1]])
        .collect();
    let k = 6;
    let start: Vec<[f64; 2]> = (0..k).map(|j| pts[j * 1000]).collect();
    let run = |threads: usize| {
        in_pool(threads, 3, || {
            let mut c = start.clone();
            let mut inertia = 0.0;
            for _ in 0..10 {
                (c, inertia) = kmeans_step(&pts, &c);
            }
            (c, inertia)
        })
    };
    let (t1, (c1, i1)) = run(1);
    let (t2, (c2, i2)) = run(2);
    println!(
        "5. k-means, 10^6 points, k = {k}, 10 steps: 1 thread {t1:.0} ms, 2 threads {t2:.0} ms"
    );
    println!("   inertia 1 thread {i1:.6}, 2 threads {i2:.6}");
    let mut centres: Vec<(f64, f64)> = c2
        .iter()
        .map(|c| (c[0] * sd[0] + mu[0], c[1] * sd[1] + mu[1]))
        .collect();
    centres.sort_by(|a, b| a.0.total_cmp(&b.0));
    let shown: Vec<String> = centres
        .iter()
        .map(|(d, t)| format!("{d:.1} km/{t:.1} min"))
        .collect();
    println!("   centres: {}", shown.join(", "));
    let same = c1.iter().zip(&c2).all(|(a, b)| a == b);
    println!("   centres bit-identical across thread counts: {same}");

    // 6. Reproducibility: a parallel float sum depends on how the work was split.
    let v32 = rng.vec_f32(10_000_000);
    let seq: f32 = v32.iter().sum();
    let mut seen = Vec::new();
    for threads in [1, 2] {
        for _ in 0..3 {
            let (_, s) = in_pool(threads, 1, || v32.par_iter().sum::<f32>());
            seen.push(format!("{threads}t {s:.4}"));
        }
    }
    let exact: f64 = v32.iter().map(|&v| v as f64).sum();
    println!("6. f32 sum of 10^7 values: f64 reference {exact:.4}, sequential {seq:.4}");
    println!("   par_iter: {}", seen.join(", "));
    let fixed = |threads| {
        in_pool(threads, 1, || {
            let parts: Vec<f32> = v32.par_chunks(1 << 16).map(|c| c.iter().sum()).collect();
            parts.iter().sum::<f32>()
        })
        .1
    };
    println!(
        "   fixed 65,536-value chunks: 1 thread {:.4}, 2 threads {:.4}",
        fixed(1),
        fixed(2)
    );
    Ok(())
}
