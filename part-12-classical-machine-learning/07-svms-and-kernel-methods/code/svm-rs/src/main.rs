use std::error::Error;
use std::time::Instant;
use svm_rs::{Data, Kernel, SvmModel, dcd_hinge, decision, dot, primal_hinge, smo};

/// Points row by row, the number of features, and the last column as labels.
type Labelled = (Vec<f64>, usize, Vec<f64>);

fn load(path: &str) -> Result<Labelled, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let (mut x, mut y, mut dim) = (Vec::new(), Vec::new(), 0);
    for line in text.lines().filter(|l| !l.is_empty()) {
        let row: Vec<f64> = line.split(',').map(str::parse).collect::<Result<_, _>>()?;
        dim = row.len() - 1;
        x.extend_from_slice(&row[..dim]);
        y.push(row[dim]);
    }
    Ok((x, dim, y))
}

fn load_column(path: &str) -> Result<Vec<f64>, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut out = Vec::new();
    for line in text.lines().filter(|l| !l.is_empty()) {
        for v in line.split(',') {
            out.push(v.parse()?);
        }
    }
    Ok(out)
}

/// Fastest of three runs in seconds, and the last run's result.
fn best_of<T>(mut f: impl FnMut() -> T) -> (f64, T) {
    let mut best = f64::INFINITY;
    let mut out = None;
    for _ in 0..3 {
        let t0 = Instant::now();
        out = Some(f());
        best = best.min(t0.elapsed().as_secs_f64());
    }
    (best, out.expect("ran at least once"))
}

fn accuracy(m: &SvmModel, d: &Data, y: &[f64], k: Kernel, x_te: &[f64], y_te: &[f64]) -> f64 {
    let dim = d.dim;
    let right = x_te
        .chunks_exact(dim)
        .zip(y_te)
        .filter(|(q, yt)| decision(m, d, y, k, q).signum() == **yt)
        .count();
    right as f64 / y_te.len() as f64
}

fn worked_example() {
    println!("worked example");
    let pts = vec![
        3.0, 1.0, 3.0, -1.0, 6.0, 1.0, 6.0, -1.0, 1.0, 0.0, 0.0, 1.0, 0.0, -1.0, -1.0, 0.0,
    ];
    let y = [1.0, 1.0, 1.0, 1.0, -1.0, -1.0, -1.0, -1.0];
    let d = Data::new(pts, 2);
    let m = smo(&d, &y, Kernel::Linear, 1e6, 1e-10, 1 << 20);
    let mut w = [0.0; 2];
    for (i, a) in m.alpha.iter().enumerate() {
        w[0] += a * y[i] * d.row(i)[0];
        w[1] += a * y[i] * d.row(i)[1];
    }
    let shown: Vec<String> = m.alpha.iter().map(|a| format!("{a:.4}")).collect();
    println!("  hard margin: alpha = [{}]", shown.join(", "));
    println!(
        "  w = ({:.6}, {:.6}), b = {:.6}, dual objective {:.6}, {} iterations",
        w[0], w[1], m.b, m.objective, m.iterations
    );
    let d1 = Data::new(vec![-2.0, -1.0, 1.0, 2.0], 1);
    let y1 = [1.0, -1.0, -1.0, 1.0];
    let k = Kernel::Poly {
        gamma: 1.0,
        coef0: 0.0,
        degree: 2,
    };
    let m1 = smo(&d1, &y1, k, 1e6, 1e-10, 1 << 20);
    let f: Vec<String> = [0.0, 1.5, 3.0]
        .iter()
        .map(|&x| format!("f({x}) = {:.6}", decision(&m1, &d1, &y1, k, &[x])))
        .collect();
    println!(
        "  kernel (x z)^2 on x = -2, -1, 1, 2: b = {:.6}; {}",
        m1.b,
        f.join(", ")
    );
}

