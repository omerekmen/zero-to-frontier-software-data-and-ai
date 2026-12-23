//! Chapter 2.8, layer 3: numerical kernels written with iterators, and how accurate they are.

use ch2_8::kernels::{sum_kahan, sum_naive, sum_pairwise};
use ch2_8::{best_ms, data};

/// One pass over the data with `fold`: Welford's running mean and sum of squared deviations.
fn welford(x: impl Iterator<Item = f64>) -> (f64, f64) {
    let (n, mean, m2) = x.fold((0.0, 0.0, 0.0), |(n, mean, m2), v| {
        let n = n + 1.0;
        let d = v - mean;
        let mean = mean + d / n;
        (n, mean, m2 + d * (v - mean))
    });
    (mean, m2 / n)
}

/// The textbook shortcut var = E[x^2] - E[x]^2, also one pass, and fragile.
fn shortcut(x: impl Iterator<Item = f64>) -> f64 {
    let (n, s, s2) = x.fold((0.0, 0.0, 0.0), |(n, s, s2), v| {
        (n + 1.0, s + v, s2 + v * v)
    });
    s2 / n - (s / n) * (s / n)
}

fn logsumexp_naive(x: &[f64]) -> f64 {
    x.iter().map(|v| v.exp()).sum::<f64>().ln()
}

/// Subtract the largest value first, so the biggest exponential is exp(0) = 1.
fn logsumexp(x: &[f64]) -> f64 {
    let m = x.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    m + x.iter().map(|v| (v - m).exp()).sum::<f64>().ln()
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // 1. Ten million copies of 0.1 in f32. The exact sum of the stored value is known.
    let x = vec![0.1f32; 10_000_000];
    let exact = 0.1f32 as f64 * 1e7;
    println!("1. sum of 10,000,000 x 0.1f32; exact {exact:.4}");
    let (t, s) = best_ms(5, || sum_naive(&x));
    println!(
        "   naive running sum   {s:>14.4}  error {:>9.2e}  {t:5.1} ms",
        s as f64 - exact
    );
    let (t, s) = best_ms(5, || sum_pairwise(&x));
    println!(
        "   pairwise            {s:>14.4}  error {:>9.2e}  {t:5.1} ms",
        s as f64 - exact
    );
    let (t, s) = best_ms(5, || sum_kahan(&x));
    println!(
        "   Kahan               {s:>14.4}  error {:>9.2e}  {t:5.1} ms",
        s as f64 - exact
    );
    let (t, s) = best_ms(5, || x.iter().map(|&v| v as f64).sum::<f64>());
    println!(
        "   f64 running sum     {s:>14.4}  error {:>9.2e}  {t:5.1} ms",
        s - exact
    );

    // 2. Variance of the fares, then of the same fares shifted by a large constant.
    //    Shifting changes the mean but must not change the variance.
    let rides = data::load(data::RIDES)?;
    let fares = rides.x.column(2);
    for shift in [0.0, 1e6, 1e9] {
        let (_, var_w) = welford(fares.iter().map(|f| f + shift));
        let var_s = shortcut(fares.iter().map(|f| f + shift));
        println!("2. shift {shift:>8.0e}: Welford variance {var_w:.6}, E[x^2]-E[x]^2 {var_s:.6}");
    }

    // 3. log(sum(exp(x))) for large x, as in a softmax over large scores.
    let scores = [1000.0, 1001.0, 1002.0];
    println!(
        "3. logsumexp {scores:?}: naive {}, stable {:.4}",
        logsumexp_naive(&scores),
        logsumexp(&scores)
    );
    let lse = logsumexp(&scores);
    let softmax: Vec<f64> = scores.iter().map(|s| (s - lse).exp()).collect();
    println!(
        "   softmax {softmax:.4?}, sums to {:.4}",
        softmax.iter().sum::<f64>()
    );

    // 4. A rolling mean over 1,000 rides: re-summing each window, or a running sum.
    let f: Vec<f64> = fares.iter().copied().collect();
    let w = 1000;
    let (t_win, by_window) = best_ms(3, || {
        f.windows(w)
            .map(|win| win.iter().sum::<f64>() / w as f64)
            .collect::<Vec<_>>()
    });
    let (t_run, running) = best_ms(3, || {
        let mut out = Vec::with_capacity(f.len() - w + 1);
        let mut s: f64 = f[..w].iter().sum();
        out.push(s / w as f64);
        for (new, old) in f[w..].iter().zip(&f) {
            s += new - old; // add the ride entering the window, drop the one leaving
            out.push(s / w as f64);
        }
        out
    });
    let drift = by_window
        .iter()
        .zip(&running)
        .fold(0.0f64, |m, (a, b)| m.max((a - b).abs()));
    println!(
        "4. rolling mean, window {w}: windows() {t_win:.0} ms, running sum {t_run:.1} ms, largest difference {drift:.1e}"
    );
    Ok(())
}
