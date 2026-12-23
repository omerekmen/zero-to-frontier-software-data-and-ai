//! Reverse vs forward mode on the running example and on Rosenbrock, then gradient descent.
//! Run with: cargo run --release

use std::hint::black_box;
use std::time::Instant;

use autodiff::{Tape, example, gradient_forward, gradient_reverse, rosenbrock};

fn best_of<T>(reps: usize, mut f: impl FnMut() -> T) -> (T, f64) {
    let mut best = f64::INFINITY;
    let mut out = None;
    for _ in 0..reps {
        let start = Instant::now();
        let r = f();
        best = best.min(start.elapsed().as_secs_f64());
        out = Some(r);
    }
    (out.expect("reps > 0"), best)
}

fn main() {
    // 1. The running example, with the tape it records.
    let tape = Tape::new();
    let (x1, x2) = (tape.var(2.0), tape.var(5.0));
    let f = example(x1, x2);
    let g = f.grad();
    println!(
        "log(x1) + x1*x2 - sin(x2) at (2, 5): f = {:.4}, gradient ({:.6}, {:.6}), {} tape entries",
        autodiff::Scalar::value(&f),
        g.wrt(&x1),
        g.wrt(&x2),
        tape.len()
    );

    // 2. Rosenbrock in 1,000 dimensions: one reverse sweep against 1,000 forward passes.
    let n = 1000;
    let x: Vec<f64> = (0..n)
        .map(|i| if i % 2 == 0 { -1.2 } else { 1.0 })
        .collect();
    let (_, t_plain) = best_of(200, || black_box(rosenbrock(black_box(&x))));
    let (rev, t_rev) = best_of(20, || gradient_reverse(|v| rosenbrock(v), black_box(&x)));
    let (fwd, t_fwd) = best_of(3, || gradient_forward(rosenbrock, &x));
    let max_diff = rev
        .iter()
        .zip(&fwd)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    println!("\nRosenbrock, n = {n}: max |reverse - forward| = {max_diff:.1e}");
    println!("  plain evaluation   {:9.2} us", t_plain * 1e6);
    println!(
        "  reverse gradient   {:9.1} us  ({:.1} x plain)",
        t_rev * 1e6,
        t_rev / t_plain
    );
    println!(
        "  forward gradient   {:9.1} us  ({:.0} x plain)",
        t_fwd * 1e6,
        t_fwd / t_plain
    );

    // 3. Gradient descent on the 2-D Rosenbrock valley from the classic start (-1.2, 1).
    //    The Hessian at the minimum (1, 1) has largest eigenvalue about 1001.6, so a step must stay
    //    below 2 / 1001.6 = 0.002 (chapter 1.4); 0.001 is safely inside.
    let mut p = vec![-1.2, 1.0];
    let lr = 0.001;
    println!("\ngradient descent on 2-D Rosenbrock, learning rate {lr}:");
    for step in 0..=40_000 {
        let grad = gradient_reverse(|v| rosenbrock(v), &p);
        if step % 10_000 == 0 {
            println!(
                "  step {step:6}: x = ({:.4}, {:.4}), f = {:.2e}",
                p[0],
                p[1],
                rosenbrock(&p)
            );
        }
        for (pi, gi) in p.iter_mut().zip(&grad) {
            *pi -= lr * gi;
        }
    }
}
