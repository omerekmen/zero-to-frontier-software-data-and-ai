//! Tests of the public interface; the reference answers are scikit-learn's.

use reduce_rs::{
    Matrix, Rng, dot,
    ica::Ica,
    pca::{Pca, eigen},
    tsne::{self, Affinities, Settings},
};

fn read(name: &str) -> Matrix {
    Matrix::read_csv(format!("../python/{name}.csv")).expect("run python/export_for_rust.py")
}

fn gap(a: &Matrix, b: &Matrix) -> f64 {
    assert_eq!((a.rows(), a.cols), (b.rows(), b.cols));
    a.data
        .iter()
        .zip(&b.data)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max)
}

fn random(rows: usize, cols: usize, seed: u64) -> Matrix {
    let mut rng = Rng(seed);
    Matrix::new((0..rows * cols).map(|_| rng.normal()).collect(), cols)
}

#[test]
fn two_coins_come_out_of_two_microphones() {
    let x = Matrix::new(vec![3.0, 3.0, 1.0, -1.0, -1.0, 1.0, -3.0, -3.0], 2);
    let pca = Pca::fit(&x, 2, 1);
    // 9 and 1 when divided by n = 4, as in the worked example
    assert!((pca.variances[0] - 12.0).abs() < 1e-9 && (pca.variances[1] - 4.0 / 3.0).abs() < 1e-9);
    let one = Pca::fit(&x, 1, 1);
    let lost = gap(&one.inverse(&one.transform(&x)), &x);
    assert!((lost - 1.0).abs() < 1e-9);
    let ica = Ica::fit(&x, &Matrix::new(vec![1.0, 0.3, 0.2, 1.0], 2), 1e-12);
    for s in &ica.sources(&x).data {
        assert!((s.abs() - 1.0).abs() < 1e-6);
    }
}

#[test]
fn pca_matches_scikit_learn_on_the_digits() {
    let x = read("digits");
    for threads in [1, 3] {
        let z = Pca::fit(&x, 10, threads).transform(&x);
        assert!(gap(&z, &read("digits_scores")) < 1e-8);
    }
}

#[test]
fn ica_matches_scikit_learn_on_the_heartbeat() {
    let x = read("mixture");
    let ica = Ica::fit(&x, &read("mixture_start"), 1e-10);
    assert!(gap(&ica.sources(&x), &read("mixture_sources")) < 1e-3);
}

#[test]
fn eigenvectors_put_a_matrix_together_again() {
    let b = random(12, 12, 1);
    let a = b.dots(&b);
    let (values, vectors) = eigen(a.clone());
    let mut scaled = vectors.clone();
    for (row, value) in scaled.data.as_chunks_mut::<12>().0.iter_mut().zip(&values) {
        row.iter_mut().for_each(|v| *v *= value);
    }
    let columns = |m: &Matrix| {
        Matrix::new(
            (0..12).flat_map(|j| m.iter().map(move |r| r[j])).collect(),
            12,
        )
    };
    assert!(gap(&columns(&vectors).times(&scaled), &a) < 1e-10);
    assert!(values.is_sorted_by(|a, b| a >= b));
}

#[test]
fn the_search_finds_the_nearest_points() {
    let x = random(300, 20, 2);
    for i in 0..300 {
        let d2 = |j| {
            x.row(i)
                .iter()
                .zip(x.row(j))
                .map(|(a, b): (&f64, &f64)| (a - b).powi(2))
                .sum()
        };
        let mut all: Vec<(f64, usize)> = (0..300).filter(|&j| j != i).map(|j| (d2(j), j)).collect();
        all.sort_by(|a, b| a.0.total_cmp(&b.0));
        let found: Vec<usize> = tsne::nearest(&x, i, 15).iter().map(|n| n.index).collect();
        assert_eq!(found, all[..15].iter().map(|a| a.1).collect::<Vec<_>>());
    }
}

#[test]
fn the_gradient_is_the_slope_of_the_divergence() {
    let p = Affinities::new(&random(60, 5, 3), 10.0, 2);
    let sum: f64 = p.0.iter().flatten().map(|(_, p)| p).sum();
    assert!((sum - 1.0).abs() < 1e-12);
    let y: Vec<[f64; 2]> = random(60, 2, 4).data.as_chunks().0.to_vec();
    let exact = Settings {
        steps: 0,
        theta: 0.0,
        threads: 1,
    };
    let g = tsne::gradient(&y, &p, 1.0, &exact);
    for (i, axis) in [(0, 0), (17, 1), (59, 0)] {
        let at = |step: f64| {
            let mut y = y.clone();
            y[i][axis] += step;
            tsne::divergence(&y, &p, &exact)
        };
        let slope = (at(1e-5) - at(-1e-5)) / 2e-5;
        assert!((g[i][axis] - slope).abs() < 1e-8);
    }
    let near = tsne::gradient(
        &y,
        &p,
        1.0,
        &Settings {
            theta: 0.5,
            threads: 3,
            ..exact
        },
    );
    let (a, b) = (
        Matrix::new(g.concat(), 120),
        Matrix::new(near.concat(), 120),
    );
    let error: Vec<f64> = a.data.iter().zip(&b.data).map(|(a, b)| a - b).collect();
    assert!(dot(&error, &error).sqrt() < 0.05 * dot(&a.data, &a.data).sqrt());
}

#[test]
fn the_map_of_the_digits_is_as_good_as_scikit_learns() {
    let x = read("digits");
    let p = Affinities::new(&x, 30.0, 2);
    let start = read("digits_start").data.as_chunks().0.to_vec();
    let set = Settings {
        steps: 1000,
        theta: 0.5,
        threads: 2,
    };
    let map = tsne::fit(&p, start, &set);
    // scikit-learn's own Barnes-Hut run ends at 0.754
    assert!(tsne::divergence(&map, &p, &set) < 0.78);
}
