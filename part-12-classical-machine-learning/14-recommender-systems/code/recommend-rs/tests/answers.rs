//! The worked example, and small cases that can be computed in another way.

use recommend_rs::data::Table;
use recommend_rs::factors::{Factors, Settings, fold_in, shared};
use recommend_rs::linalg::{add_products, dot, solve};
use recommend_rs::lists::{best, ndcg};
use recommend_rs::neighbours::Neighbours;
use recommend_rs::search::{Catalogue, Reader};
use recommend_rs::trial::Random;

const K: usize = 16;

fn close(a: f32, b: f32) {
    assert!((a - b).abs() < 1e-3, "{a} is not {b}");
}

/// Vectors of sixteen numbers, of which only the first ones are given.
fn vectors(rows: &[&[f32]]) -> Vec<f32> {
    let row = |r: &&[f32]| {
        r.iter()
            .copied()
            .chain(std::iter::repeat(0.0))
            .take(K)
            .collect::<Vec<_>>()
    };
    rows.iter().flat_map(row).collect()
}

fn random(length: usize) -> Vec<f32> {
    let mut random = Random::new(1);
    (0..length).map(|_| random.uniform() - 0.5).collect()
}

/// Six readers of three books, as in problem 2.
fn six_readers() -> Table {
    let pairs = [
        (0, 0),
        (1, 0),
        (1, 1),
        (2, 0),
        (2, 1),
        (3, 1),
        (3, 2),
        (4, 1),
        (4, 2),
        (5, 2),
    ];
    Table::new(6, 3, pairs.into_iter())
}

#[test]
fn one_step_with_one_number_per_book() {
    let books = vectors(&[&[1.0], &[0.8], &[-0.5], &[0.1]]);
    for (known, answer) in [(&[0u32, 1][..], 0.933), (&[0, 1, 2], 0.596)] {
        let lambda = 0.1 / (known.len() as f32 + 0.1 * 4.0);
        let settings = Settings {
            k: K,
            alpha: 0.1,
            lambda,
            sweeps: 1,
            threads: 1,
        };
        let mut p = vec![0.0; K];
        fold_in(known, &books, &shared(&books, K, 0.1), settings, &mut p);
        close(p[0], answer);
    }
}

#[test]
fn one_step_with_two_numbers_per_book() {
    let books = vectors(&[&[1.0, 0.0], &[1.0, 1.0], &[0.0, 1.0]]);
    let settings = Settings {
        k: K,
        alpha: 0.5,
        lambda: 0.5 / 3.5,
        sweeps: 1,
        threads: 1,
    };
    let mut p = vec![0.0; K];
    fold_in(&[0, 1], &books, &shared(&books, K, 0.5), settings, &mut p);
    close(p[0], 0.538);
    close(p[1], 0.077);
}

#[test]
fn cosines_of_six_readers() {
    let near = Neighbours::fit(&six_readers(), 2, 2);
    let mut scores = [0.0; 3];
    near.scores(&[1], &mut scores);
    close(scores[0], 0.577);
    close(scores[2], 0.577);
    near.scores(&[0], &mut scores);
    close(scores[2], 0.0);
}

#[test]
fn a_list_with_two_hits() {
    let value = ndcg(&[10, 1, 11, 2, 12], &[1, 2, 3]);
    assert!((value - 0.498).abs() < 1e-3);
    assert_eq!(ndcg(&[1, 2, 3, 4, 5], &[1, 2, 3]), 1.0);
}

#[test]
fn known_books_are_left_out() {
    let scores = [0.1, 0.9, 0.5, 0.7, 0.3];
    assert_eq!(best(&scores, &[1, 4], 2), [3, 2]);
}

#[test]
fn products_of_eight_vectors() {
    let k = 48;
    let values = random(8 * k);
    let mut sum = vec![0.0; k * k];
    add_products(&mut sum, k, std::array::from_fn(|i| &values[i * k..][..k]));
    for i in 0..k {
        for j in i..k {
            let naive: f32 = (0..8).map(|v| values[v * k + i] * values[v * k + j]).sum();
            close(sum[i * k + j], naive);
        }
    }
}

#[test]
fn a_system_of_equations() {
    let k = 48;
    let values = random(80 * k);
    let mut a = shared(&values, k, 1.0);
    (0..k).for_each(|i| a[i * k + i] += 1.0);
    let x = random(k);
    let entry = |i: usize, j: usize| a[i.min(j) * k + i.max(j)];
    let mut b: Vec<f32> = (0..k)
        .map(|i| (0..k).map(|j| entry(i, j) * x[j]).sum())
        .collect();
    solve(&mut a, k, &mut b);
    b.iter()
        .zip(&x)
        .for_each(|(found, wanted)| close(*found, *wanted));
}

#[test]
fn rows_and_columns_change_places() {
    let table = six_readers();
    let turned = table.turned();
    assert_eq!(
        (turned.row(0), turned.row(1)),
        (&[0, 1, 2][..], &[1, 2, 3, 4][..])
    );
    let again = turned.turned();
    assert!((0..6).all(|u| again.row(u) == table.row(u)));
}

#[test]
fn a_catalogue_that_does_not_fill_its_last_block() {
    let (books, reader) = (random(1000 * K), random(K));
    let scores: Vec<f32> = books
        .as_chunks::<K>()
        .0
        .iter()
        .map(|book| dot(&reader, book))
        .collect();
    let known = [3, 77, 999];
    let expected = best(&scores, &known, 10);
    let catalogue = Catalogue::new(books, K);
    let ask = Reader {
        vector: &reader,
        known: &known,
    };
    assert_eq!(
        catalogue.exact(&[ask, ask], 10),
        [expected.clone(), expected.clone()]
    );
    assert_eq!(catalogue.rough(ask, 50, 10), expected);
}

#[test]
fn the_loss_falls_with_every_sweep() {
    let mut random = Random::new(3);
    let mut pair = || {
        (
            (random.uniform() * 60.0) as u32,
            (random.uniform() * 40.0) as u32,
        )
    };
    let pairs: std::collections::BTreeSet<_> = (0..500).map(|_| pair()).collect();
    let table = Table::new(60, 40, pairs.iter().copied());
    let loss = |sweeps| {
        let settings = Settings {
            k: K,
            alpha: 0.3,
            lambda: 0.01,
            sweeps,
            threads: 2,
        };
        let model = Factors::fit(&table, settings);
        let book = |b: usize| &model.books[b * K..][..K];
        let mut sum = 0.0;
        for u in 0..60 {
            for b in 0..40 {
                let fit = dot(model.reader(u), book(b));
                let miss = if pairs.contains(&(u as u32, b as u32)) {
                    (1.0 - fit).powi(2)
                } else {
                    0.0
                };
                sum += miss + 0.3 * fit * fit;
            }
        }
        let turned = table.turned();
        let weight = |row: &[u32], others: f32| 0.01 * (row.len() as f32 + 0.3 * others);
        sum += (0..60)
            .map(|u| weight(table.row(u), 40.0) * dot(model.reader(u), model.reader(u)))
            .sum::<f32>();
        sum + (0..40)
            .map(|b| weight(turned.row(b), 60.0) * dot(book(b), book(b)))
            .sum::<f32>()
    };
    let losses: Vec<f32> = [1, 2, 4, 8].map(loss).to_vec();
    assert!(losses.is_sorted_by(|a, b| a > b), "{losses:?}");
}
