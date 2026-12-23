use knnnb_rs::{
    GaussianNb, KdTree, MultinomialNb, SplitMix64, brute_knn, brute_knn_blocked, brute_knn_with,
    sq_dist_scalar, standardize, vote,
};
use std::error::Error;
use std::time::Instant;

/// Points row by row, the number of features, and the labels.
type Labelled = (Vec<f64>, usize, Vec<usize>);

/// Rows of comma-separated numbers; the last column is returned separately as labels.
fn load(path: &str) -> Result<Labelled, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let (mut x, mut y, mut dim) = (Vec::new(), Vec::new(), 0);
    for line in text.lines().filter(|l| !l.is_empty()) {
        let row: Vec<f64> = line.split(',').map(str::parse).collect::<Result<_, _>>()?;
        dim = row.len() - 1;
        x.extend_from_slice(&row[..dim]);
        y.push(row[dim] as usize);
    }
    Ok((x, dim, y))
}

fn load_matrix(path: &str) -> Result<Vec<Vec<f64>>, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut out = Vec::new();
    for line in text.lines().filter(|l| !l.is_empty()) {
        out.push(line.split(',').map(str::parse).collect::<Result<_, _>>()?);
    }
    Ok(out)
}

/// Fastest of three runs in milliseconds, and the last run's result.
fn best_of<T>(mut f: impl FnMut() -> T) -> (f64, T) {
    let mut best = f64::INFINITY;
    let mut out = None;
    for _ in 0..3 {
        let t0 = Instant::now();
        out = Some(f());
        best = best.min(t0.elapsed().as_secs_f64() * 1000.0);
    }
    (best, out.expect("ran at least once"))
}

fn worked_example() {
    let fruit = [
        7.0, 150.0, 7.4, 170.0, 6.8, 140.0, 6.0, 175.0, 6.2, 190.0, 5.8, 165.0,
    ];
    let labels = [0, 0, 0, 1, 1, 1];
    let names = ["A1", "A2", "A3", "P1", "P2", "P3"];
    let query = [6.9, 168.0];
    println!("worked example: query width 6.9 cm, weight 168 g");
    let raw = brute_knn(&fruit, 2, &query, 3);
    let (z, mean, sd) = standardize(&fruit, 2);
    let q: Vec<f64> = (0..2).map(|j| (query[j] - mean[j]) / sd[j]).collect();
    let scaled = brute_knn(&z, 2, &q, 3);
    for (title, neigh) in [("raw", &raw), ("standardized", &scaled)] {
        let shown: Vec<String> = neigh
            .iter()
            .map(|n| format!("{} {:.3}", names[n.index], n.dist2.sqrt()))
            .collect();
        let class = ["apple", "pear"][vote(&labels, neigh, 2)];
        println!("  3-NN on {title:12}: {} -> {class}", shown.join(", "));
    }
    let g = GaussianNb::fit(&fruit, 2, &labels, 2, 0.0);
    let p = g.predict_log_proba(&query);
    println!(
        "  Gaussian naive Bayes: P(apple) = {:.6}, P(pear) = {:.2e}",
        p[0].exp(),
        p[1].exp()
    );
}

fn against_sklearn() -> Result<(), Box<dyn Error>> {
    println!("\nagainst scikit-learn (files written by export_for_rust.py)");
    let (x_tr, dim, y_tr) = load("../python/bc_train.csv")?;
    let (x_te, _, y_te) = load("../python/bc_test.csv")?;
    let sk = load_matrix("../python/bc_sklearn.csv")?;
    let tree = KdTree::build(&x_tr, dim, 30);
    let g = GaussianNb::fit(&x_tr, dim, &y_tr, 2, 1e-9);
    let (mut agree_knn, mut agree_tree, mut correct, mut agree_nb) = (0, 0, 0, 0);
    let mut max_diff: f64 = 0.0;
    for (i, q) in x_te.chunks_exact(dim).enumerate() {
        let pred = vote(&y_tr, &brute_knn(&x_tr, dim, q, 5), 2);
        let pred_tree = vote(&y_tr, &tree.knn(q, 5), 2);
        agree_knn += usize::from(pred == sk[i][0] as usize);
        agree_tree += usize::from(pred_tree == pred);
        correct += usize::from(pred == y_te[i]);
        agree_nb += usize::from(g.predict(q) == sk[i][1] as usize);
        for (c, lp) in g.predict_log_proba(q).iter().enumerate() {
            max_diff = max_diff.max((lp - sk[i][2 + c]).abs());
        }
    }
    let n = y_te.len();
    println!(
        "  breast cancer, 5-NN: accuracy {:.4}; agrees with sklearn on {agree_knn}/{n}, k-d tree with brute force on {agree_tree}/{n}",
        correct as f64 / n as f64
    );
    println!(
        "  breast cancer, Gaussian NB: agrees on {agree_nb}/{n}; max |log-proba diff| {max_diff:.1e}"
    );
    let (x_tr, dim, y_tr) = load("../python/digits_train.csv")?;
    let (x_te, _, _) = load("../python/digits_test.csv")?;
    let sk = load_matrix("../python/digits_sklearn.csv")?;
    let m = MultinomialNb::fit(&x_tr, dim, &y_tr, 10, 1.0);
    let (mut agree, mut max_diff) = (0, 0.0f64);
    for (i, q) in x_te.chunks_exact(dim).enumerate() {
        agree += usize::from(m.predict(q) == sk[i][0] as usize);
        for (c, lp) in m.predict_log_proba(q).iter().enumerate() {
            max_diff = max_diff.max((lp - sk[i][1 + c]).abs());
        }
    }
    println!(
        "  digits, multinomial NB: agrees on {agree}/{}; max |log-proba diff| {max_diff:.1e}",
        sk.len()
    );
    Ok(())
}

