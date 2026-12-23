//! Chapter 2.8: checks for the exercise answer sketches.

use ch2_8::kernels::{Aligned, dot_lanes};
use ch2_8::matmul::ikj;
use ch2_8::rng::SplitMix64;
use ch2_8::{best_ms, data};
use nalgebra::{Matrix2, Matrix3, Vector2, Vector3};
use ndarray::prelude::*;
use rayon::ThreadPoolBuilder;
use rayon::prelude::*;
use std::hint::black_box;
use std::time::Instant;

/// Exercise 1: divide each row by its Euclidean length.
fn normalize_rows(x: &ArrayRef2<f64>) -> Array2<f64> {
    let norms = x.map_axis(Axis(1), |row| row.dot(&row).sqrt());
    x / norms.insert_axis(Axis(1)) // shape (n, 1) broadcasts along each row
}

/// Exercise 3: a softmax of each row that cannot overflow.
fn softmax_rows(s: &ArrayRef2<f64>) -> Array2<f64> {
    let mut out = s.to_owned();
    for mut row in out.rows_mut() {
        let m = row.fold(f64::NEG_INFINITY, |a, &b| a.max(b));
        row.mapv_inplace(|v| (v - m).exp());
        let total = row.sum();
        row /= total;
    }
    out
}

/// Exercise 4: the sequential one-pass fit of the linear algebra layer, for comparison.
fn seq_fit_fn(r: &data::Rides) -> Vec<Vector2<f64>> {
    let k = r.cities.len();
    let mut a = vec![Matrix2::<f64>::zeros(); k];
    let mut b = vec![Vector2::<f64>::zeros(); k];
    for (row, &c) in r.x.rows().into_iter().zip(&r.city) {
        let v = Vector2::new(1.0, row[0]);
        a[c] += v * v.transpose();
        b[c] += v * row[2];
    }
    a.iter()
        .zip(&b)
        .map(|(a, b)| a.cholesky().expect("positive definite").solve(b))
        .collect()
}

/// Exercise 4: the per-city 2x2 normal equations, folded in parallel row by row.
fn fit_parallel(r: &data::Rides) -> Vec<Vector2<f64>> {
    let k = r.cities.len();
    let zero = || {
        (
            vec![Matrix2::<f64>::zeros(); k],
            vec![Vector2::<f64>::zeros(); k],
        )
    };
    let (xtx, xty) = (0..r.x.nrows())
        .into_par_iter()
        .fold(zero, |(mut a, mut b), i| {
            let v = Vector2::new(1.0, r.x[[i, 0]]);
            a[r.city[i]] += v * v.transpose();
            b[r.city[i]] += v * r.x[[i, 2]];
            (a, b)
        })
        .reduce(zero, |(mut a, mut b), (c, d)| {
            a.iter_mut().zip(&c).for_each(|(x, y)| *x += y);
            b.iter_mut().zip(&d).for_each(|(x, y)| *x += y);
            (a, b)
        });
    xtx.iter()
        .zip(&xty)
        .map(|(a, b)| a.cholesky().expect("positive definite").solve(b))
        .collect()
}

/// Exercise 4, better: big chunks of rows in parallel, the fast sequential loop inside each.
fn fit_chunked(r: &data::Rides) -> Vec<Vector2<f64>> {
    let k = r.cities.len();
    let rows = 1 << 16;
    let zero = || {
        (
            vec![Matrix2::<f64>::zeros(); k],
            vec![Vector2::<f64>::zeros(); k],
        )
    };
    let (xtx, xty) =
        r.x.axis_chunks_iter(Axis(0), rows)
            .into_par_iter()
            .zip(r.city.par_chunks(rows))
            .map(|(x, city)| {
                let (mut a, mut b) = zero();
                for (row, &c) in x.rows().into_iter().zip(city) {
                    let v = Vector2::new(1.0, row[0]);
                    a[c] += v * v.transpose();
                    b[c] += v * row[2];
                }
                (a, b)
            })
            .reduce(zero, |(mut a, mut b), (c, d)| {
                a.iter_mut().zip(&c).for_each(|(x, y)| *x += y);
                b.iter_mut().zip(&d).for_each(|(x, y)| *x += y);
                (a, b)
            });
    xtx.iter()
        .zip(&xty)
        .map(|(a, b)| a.cholesky().expect("positive definite").solve(b))
        .collect()
}

