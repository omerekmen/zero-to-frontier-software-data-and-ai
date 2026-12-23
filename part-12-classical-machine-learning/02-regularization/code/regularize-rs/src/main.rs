use regularize_rs::{GramBuilder, Scaling, Solver, elastic_net, path, ridge};
use std::time::Instant;

const NAMES: [&str; 10] = [
    "age", "sex", "bmi", "bp", "s1", "s2", "s3", "s4", "s5", "s6",
];

fn read_csv(path: &str) -> Result<Vec<Vec<f64>>, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut rows = Vec::new();
    for line in text.lines().skip(1).filter(|l| !l.is_empty()) {
        rows.push(line.split(',').map(str::parse).collect::<Result<_, _>>()?);
    }
    Ok(rows)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // 1. The worked example: five students, penalty on the slope in hours.
    let mut b = GramBuilder::new(1);
    for (x, y) in [(1.0, 2.0), (2.0, 4.0), (3.0, 5.0), (4.0, 4.0), (5.0, 5.0)] {
        b.add(&[x], y)?;
    }
    let g = b.finish(Scaling::CenterOnly)?;
    for lam in [0.4, 2.0] {
        let r = g.to_model(&ridge(&g, lam)?);
        let mut w = vec![0.0];
        elastic_net(&g, lam, 1.0, &mut w, Solver::default())?;
        let l = g.to_model(&w);
        println!(
            "lambda = {lam}: ridge {:.4} + {:.4} x, lasso {:.4} + {:.4} x",
            r.intercept, r.weights[0], l.intercept, l.weights[0]
        );
    }

    // 2. Diabetes: one pass builds the Gram matrix, then the whole lasso path.
    let rows = read_csv("../python/diabetes.csv")?;
    let mut b = GramBuilder::new(10);
    for row in &rows {
        b.add(&row[..10], row[10])?;
    }
    let g = b.finish(Scaling::Standardize)?;
    let tight = Solver {
        tol: 1e-12,
        ..Solver::default()
    };
    let w_ridge = ridge(&g, 1.0)?;
    let mut w_lasso = vec![0.0; 10];
    let sweeps = elastic_net(&g, 1.0, 1.0, &mut w_lasso, tight)?;
    println!("\ndiabetes, lambda = 1 (standardized units), lasso in {sweeps} sweeps");
    println!("  feature    ridge    lasso");
    for j in 0..10 {
        println!("  {:6} {:8.2} {:8.2}", NAMES[j], w_ridge[j], w_lasso[j]);
    }
    let pts = path(&g, 1.0, 100, 1e-3, tight)?;
    let reference = read_csv("../python/lasso_path.csv")?;
    let max_diff = pts
        .iter()
        .zip(&reference)
        .flat_map(|(pt, r)| pt.weights.iter().zip(&r[1..]).map(|(a, b)| (a - b).abs()))
        .fold(0.0, f64::max);
    let max_gap = pts
        .iter()
        .zip(&reference)
        .map(|(pt, r)| {
            let (ours, theirs) = (
                g.objective(&pt.weights, pt.lambda, 1.0),
                g.objective(&r[1..], pt.lambda, 1.0),
            );
            (ours - theirs).abs() / theirs
        })
        .fold(0.0, f64::max);
    let total: usize = pts.iter().map(|pt| pt.sweeps).sum();
    println!(
        "lasso path, 100 lambdas from {:.3}: {total} sweeps, max |Rust - Python| = {max_diff:.1e}",
        pts[0].lambda
    );
    println!("  objective values agree to {max_gap:.1e} (relative)");

    // 3. Scale: 1,000,000 rows x 10 features, of which 4 matter.
    let (n, d) = (1_000_000, 10);
    let mut state: u64 = 42;
    let mut uniform = move || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state >> 11) as f64 / (1u64 << 53) as f64 - 0.5
    };
    let true_w = [3.0, -2.0, 0.0, 0.0, 1.5, 0.0, 0.0, 0.0, 0.5, 0.0];
    let data: Vec<f64> = (0..n * d).map(|_| uniform()).collect();
    let targets: Vec<f64> = data
        .chunks_exact(d)
        .map(|row| 1.0 + row.iter().zip(&true_w).map(|(a, b)| a * b).sum::<f64>() + uniform())
        .collect();

    let t = Instant::now();
    let mut b = GramBuilder::new(d);
    for (row, &y) in data.chunks_exact(d).zip(&targets) {
        b.add(row, y)?;
    }
    let g = b.finish(Scaling::Standardize)?;
    let t_gram = t.elapsed().as_secs_f64();
    let t = Instant::now();
    let pts = path(&g, 1.0, 100, 1e-3, Solver::default())?;
    let t_path = t.elapsed().as_secs_f64();
    let t = Instant::now();
    let lam_max = g.lambda_max(1.0)?;
    let mut ridges = Vec::with_capacity(100);
    for k in 0..100 {
        ridges.push(ridge(&g, lam_max * 1e-3f64.powf(k as f64 / 99.0))?);
    }
    let t_ridge = t.elapsed().as_secs_f64();
    println!(
        "\n1,000,000 x 10: one pass to build the Gram matrix in {:.1} ms",
        t_gram * 1e3
    );
    println!(
        "  lasso path, 100 lambdas: {:.3} ms ({} sweeps)",
        t_path * 1e3,
        pts.iter().map(|pt| pt.sweeps).sum::<usize>()
    );
    println!("  ridge, the same 100 lambdas: {:.3} ms", t_ridge * 1e3);
    let last = g.to_model(&pts[99].weights);
    let support: Vec<&str> = (0..d)
        .filter(|&j| pts[60].weights[j] != 0.0)
        .map(|j| ["x0", "x1", "x2", "x3", "x4", "x5", "x6", "x7", "x8", "x9"][j])
        .collect();
    let max_err = last
        .weights
        .iter()
        .zip(&true_w)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    println!(
        "  at lambda = {:.4} the lasso keeps {}; at the end of the path max |w - w_true| = {max_err:.4}",
        pts[60].lambda,
        support.join(", ")
    );
    Ok(())
}
