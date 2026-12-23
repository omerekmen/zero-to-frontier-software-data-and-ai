use std::time::Instant;

use optim::{Adam, Optimizer, Outcome, Rosenbrock, Sgd, lbfgs, run};

/// A labelled way to build a fresh optimizer.
type Setting<P> = (String, Box<dyn Fn() -> P>);

/// Best (fewest updates) of several runs, with the setting that produced it and the wall time of that run.
fn best<P: Optimizer>(
    settings: &[Setting<P>],
    obj: &Rosenbrock,
    x0: &[f64],
) -> (String, Outcome, f64) {
    let mut winner: Option<(String, Outcome, f64)> = None;
    for (label, make) in settings {
        let mut opt = make();
        let t0 = Instant::now();
        let out = run(obj, &mut opt, x0, 1e-10, 200_000);
        let secs = t0.elapsed().as_secs_f64();
        if out.value <= 1e-10
            && winner
                .as_ref()
                .is_none_or(|w| out.iterations < w.1.iterations)
        {
            winner = Some((label.clone(), out, secs));
        }
    }
    winner.expect("no setting converged")
}

fn momentum_grid(nesterov: bool) -> Vec<Setting<Sgd>> {
    let mut grid: Vec<Setting<Sgd>> = Vec::new();
    for lr in [5e-5, 1e-4, 2e-4, 5e-4] {
        for m in [0.9, 0.99] {
            grid.push((
                format!("lr {lr:.0e}, momentum {m}"),
                Box::new(move || Sgd::new(2, lr, m, nesterov)),
            ));
        }
    }
    grid
}

fn main() {
    let r = Rosenbrock { n: 2 };
    let x0 = [-1.2, 1.0];
    println!("1. Rosenbrock from (-1.2, 1): updates until f < 1e-10, best setting of a small grid");
    println!("   method              best setting                   updates   gradients   time");
    let gd: Vec<Setting<Sgd>> = [2e-4, 5e-4, 1e-3, 1.5e-3]
        .into_iter()
        .map(|lr| {
            (
                format!("lr {lr:.1e}"),
                Box::new(move || Sgd::new(2, lr, 0.0, false)) as Box<dyn Fn() -> Sgd>,
            )
        })
        .collect();
    let adam: Vec<Setting<Adam>> = [1e-3, 1e-2, 0.1, 0.3, 1.0]
        .into_iter()
        .map(|lr| {
            (
                format!("lr {lr}"),
                Box::new(move || Adam::new(2, lr)) as Box<dyn Fn() -> Adam>,
            )
        })
        .collect();
    let rows = [
        ("gradient descent", best(&gd, &r, &x0)),
        ("heavy-ball momentum", best(&momentum_grid(false), &r, &x0)),
        ("Nesterov momentum", best(&momentum_grid(true), &r, &x0)),
        ("Adam", best(&adam, &r, &x0)),
    ];
    for (name, (label, out, secs)) in &rows {
        println!(
            "   {name:<19} {label:<30} {:7}   {:9}   {:6.2} ms",
            out.iterations,
            out.evaluations,
            secs * 1e3
        );
    }
    let t0 = Instant::now();
    let out = lbfgs(&r, &x0, 10, 1e-10, 10_000);
    let secs = t0.elapsed().as_secs_f64();
    println!(
        "   {:<19} {:<30} {:7}   {:9}   {:6.2} ms",
        "L-BFGS",
        "memory 10, Armijo line search",
        out.iterations,
        out.evaluations,
        secs * 1e3
    );
    println!(
        "   (L-BFGS ends at f = {:.1e}, x = ({:.10}, {:.10}))",
        out.value, out.x[0], out.x[1]
    );

    println!("\n2. L-BFGS (memory 10) on the extended Rosenbrock function as the dimension grows");
    println!(
        "   (n/2 independent 2-D copies, each started near (-1.2, 1) with random jitter; stop at |grad f| < 1e-6)"
    );
    println!(
        "   dimension    iterations   gradients   final f     time         memory for the pairs"
    );
    let mut rng = prob::Rng::seed(19);
    for n in [100, 10_000, 100_000] {
        let obj = Rosenbrock { n };
        let start: Vec<f64> = (0..n)
            .map(|i| if i % 2 == 0 { -1.2 } else { 1.0 } + 0.1 * rng.normal())
            .collect();
        let t0 = Instant::now();
        let out = lbfgs(&obj, &start, 10, 1e-6, 10_000);
        let secs = t0.elapsed().as_secs_f64();
        let mib = (2 * 10 * n * 8) as f64 / (1024.0 * 1024.0);
        println!(
            "   {n:>9}    {:10}   {:9}   {:.1e}   {:9.1} ms   {mib:8.2} MiB",
            out.iterations,
            out.evaluations,
            out.value,
            secs * 1e3
        );
    }
}