/// Exercise 5: the lanes kernel with an explicit fused multiply-add.
#[inline(never)]
fn dot_fma(a: &[f32], b: &[f32]) -> f32 {
    let (ca, ra) = a.as_chunks::<16>();
    let (cb, rb) = b.as_chunks::<16>();
    let mut acc = [0.0f32; 16];
    for (x, y) in ca.iter().zip(cb) {
        for ((s, p), q) in acc.iter_mut().zip(x).zip(y) {
            *s = p.mul_add(*q, *s);
        }
    }
    acc.iter().sum::<f32>() + ra.iter().zip(rb).map(|(x, y)| x * y).sum::<f32>()
}

/// Exercise 6: k-means sums over fixed chunks, combined in chunk order.
fn cluster_sums(pts: &[[f64; 2]], centres: &[[f64; 2]]) -> Vec<[f64; 3]> {
    let k = centres.len();
    let parts: Vec<Vec<[f64; 3]>> = pts
        .par_chunks(1 << 14)
        .map(|chunk| {
            let mut s = vec![[0.0; 3]; k];
            for p in chunk {
                let d = |c: &[f64; 2]| (p[0] - c[0]).powi(2) + (p[1] - c[1]).powi(2);
                let j = (0..k)
                    .min_by(|&a, &b| d(&centres[a]).total_cmp(&d(&centres[b])))
                    .unwrap();
                s[j] = [s[j][0] + p[0], s[j][1] + p[1], s[j][2] + 1.0];
            }
            s
        })
        .collect(); // collect keeps chunk order, whichever thread ran each chunk
    let mut total = vec![[0.0; 3]; k];
    for part in &parts {
        for (t, s) in total.iter_mut().zip(part) {
            *t = [t[0] + s[0], t[1] + s[1], t[2] + s[2]];
        }
    }
    total
}

/// Exercise 7: a pointer chase over one slot per 128 bytes, in a fully random order or
/// grouped by 4 KiB page (all 32 slots of one page, in random order, then the next page).
fn chase(bytes: usize, by_page: bool, rng: &mut SplitMix64) -> f64 {
    let stride = 16; // usizes per 128 bytes
    let slots = bytes / 128;
    let mut order: Vec<usize> = (0..slots).collect();
    let shuffle = |v: &mut [usize], rng: &mut SplitMix64| {
        for i in (1..v.len()).rev() {
            v.swap(i, rng.below(i + 1));
        }
    };
    if by_page {
        let mut pages: Vec<usize> = (0..slots / 32).collect();
        shuffle(&mut pages, rng);
        order.clear();
        for p in pages {
            let mut inside: Vec<usize> = (p * 32..p * 32 + 32).collect();
            shuffle(&mut inside, rng);
            order.extend(inside);
        }
    } else {
        shuffle(&mut order, rng);
    }
    let mut next = vec![0usize; bytes / 8];
    for w in 0..slots {
        next[order[w] * stride] = order[(w + 1) % slots] * stride;
    }
    let steps = 1 << 23;
    let mut best = f64::INFINITY;
    for _ in 0..3 {
        let mut p = order[0] * stride;
        let t = Instant::now();
        for _ in 0..steps {
            p = next[p];
        }
        black_box(p);
        best = best.min(t.elapsed().as_secs_f64() * 1e9 / steps as f64);
    }
    best
}

