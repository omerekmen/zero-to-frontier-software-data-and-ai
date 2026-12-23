//! linfa-bayes and linfa-nn 0.9.0 checked against scikit-learn and against knnnb-rs, and
//! brute-force search written as a matrix product with ndarray.

use knnnb_rs::{MultinomialNb as OurMultinomial, Neighbour, SplitMix64, TopK, brute_knn_blocked};
use linfa::prelude::*;
use linfa_bayes::{GaussianNb, MultinomialNb, NaiveBayes};
use linfa_nn::{CommonNearestNeighbour, NearestNeighbour, distance::L2Dist};
use ndarray::linalg::general_mat_mul;
use ndarray::{Array1, Array2, ArrayView1, s};
use std::error::Error;
use std::time::Instant;

type Table = (Array2<f64>, Array1<usize>);

/// Comma-separated rows; the last column is the label.
fn load(path: &str) -> Result<Table, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let rows: Vec<Vec<f64>> = text
        .lines()
        .filter(|l| !l.is_empty())
        .map(|l| l.split(',').map(str::parse).collect())
        .collect::<Result<_, _>>()?;
    let dim = rows[0].len() - 1;
    let x = Array2::from_shape_fn((rows.len(), dim), |(i, j)| rows[i][j]);
    let y = rows.iter().map(|r| r[dim] as usize).collect();
    Ok((x, y))
}

fn load_matrix(path: &str) -> Result<Vec<Vec<f64>>, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    Ok(text
        .lines()
        .filter(|l| !l.is_empty())
        .map(|l| l.split(',').map(str::parse).collect())
        .collect::<Result<_, _>>()?)
}

fn naive_bayes() -> Result<(), Box<dyn Error>> {
    println!("linfa-bayes 0.9.0 against scikit-learn");
    let (x_tr, y_tr) = load("../python/bc_train.csv")?;
    let (x_te, _) = load("../python/bc_test.csv")?;
    let sk = load_matrix("../python/bc_sklearn.csv")?;
    let model = GaussianNb::params().fit(&Dataset::new(x_tr, y_tr))?;
    let pred = model.predict(&x_te);
    let (log_proba, _) = model.predict_log_proba(x_te.view());
    let agree = pred
        .iter()
        .zip(&sk)
        .filter(|(p, s)| **p == s[1] as usize)
        .count();
    let mut max_diff: f64 = 0.0;
    for (i, row) in log_proba.rows().into_iter().enumerate() {
        for (c, v) in row.iter().enumerate() {
            max_diff = max_diff.max((v - sk[i][2 + c]).abs());
        }
    }
    println!(
        "  breast cancer, GaussianNb: agrees on {agree}/{}; max |log-proba diff| {max_diff:.1e}",
        sk.len()
    );

    let (x_tr, y_tr) = load("../python/digits_train.csv")?;
    let (x_te, _) = load("../python/digits_test.csv")?;
    let sk = load_matrix("../python/digits_sklearn.csv")?;
    let ours = OurMultinomial::fit(
        x_tr.as_slice().expect("standard layout"),
        x_tr.ncols(),
        y_tr.as_slice().expect("contiguous"),
        10,
        1.0,
    );
    let model = MultinomialNb::params()
        .alpha(1.0)
        .fit(&Dataset::new(x_tr, y_tr))?;
    let pred = model.predict(&x_te);
    let agree = pred
        .iter()
        .zip(&sk)
        .filter(|(p, s)| **p == s[0] as usize)
        .count();
    let (log_proba, _) = model.predict_log_proba(x_te.view());
    let bad_rows = log_proba
        .rows()
        .into_iter()
        .filter(|r| r.iter().any(|v| !v.is_finite()))
        .count();
    let mut max_diff: f64 = 0.0;
    let mut finite_rows = 0;
    for (i, row) in log_proba.rows().into_iter().enumerate() {
        if row.iter().all(|v| v.is_finite()) {
            finite_rows += 1;
            for (c, v) in row.iter().enumerate() {
                max_diff = max_diff.max((v - sk[i][1 + c]).abs());
            }
        }
    }
    println!(
        "  digits, MultinomialNb: predictions agree on {agree}/{}; log-probabilities not finite \
         for {bad_rows} test images; max |diff| on the other {finite_rows}: {max_diff:.1e}",
        sk.len()
    );
    let jll = ours.joint_log_likelihood(x_te.row(0).as_slice().expect("contiguous"));
    let top = jll.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    println!(
        "  first test image: largest joint log-likelihood {top:.1}, so exp() of every class \
         underflows to {:e}",
        top.exp()
    );
    let ours_lp = ours.predict_log_proba(x_te.row(0).as_slice().expect("contiguous"));
    println!(
        "  knnnb-rs subtracts the maximum first: its log P(class) for that image {:.3e} \
         (sklearn {:.3e}); linfa gives {}",
        ours_lp[sk[0][0] as usize],
        sk[0][1 + sk[0][0] as usize],
        log_proba[[0, sk[0][0] as usize]]
    );
    Ok(())
}