fn timings() {
    const N: usize = 100_000;
    const Q: usize = 1_000;
    const K: usize = 10;
    println!("\nexact {K}-NN, {N} points, {Q} queries, one thread, milliseconds, best of 3");
    println!("  uniform points in [0, 1]^d");
    println!("      d   brute, one sum   brute, 8 sums   brute, tiled   k-d build   k-d query");
    let mut rng = SplitMix64(42);
    let run = |dim: usize, pts: &[f64], qs: &[f64]| {
        let (t_scalar, _): (f64, Vec<_>) = best_of(|| {
            qs.chunks_exact(dim)
                .map(|q| brute_knn_with(pts, dim, q, K, sq_dist_scalar))
                .collect()
        });
        let (t_brute, truth): (f64, Vec<_>) = best_of(|| {
            qs.chunks_exact(dim)
                .map(|q| brute_knn(pts, dim, q, K))
                .collect()
        });
        let (t_tiled, tiled) = best_of(|| brute_knn_blocked(pts, dim, qs, K));
        assert_eq!(
            tiled, truth,
            "tiled and plain brute force disagree at d = {dim}"
        );
        let (t_build, tree) = best_of(|| KdTree::build(pts, dim, 30));
        let (t_query, found): (f64, Vec<_>) =
            best_of(|| qs.chunks_exact(dim).map(|q| tree.knn(q, K)).collect());
        assert_eq!(
            found, truth,
            "k-d tree and brute force disagree at d = {dim}"
        );
        (t_scalar, t_brute, t_tiled, t_build, t_query)
    };
    for dim in [2, 4, 8, 16, 32, 64] {
        let pts: Vec<f64> = (0..N * dim).map(|_| rng.next_f64()).collect();
        let qs: Vec<f64> = (0..Q * dim).map(|_| rng.next_f64()).collect();
        let (s, b, t, tb, tq) = run(dim, &pts, &qs);
        println!("  {dim:5}  {s:15.1}  {b:14.1}  {t:13.1}  {tb:10.1}  {tq:10.1}");
    }
    // four orthonormal directions in 64 dimensions (Gram-Schmidt on Gaussian vectors)
    let mut basis: Vec<Vec<f64>> = Vec::new();
    while basis.len() < 4 {
        let mut v: Vec<f64> = (0..64).map(|_| rng.next_gaussian()).collect();
        for b in &basis {
            let dot: f64 = v.iter().zip(b).map(|(x, y)| x * y).sum();
            v.iter_mut().zip(b).for_each(|(x, y)| *x -= dot * y);
        }
        let norm = v.iter().map(|x| x * x).sum::<f64>().sqrt();
        basis.push(v.iter().map(|x| x / norm).collect());
    }
    let mut embed = |count: usize| -> Vec<f64> {
        let mut out = vec![0.0; count * 64];
        for row in out.as_chunks_mut::<64>().0 {
            for b in &basis {
                let c = rng.next_f64();
                row.iter_mut().zip(b).for_each(|(x, y)| *x += c * y);
            }
        }
        out
    };
    let pts = embed(N);
    let qs = embed(Q);
    println!("  points on a random 4-dimensional plane inside 64 dimensions");
    let (s, b, t, tb, tq) = run(64, &pts, &qs);
    println!(
        "  {:5}  {s:15.1}  {b:14.1}  {t:13.1}  {tb:10.1}  {tq:10.1}",
        64
    );
}

fn main() -> Result<(), Box<dyn Error>> {
    worked_example();
    against_sklearn()?;
    timings();
    Ok(())
}