/// Exercise 8: ikj with four rows of A at once, so each row of B loaded is used four times.
fn ikj4(a: &[f64], b: &[f64], c: &mut [f64], n: usize) {
    assert_eq!(n % 4, 0);
    c.fill(0.0);
    for (a4, c4) in a.chunks_exact(4 * n).zip(c.chunks_exact_mut(4 * n)) {
        let (c0, rest) = c4.split_at_mut(n);
        let (c1, rest) = rest.split_at_mut(n);
        let (c2, c3) = rest.split_at_mut(n);
        for (k, b_row) in b.chunks_exact(n).enumerate() {
            let (x0, x1, x2, x3) = (a4[k], a4[n + k], a4[2 * n + k], a4[3 * n + k]);
            let rows = c0
                .iter_mut()
                .zip(c1.iter_mut())
                .zip(c2.iter_mut())
                .zip(c3.iter_mut());
            for ((((y0, y1), y2), y3), &bk) in rows.zip(b_row) {
                *y0 += x0 * bk;
                *y1 += x1 * bk;
                *y2 += x2 * bk;
                *y3 += x3 * bk;
            }
        }
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let rides = data::load(data::RIDES)?;
    let target = if cfg!(target_feature = "avx512f") {
        "native"
    } else {
        "x86-64 baseline"
    };
    println!("compiled for: {target}");

    let u = normalize_rows(&rides.x);
    let worst = u
        .rows()
        .into_iter()
        .map(|r| (r.dot(&r).sqrt() - 1.0).abs())
        .fold(0.0, f64::max);
    println!("1. normalize_rows: largest |row length - 1| = {worst:.1e}");

    let k = rides.cities.len();
    let mut xtx = vec![Matrix3::<f64>::zeros(); k];
    let mut xty = vec![Vector3::<f64>::zeros(); k];
    for (row, &c) in rides.x.rows().into_iter().zip(&rides.city) {
        let v = Vector3::new(1.0, row[0], row[1]);
        xtx[c] += v * v.transpose();
        xty[c] += v * row[2];
    }
    for (c, name) in rides.cities.iter().enumerate() {
        let b = xtx[c].cholesky().expect("positive definite").solve(&xty[c]);
        println!(
            "2. {name:<9} base {:.3}, per km {:.4}, per minute {:+.5}",
            b[0], b[1], b[2]
        );
    }

    let s = array![
        [1.0, 2.0, 3.0],
        [1000.0, 1001.0, 1002.0],
        [-1000.0, 0.0, 1000.0]
    ];
    let p = softmax_rows(&s);
    println!(
        "3. softmax rows: {p:.4}\n   row sums {:.4}",
        p.sum_axis(Axis(1))
    );

    let seq_fit = seq_fit_fn(&rides);
    let (ms, _) = best_ms(5, || seq_fit_fn(&rides));
    println!("4. sequential normal equations: {ms:.1} ms");
    type Fit = fn(&data::Rides) -> Vec<Vector2<f64>>;
    for (name, f) in [
        ("fold per row", fit_parallel as Fit),
        ("chunks of 65,536 rows", fit_chunked),
    ] {
        for threads in [1, 2] {
            let pool = ThreadPoolBuilder::new().num_threads(threads).build()?;
            let (ms, fit) = pool.install(|| best_ms(5, || f(&rides)));
            let gap = fit
                .iter()
                .zip(&seq_fit)
                .map(|(a, b)| (a - b).amax())
                .fold(0.0, f64::max);
            println!(
                "   {name}, {threads} thread(s): {ms:.1} ms, largest gap to sequential {gap:.1e}"
            );
        }
    }

    let mut rng = SplitMix64::new(9);
    let n = 1 << 12;
    let (a, b) = (
        Aligned::new(&rng.vec_f32(n), 0),
        Aligned::new(&rng.vec_f32(n), 0),
    );
    let (a, b) = (a.as_slice(), b.as_slice());
    let time = |f: fn(&[f32], &[f32]) -> f32| {
        best_ms(5, || {
            (0..20_000)
                .map(|_| f(black_box(a), black_box(b)))
                .sum::<f32>()
        })
        .0 * 1e6
            / 20_000.0
    };
    println!(
        "5. 2^12 dot: lanes::<16> {:.0} ns, with mul_add {:.0} ns, results {:.4} {:.4}",
        time(dot_lanes::<16>),
        time(dot_fma),
        dot_lanes::<16>(a, b),
        dot_fma(a, b)
    );

    let pts: Vec<[f64; 2]> = rides.x.rows().into_iter().map(|r| [r[0], r[1]]).collect();
    let centres: Vec<[f64; 2]> = (0..6).map(|j| pts[j * 1000]).collect();
    let sums: Vec<Vec<[f64; 3]>> = [1, 2]
        .iter()
        .map(|&t| ThreadPoolBuilder::new().num_threads(t).build().unwrap())
        .map(|pool| pool.install(|| cluster_sums(&pts, &centres)))
        .collect();
    println!(
        "6. fixed-chunk k-means sums bit-identical for 1 and 2 threads: {}",
        sums[0] == sums[1]
    );

    println!("7. pointer chase, one slot per 128 B: fully random vs grouped by 4 KiB page");
    for mib in [8, 32, 64, 128, 256] {
        let r = chase(mib << 20, false, &mut rng);
        let g = chase(mib << 20, true, &mut rng);
        println!("   {mib:>3} MiB: random {r:6.1} ns, by page {g:6.1} ns");
    }

    print!("8. GFLOP/s, ikj vs ikj4:");
    for n in [256, 512, 1024] {
        let (a, b) = (rng.vec_f64(n * n), rng.vec_f64(n * n));
        let (mut c1, mut c2) = (vec![0.0; n * n], vec![0.0; n * n]);
        let flops = 2.0 * (n as f64).powi(3);
        let (t1, _) = best_ms(3, || ikj(&a, &b, &mut c1, n));
        let (t4, _) = best_ms(3, || ikj4(&a, &b, &mut c2, n));
        let same = c1.iter().zip(&c2).all(|(x, y)| (x - y).abs() < 1e-9);
        print!(
            "  n={n}: {:.1} vs {:.1} (same: {same})",
            flops / t1 / 1e6,
            flops / t4 / 1e6
        );
    }
    println!();
    Ok(())
}
