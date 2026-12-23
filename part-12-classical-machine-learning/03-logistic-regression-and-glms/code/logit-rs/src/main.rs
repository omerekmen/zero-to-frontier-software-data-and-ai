use logit_rs::{Family, Glm};
use std::collections::HashMap;
use std::time::Instant;

type Table = (Vec<String>, Vec<Vec<f64>>);

fn read_csv(path: &str) -> Result<Table, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut lines = text.lines();
    let header = lines.next().ok_or("empty file")?;
    let names = header.split(',').map(str::to_string).collect();
    let mut rows = Vec::new();
    for line in lines.filter(|l| !l.is_empty()) {
        rows.push(line.split(',').map(str::parse).collect::<Result<_, _>>()?);
    }
    Ok((names, rows))
}

/// The reference fits written by python/export_data.py, by name.
fn read_reference(path: &str) -> Result<HashMap<String, Vec<f64>>, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut out: HashMap<String, Vec<f64>> = HashMap::new();
    for line in text.lines().skip(1) {
        let mut parts = line.split(',');
        let (name, _, value) = (parts.next(), parts.next(), parts.next());
        if let (Some(name), Some(value)) = (name, value) {
            out.entry(name.to_string())
                .or_default()
                .push(value.parse()?);
        }
    }
    Ok(out)
}

/// Picks columns from a table and standardizes them (population standard deviation).
fn standardized(rows: &[Vec<f64>], cols: &[usize]) -> Vec<f64> {
    let n = rows.len() as f64;
    let stats: Vec<(f64, f64)> = cols
        .iter()
        .map(|&c| {
            let mean = rows.iter().map(|r| r[c]).sum::<f64>() / n;
            let var = rows.iter().map(|r| (r[c] - mean).powi(2)).sum::<f64>() / n;
            (mean, var.sqrt())
        })
        .collect();
    rows.iter()
        .flat_map(|r| cols.iter().zip(&stats).map(|(&c, (m, s))| (r[c] - m) / s))
        .collect()
}

fn max_diff(a: &[f64], b: &[f64]) -> f64 {
    a.iter()
        .zip(b)
        .map(|(x, y)| (x - y).abs())
        .fold(0.0, f64::max)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let reference = read_reference("../python/reference.csv")?;

    // 1. The worked example: 20 students, attended the revision session or not.
    let x: Vec<f64> = (0..20).map(|i| if i < 10 { 1.0 } else { 0.0 }).collect();
    let y = [[1.0; 8].as_slice(), &[0.0; 2], &[1.0; 4], &[0.0; 6]].concat();
    let fit = Glm::new(Family::Logistic).fit(&x, &y, 1)?;
    println!(
        "revision session: intercept {:.4}, slope {:.4} (log 6 = {:.4}), s.e. {:.4}, {} iterations",
        fit.weights[0],
        fit.weights[1],
        6.0f64.ln(),
        fit.std_errors[1],
        fit.iterations
    );

    // 2. Breast cancer, three standardized features: against statsmodels.
    let (names, rows) = read_csv("../python/breast_cancer.csv")?;
    let col = |name: &str| names.iter().position(|c| c == name).unwrap();
    let target = col("malignant");
    let y: Vec<f64> = rows.iter().map(|r| r[target]).collect();
    let three = [
        col("mean_radius"),
        col("mean_texture"),
        col("mean_concave_points"),
    ];
    let x3 = standardized(&rows, &three);
    let fit = Glm::new(Family::Logistic).fit(&x3, &y, 3)?;
    println!("\nbreast cancer, 3 features: {} iterations", fit.iterations);
    println!(
        "  weights {:?}",
        fit.weights
            .iter()
            .map(|w| (w * 1e3).round() / 1e3)
            .collect::<Vec<_>>()
    );
    println!(
        "  max |Rust - statsmodels|: weights {:.1e}, standard errors {:.1e}",
        max_diff(&fit.weights, &reference["logit3"]),
        max_diff(&fit.std_errors, &reference["logit3_se"])
    );

    // 3. All 30 features: separated without a penalty, fine with alpha = 1.
    let all: Vec<usize> = (0..30).collect();
    let x30 = standardized(&rows, &all);
    match Glm::new(Family::Logistic).fit(&x30, &y, 30) {
        Ok(f) => println!("\n30 features, no penalty: fitted?! {:?}", &f.weights[..3]),
        Err(e) => println!("\n30 features, no penalty: {e}"),
    }
    let fit = Glm::new(Family::Logistic).alpha(1.0).fit(&x30, &y, 30)?;
    println!(
        "30 features, alpha = 1: {} iterations, max |Rust - scikit-learn| = {:.1e}",
        fit.iterations,
        max_diff(&fit.weights, &reference["ridge30"])
    );

    // 4. Poisson regression on the RAND data: against statsmodels.
    let (_, rows) = read_csv("../python/randhie.csv")?;
    let p = rows[0].len() - 1; // the last column is the count
    let y: Vec<f64> = rows.iter().map(|r| r[p]).collect();
    let x: Vec<f64> = rows.iter().flat_map(|r| r[..p].to_vec()).collect();
    let fit = Glm::new(Family::Poisson).fit(&x, &y, p)?;
    let pearson: f64 = x
        .chunks_exact(p)
        .zip(&y)
        .map(|(r, yi)| {
            let mu = Family::Poisson.mean(fit.linear_predictor(r));
            (yi - mu).powi(2) / mu
        })
        .sum();
    println!(
        "\nPoisson, {} person-years: {} iterations, max |Rust - statsmodels| = {:.1e}",
        y.len(),
        fit.iterations,
        max_diff(&fit.weights, &reference["poisson"])
    );
    println!(
        "  deviance {:.1}, Pearson dispersion {:.2}",
        fit.deviance,
        pearson / (y.len() - p - 1) as f64
    );

    // 5. Scale: 1,000,000 rows x 10 features.
    let (n, p) = (1_000_000, 10);
    let mut state: u64 = 42;
    let mut uniform = move || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state >> 11) as f64 / (1u64 << 53) as f64
    };
    let w_true = [0.5, -1.0, 0.75, 0.0, 0.0, 0.25, 0.0, -0.5, 0.0, 0.1];
    // features uniform on (-1.7, 1.7), close to unit variance
    let x: Vec<f64> = (0..n * p).map(|_| 3.4 * (uniform() - 0.5)).collect();
    let y: Vec<f64> = x
        .chunks_exact(p)
        .map(|r| {
            let prob = Family::Logistic
                .mean(-1.0 + r.iter().zip(&w_true).map(|(a, b)| a * b).sum::<f64>());
            f64::from(uniform() < prob)
        })
        .collect();
    let t = Instant::now();
    let fit = Glm::new(Family::Logistic).fit(&x, &y, p)?;
    let secs = t.elapsed().as_secs_f64();
    println!(
        "\n1,000,000 x 10 logistic: {} iterations, {} passes, {:.1} ms ({:.1} ms per pass)",
        fit.iterations,
        fit.passes,
        secs * 1e3,
        secs * 1e3 / fit.passes as f64
    );
    println!(
        "  max |w - w_true| = {:.4}, intercept {:.4}",
        max_diff(&fit.weights[1..], &w_true),
        fit.weights[0]
    );
    Ok(())
}