fn neighbours() -> Result<(), Box<dyn Error>> {
    const N: usize = 100_000;
    const Q: usize = 1_000;
    const K: usize = 10;
    println!(
        "\nlinfa-nn 0.9.0: exact {K}-NN, {N} uniform points, {Q} queries, milliseconds, best of 3"
    );
    println!(
        "      d   linear search    k-d build    k-d query   ball build   ball query   matches knnnb-rs"
    );
    let mut rng = SplitMix64(42);
    for dim in [2, 8, 32] {
        let pts: Vec<f64> = (0..N * dim).map(|_| rng.next_f64()).collect();
        let qs: Vec<f64> = (0..Q * dim).map(|_| rng.next_f64()).collect();
        let truth = brute_knn_blocked(&pts, dim, &qs, K);
        let points = Array2::from_shape_vec((N, dim), pts)?;
        let queries = Array2::from_shape_vec((Q, dim), qs)?;
        let mut cells = Vec::new();
        let mut all_match = true;
        for algo in [
            CommonNearestNeighbour::LinearSearch,
            CommonNearestNeighbour::KdTree,
            CommonNearestNeighbour::BallTree,
        ] {
            let (mut build, mut query) = (f64::INFINITY, f64::INFINITY);
            for _ in 0..3 {
                let t0 = Instant::now();
                let index = algo.from_batch_with_leaf_size(&points, 30, L2Dist)?;
                build = build.min(t0.elapsed().as_secs_f64() * 1e3);
                let t0 = Instant::now();
                let found: Vec<Vec<usize>> = queries
                    .rows()
                    .into_iter()
                    .map(|q: ArrayView1<f64>| {
                        index
                            .k_nearest(q, K)
                            .map(|v| v.into_iter().map(|(_, i)| i).collect())
                    })
                    .collect::<Result<_, _>>()?;
                query = query.min(t0.elapsed().as_secs_f64() * 1e3);
                for (got, want) in found.iter().zip(&truth) {
                    let want: Vec<usize> = want.iter().map(|n| n.index).collect();
                    all_match &= *got == want;
                }
            }
            if algo == CommonNearestNeighbour::LinearSearch {
                cells.push(format!("{query:14.1}"));
            } else {
                cells.push(format!("{build:11.1}  {query:11.1}"));
            }
        }
        println!("  {dim:5}  {}  {all_match:>17}", cells.join("  "));
    }
    Ok(())
}

/// Exact k-NN with the distances computed as a matrix product, as scikit-learn and FAISS do:
/// |q - p|^2 = |q|^2 - 2 q.p + |p|^2. The |q|^2 term is the same for every point of one
/// query, so it does not change the ranking and is left out.
fn matrix_product_knn(points: &Array2<f64>, queries: &Array2<f64>, k: usize) -> Vec<Vec<usize>> {
    const QUERY_BLOCK: usize = 256;
    const POINT_BLOCK: usize = 4096; // a 256 x 4096 block of products is 8 MB
    let (n, nq) = (points.nrows(), queries.nrows());
    let p_sq: Vec<f64> = points.rows().into_iter().map(|r| r.dot(&r)).collect();
    let mut tops: Vec<TopK> = (0..nq).map(|_| TopK::new(k)).collect();
    let mut prod = Array2::<f64>::zeros((QUERY_BLOCK, POINT_BLOCK));
    for q0 in (0..nq).step_by(QUERY_BLOCK) {
        let qb = queries.slice(s![q0..(q0 + QUERY_BLOCK).min(nq), ..]);
        for p0 in (0..n).step_by(POINT_BLOCK) {
            let p1 = (p0 + POINT_BLOCK).min(n);
            let pb = points.slice(s![p0..p1, ..]);
            let mut block = prod.slice_mut(s![..qb.nrows(), ..p1 - p0]);
            general_mat_mul(-2.0, &qb, &pb.t(), 0.0, &mut block); // block = -2 Q P^T
            for (row, top) in block.rows().into_iter().zip(&mut tops[q0..]) {
                for (j, v) in row.iter().enumerate() {
                    let dist2 = v + p_sq[p0 + j];
                    if dist2 <= top.worst() {
                        top.push(Neighbour {
                            dist2,
                            index: p0 + j,
                        });
                    }
                }
            }
        }
    }
    tops.into_iter()
        .map(|t| t.into_sorted().iter().map(|nb| nb.index).collect())
        .collect()
}

fn matrix_product() -> Result<(), Box<dyn Error>> {
    const N: usize = 100_000;
    const Q: usize = 1_000;
    const K: usize = 10;
    println!(
        "\nbrute force as a matrix product (ndarray 0.16, matrixmultiply): exact {K}-NN, {N} uniform points, {Q} queries"
    );
    println!("      d   milliseconds, best of 3   matches knnnb-rs");
    let mut rng = SplitMix64(42);
    for dim in [2, 4, 8, 16, 32, 64] {
        let pts: Vec<f64> = (0..N * dim).map(|_| rng.next_f64()).collect();
        let qs: Vec<f64> = (0..Q * dim).map(|_| rng.next_f64()).collect();
        let truth: Vec<Vec<usize>> = brute_knn_blocked(&pts, dim, &qs, K)
            .into_iter()
            .map(|v| v.iter().map(|nb| nb.index).collect())
            .collect();
        let points = Array2::from_shape_vec((N, dim), pts)?;
        let queries = Array2::from_shape_vec((Q, dim), qs)?;
        let mut best = f64::INFINITY;
        let mut found = Vec::new();
        for _ in 0..3 {
            let t0 = Instant::now();
            found = matrix_product_knn(&points, &queries, K);
            best = best.min(t0.elapsed().as_secs_f64() * 1e3);
        }
        let matches = found.iter().zip(&truth).filter(|(a, b)| a == b).count();
        println!("  {dim:5}  {best:24.1}   {matches:>9}/{Q}");
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    naive_bayes()?;
    neighbours()?;
    matrix_product()?;
    Ok(())
}
