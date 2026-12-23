//! Tests of the public interface: hand-computed numbers, brute force and invariants.

use ensembles_rs::Matrix;
use ensembles_rs::boosting::{self, Bins, Booster, Loss};
use ensembles_rs::forest::{self, Forest};

/// Repeatable pseudo-random numbers in 0..1.
fn uniform(seed: &mut u64) -> f32 {
    *seed = seed.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1);
    (*seed >> 40) as f32 / (1u64 << 24) as f32
}

fn one_tree(loss: Loss, max_depth: usize) -> boosting::Params {
    boosting::Params {
        loss,
        trees: 1,
        learning_rate: 1.0,
        max_depth,
        lambda: 1.0,
        gamma: 0.0,
        min_child_weight: 0.0,
        start: Some(0.0),
    }
}

/// The 14 students of the worked example: hours studied, and whether they passed.
const STUDENTS: [(f32, f32); 14] = [
    (1.0, 0.0),
    (2.0, 0.0),
    (2.0, 0.0),
    (3.0, 0.0),
    (4.0, 0.0),
    (4.0, 1.0),
    (5.0, 1.0),
    (6.0, 0.0),
    (6.0, 1.0),
    (7.0, 1.0),
    (8.0, 0.0),
    (9.0, 1.0),
    (9.0, 1.0),
    (1.0, 0.0),
];

#[test]
fn the_second_order_split_comes_out_as_by_hand() {
    let (x, y): (Vec<f32>, Vec<f32>) = STUDENTS.into_iter().unzip();
    let bins = Bins::new(&Matrix::from_rows(&x, 1));
    let booster = Booster::fit(&bins, &y, &one_tree(Loss::Logistic, 1));
    let tree = &booster.trees[0];
    assert_eq!((tree.nodes[0].threshold, tree.leaves()), (3.5, 2));
    assert!((booster.margin(&[3.0]) + 10.0 / 9.0).abs() < 1e-6); // -2.5 / 2.25
    assert!((booster.margin(&[3.5]) - 6.0 / 13.0).abs() < 1e-6); // 1.5 / 3.25
}

/// The largest gain over every feature, threshold and side for the missing values.
fn brute_force_gain(x: &[[f32; 3]], y: &[f32], lambda: f64) -> f64 {
    let score = |rows: &[usize]| {
        let g: f64 = rows.iter().map(|&i| f64::from(-y[i])).sum();
        g * g / (rows.len() as f64 + lambda)
    };
    let all: Vec<usize> = (0..y.len()).collect();
    let mut best = 0.0f64;
    for j in 0..3 {
        for t in x.iter().map(|row| row[j]).filter(|t| !t.is_nan()) {
            for missing_left in [true, false] {
                let left = |i: &usize| x[*i][j] < t || (x[*i][j].is_nan() && missing_left);
                let (a, b): (Vec<_>, Vec<_>) = all.iter().partition(|i| left(i));
                if !a.is_empty() && !b.is_empty() {
                    best = best.max(score(&a) + score(&b) - score(&all));
                }
            }
        }
    }
    best
}

#[test]
fn the_histogram_scan_finds_the_brute_force_best_split() {
    let mut seed = 1;
    for _ in 0..200 {
        let cell = |seed: &mut u64| match uniform(seed) {
            u if u < 0.2 => f32::NAN,
            u => (u * 10.0).floor(),
        };
        let x: Vec<[f32; 3]> = (0..30).map(|_| [0; 3].map(|_| cell(&mut seed))).collect();
        let y: Vec<f32> = (0..30).map(|_| uniform(&mut seed)).collect();
        let bins = Bins::new(&Matrix::from_rows(x.as_flattened(), 3));
        let booster = Booster::fit(&bins, &y, &one_tree(Loss::Squared, 1));
        // with rate 1 and start 0, the drop in the regularized loss is half the gain
        let loss: f64 = x
            .iter()
            .zip(&y)
            .map(|(row, y)| f64::from(y - booster.margin(row)).powi(2))
            .sum();
        let leaves = booster.trees[0].nodes.iter().filter(|node| node.left == 0);
        let penalty: f64 = leaves.map(|leaf| f64::from(leaf.value).powi(2)).sum();
        let total: f64 = y.iter().map(|&v| f64::from(v)).sum();
        let squares: f64 = y.iter().map(|&v| f64::from(v).powi(2)).sum();
        let gain = squares - (loss + penalty) - total * total / 31.0;
        assert!((gain - brute_force_gain(&x, &y, 1.0)).abs() < 1e-4);
    }
}