fn against_sklearn() -> Result<(), Box<dyn Error>> {
    println!("\nagainst scikit-learn (files written by export_for_rust.py)");
    let (x_tr, dim, y_tr) = load("../python/bc_train.csv")?;
    let (x_te, _, y_te) = load("../python/bc_test.csv")?;
    let params = load_column("../python/bc_svc_params.csv")?;
    let (c, gamma, b_sk) = (params[0], params[1], params[2]);
    let alpha_sk = load_column("../python/bc_svc_alpha.csv")?;
    let f_sk = load_column("../python/bc_svc_decision.csv")?;
    let d = Data::new(x_tr.clone(), dim);
    let k = Kernel::Rbf { gamma };
    let m = smo(&d, &y_tr, k, c, 1e-3, 200 << 20);
    let q_dot = |a: &[f64]| -> f64 {
        // 1/2 a'Qa - sum(a) for scikit-learn's alphas
        let mut v = 0.0;
        for i in 0..a.len() {
            if a[i] > 0.0 {
                for j in 0..a.len() {
                    if a[j] > 0.0 {
                        v += a[i] * a[j] * y_tr[i] * y_tr[j] * k.eval(d.row(i), d.row(j));
                    }
                }
            }
        }
        0.5 * v - a.iter().sum::<f64>()
    };
    let n_sv = m.alpha.iter().filter(|&&a| a > 0.0).count();
    let n_sv_sk = alpha_sk.iter().filter(|&&a| a > 0.0).count();
    let max_alpha = m
        .alpha
        .iter()
        .zip(&alpha_sk)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    let (mut agree, mut max_f) = (0, 0.0f64);
    for (q, fs) in x_te.chunks_exact(dim).zip(&f_sk) {
        let f = decision(&m, &d, &y_tr, k, q);
        agree += usize::from(f.signum() == fs.signum());
        max_f = max_f.max((f - fs).abs());
    }
    println!(
        "  breast cancer, RBF, C = {c}: {} iterations; dual objective {:.6} (sklearn {:.6})",
        m.iterations,
        m.objective,
        q_dot(&alpha_sk)
    );
    println!(
        "    support vectors {n_sv} (sklearn {n_sv_sk}); b = {:.6} (sklearn {b_sk:.6}); max |alpha diff| {max_alpha:.1e}",
        m.b
    );
    println!(
        "    test: predictions agree on {agree}/{}; max |f diff| {max_f:.1e}; accuracy {:.4}",
        y_te.len(),
        accuracy(&m, &d, &y_tr, k, &x_te, &y_te)
    );
    let w_sk = load_column("../python/bc_linear_w.csv")?;
    let (w, _, epochs) = dcd_hinge(&x_tr, dim, &y_tr, 1.0, 1e-6, 100_000, 0);
    let max_w = w
        .iter()
        .zip(&w_sk)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    let acc = x_te
        .chunks_exact(dim)
        .zip(&y_te)
        .filter(|(q, yt)| (dot(&w[..dim], q) + w[dim]).signum() == **yt)
        .count() as f64
        / y_te.len() as f64;
    println!(
        "  breast cancer, linear, hinge, C = 1: {epochs} epochs; primal objective {:.6} (LinearSVC {:.6}); max |w diff| {max_w:.1e}; accuracy {acc:.4}",
        primal_hinge(&w, &x_tr, dim, &y_tr, 1.0),
        primal_hinge(&w_sk, &x_tr, dim, &y_tr, 1.0)
    );
    Ok(())
}

fn timings() -> Result<(), Box<dyn Error>> {
    let (x_all, dim, y_all) = load("../python/syn_train.csv")?;
    let (x_te, _, y_te) = load("../python/syn_test.csv")?;
    let k = Kernel::Rbf { gamma: 0.05 };
    println!(
        "\nRBF SVM, gamma = 0.05, C = 1, tol = 1e-3, 200 MB kernel cache, one thread; seconds, best of 3"
    );
    println!(
        "  test set {} points; synthetic data of timings.py",
        y_te.len()
    );
    println!(
        "       n        fit   iterations   rows computed   cached rows     SVs   predict    acc"
    );
    for n in [1000, 2000, 4000, 8000, 16000, 32000] {
        let d = Data::new(x_all[..n * dim].to_vec(), dim);
        let y = &y_all[..n];
        let (t_fit, m) = best_of(|| smo(&d, y, k, 1.0, 1e-3, 200 << 20));
        let (t_pred, acc) = best_of(|| accuracy(&m, &d, y, k, &x_te, &y_te));
        let n_sv = m.alpha.iter().filter(|&&a| a > 0.0).count();
        let capacity = ((200usize << 20) / (8 * n)).min(n);
        println!(
            "  {n:6}  {t_fit:9.3}  {:11}  {:14}  {capacity:12}  {n_sv:6}  {t_pred:8.3}  {acc:.4}",
            m.iterations, m.rows_computed
        );
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    worked_example();
    against_sklearn()?;
    timings()?;
    Ok(())
}