#[test]
fn every_boosting_round_lowers_the_training_loss() {
    let mut seed = 2;
    let x: Vec<f32> = (0..2000).map(|_| uniform(&mut seed)).collect();
    let y: Vec<f32> = x
        .as_chunks::<4>()
        .0
        .iter()
        .map(|r| (7.0 * r[0]).sin() + r[1] * r[2])
        .collect();
    let p = boosting::Params {
        trees: 50,
        learning_rate: 0.3,
        start: None,
        ..one_tree(Loss::Squared, 4)
    };
    let booster = Booster::fit(&Bins::new(&Matrix::from_rows(&x, 4)), &y, &p);
    let mut margins = vec![booster.start; y.len()];
    let mut last = f64::INFINITY;
    for tree in &booster.trees {
        let rows = x.as_chunks::<4>().0.iter();
        margins
            .iter_mut()
            .zip(rows)
            .for_each(|(f, row)| *f += tree.value(row));
        let loss: f64 = margins
            .iter()
            .zip(&y)
            .map(|(f, y)| f64::from(f - y).powi(2))
            .sum();
        assert!(loss < last);
        last = loss;
    }
}

#[test]
fn missing_values_follow_the_side_that_gains_more() {
    let x = [1.0, 2.0, 3.0, f32::NAN, f32::NAN];
    for (y, missing_like) in [
        ([0.0, 0.0, 5.0, 5.0, 5.0], 3.0),
        ([5.0, 5.0, 0.0, 5.0, 5.0], 1.0),
    ] {
        let bins = Bins::new(&Matrix::from_rows(&x, 1));
        let booster = Booster::fit(&bins, &y, &one_tree(Loss::Squared, 1));
        assert_eq!(booster.margin(&[f32::NAN]), booster.margin(&[missing_like]));
    }
}

fn noisy_circle(n: usize) -> (Vec<f32>, Vec<bool>) {
    let mut seed = 3;
    let x: Vec<f32> = (0..2 * n).map(|_| 2.0 * uniform(&mut seed) - 1.0).collect();
    let inside = |r: &[f32]| r[0] * r[0] + r[1] * r[1] < 0.6;
    let y = x
        .as_chunks::<2>()
        .0
        .iter()
        .map(|r| inside(r) != (uniform(&mut seed) < 0.1));
    let y = y.collect();
    (x, y)
}

#[test]
fn a_forest_does_not_depend_on_the_number_of_threads() {
    let (x, y) = noisy_circle(500);
    let x = Matrix::from_rows(&x, 2);
    let fit = |threads| {
        let p = forest::Params {
            trees: 20,
            features: 1,
            min_leaf: 1,
            seed: 7,
            threads,
        };
        Forest::fit(&x, &y, &p)
    };
    let (one, four) = (fit(1), fit(4));
    assert_eq!(one.trees, four.trees);
    assert_eq!(one.out_of_bag, four.out_of_bag);
}

#[test]
fn a_bootstrap_sample_misses_about_a_share_1_over_e_of_the_rows() {
    let (x, y) = noisy_circle(2000);
    let p = forest::Params {
        trees: 1,
        features: 2,
        min_leaf: 1,
        seed: 1,
        threads: 1,
    };
    let forest = Forest::fit(&Matrix::from_rows(&x, 2), &y, &p);
    let missed = forest.out_of_bag.iter().flatten().count() as f64 / 2000.0;
    assert!((missed - (-1.0f64).exp()).abs() < 0.04);
}
