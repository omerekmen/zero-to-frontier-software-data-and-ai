//! Tests of the public interface: hand-computed numbers, brute force, and the answers of
//! scikit-learn and SciPy written by python/export_for_rust.py.

use clusters_rs::dbscan::{KdTree, dbscan};
use clusters_rs::kmeans::{fit, plus_plus};
use clusters_rs::linkage::{Linkage, cluster, cut, dendrogram, spanning_tree, ward};
use clusters_rs::{Points, Rng, squared_distance};

fn table(name: &str) -> Points {
    let path = format!("{}/../python/{name}", env!("CARGO_MANIFEST_DIR"));
    let text = std::fs::read_to_string(path).expect("run export_for_rust.py first");
    let columns = text.lines().next().expect("a line").split(',').count();
    let numbers = text.split([',', '\n']).filter(|s| !s.is_empty());
    Points::new(
        numbers.map(|s| s.parse().expect("a number")).collect(),
        columns,
    )
}

/// Points around `groups` random centres.
fn blobs(n: usize, dims: usize, groups: usize, rng: &mut Rng) -> Points {
    let centres: Vec<f64> = (0..groups * dims).map(|_| 4.0 * rng.uniform()).collect();
    let spread = |rng: &mut Rng| rng.uniform() + rng.uniform() + rng.uniform() - 1.5;
    let value = |i: usize| centres[i / dims % groups * dims + i % dims] + spread(rng);
    Points::new((0..n * dims).map(value).collect(), dims)
}

/// Clusters renumbered in the order of their first points.
fn numbered<T: PartialEq + Copy>(labels: impl IntoIterator<Item = T>) -> Vec<usize> {
    let mut seen = Vec::new();
    let number = |label| {
        seen.iter().position(|&s| s == label).unwrap_or_else(|| {
            seen.push(label);
            seen.len() - 1
        })
    };
    labels.into_iter().map(number).collect()
}

const LINKAGES: [Linkage; 4] = [
    Linkage::Single,
    Linkage::Complete,
    Linkage::Average,
    Linkage::Ward,
];

#[test]
fn the_worked_example_comes_out_as_by_hand() {
    let x = Points::new(vec![2.0, 4.0, 6.0, 11.0, 18.0, 20.0, 22.0], 1);
    for (start, cost, first) in [([2.0, 4.0], 76.75, 3), ([2.0, 22.0], 52.75, 4)] {
        let found = fit(&x, &Points::new(start.to_vec(), 1), true, 1);
        assert!((found.cost - cost).abs() < 1e-12);
        assert_eq!(found.labels.iter().filter(|&&c| c == 0).count(), first);
    }
    let heights = |linkage| {
        cluster(&x, linkage)
            .iter()
            .map(|m| m.height)
            .collect::<Vec<_>>()
    };
    assert_eq!(heights(Linkage::Single), [2.0, 2.0, 2.0, 2.0, 5.0, 7.0]);
    assert_eq!(heights(Linkage::Complete), [2.0, 2.0, 4.0, 4.0, 9.0, 20.0]);
    assert_eq!(heights(Linkage::Average), [2.0, 2.0, 3.0, 3.0, 7.0, 14.25]);
    let (labels, core) = dbscan(&x, 3.0, 3);
    assert_eq!(labels[3], None);
    assert_eq!(core, [false, true, false, false, false, true, false]);
}

#[test]
fn kmeans_matches_scikit_learn_on_the_digits() {
    let found = fit(&table("digits.csv"), &table("digits_start.csv"), true, 2);
    let theirs = table("digits_labels.csv");
    assert!(
        found
            .labels
            .iter()
            .zip(&theirs.data)
            .all(|(&a, &b)| f64::from(a) == b)
    );
    assert!((found.cost - 1_165_160.378_841).abs() < 1e-5);
}

#[test]
fn the_bounds_change_nothing_but_the_work() {
    for seed in 0..20 {
        let mut rng = Rng(seed);
        let x = blobs(3000, 1 + seed as usize % 6, 12, &mut rng);
        let start = plus_plus(&x, 15, 3, &mut rng);
        let (all, some) = (fit(&x, &start, false, 1), fit(&x, &start, true, 3));
        assert_eq!((&all.labels, all.rounds), (&some.labels, some.rounds));
        assert!((all.cost - some.cost).abs() < 1e-9 * all.cost);
        assert_eq!(all.distances, all.rounds * 3000 * 15);
        assert!(some.distances < all.distances);
    }
}

#[test]
fn the_tree_finds_every_neighbour() {
    let mut rng = Rng(7);
    for dims in 1..=5 {
        let x = blobs(700, dims, 5, &mut rng);
        let tree = KdTree::new(&x);
        for eps in [0.1, 0.5, 2.0, 20.0] {
            for row in x.rows().step_by(13) {
                let mut found = Vec::new();
                tree.within(row, eps, &mut found);
                found.sort_unstable();
                let near = |&i: &u32| squared_distance(x.row(i as usize), row) <= eps * eps;
                assert_eq!(found, (0..700).filter(near).collect::<Vec<_>>());
            }
        }
    }
}

#[test]
fn dbscan_matches_scikit_learn_on_two_moons() {
    let moons = table("moons.csv");
    let x = Points::new(moons.rows().flat_map(|r| &r[..2]).copied().collect(), 2);
    let (labels, core) = dbscan(&x, 0.15, 5);
    for ((row, label), core) in moons.rows().zip(labels).zip(core) {
        assert_eq!(label.map_or(-1.0, f64::from), row[2]);
        assert_eq!(f64::from(u8::from(core)), row[3]);
    }
}

#[test]
fn linkages_match_scipy_on_the_penguins() {
    let x = table("penguins_x.csv");
    let (heights, three) = (table("penguins_heights.csv"), table("penguins_three.csv"));
    for (column, linkage) in LINKAGES.into_iter().enumerate() {
        let merges = cluster(&x, linkage);
        for (merge, row) in merges.iter().zip(heights.rows()) {
            assert!((merge.height - row[column]).abs() < 1e-12 * (1.0 + row[column]));
        }
        let theirs = numbered(three.rows().map(|row| row[column]));
        assert_eq!(numbered(cut(&merges, 3)), theirs, "{linkage:?}");
    }
}

#[test]
fn trees_keep_what_they_must() {
    let x = blobs(500, 3, 6, &mut Rng(1));
    let mean: Vec<f64> = (0..3)
        .map(|c| x.rows().map(|r| r[c]).sum::<f64>() / 500.0)
        .collect();
    let total: f64 = x.rows().map(|r| squared_distance(r, &mean)).sum();
    let table = cluster(&x, Linkage::Ward);
    let means = ward(&x);
    for (a, b) in table.iter().zip(&means) {
        assert_eq!((a.clusters, a.size), (b.clusters, b.size));
        assert!((a.height - b.height).abs() < 1e-9 * a.height);
    }
    let costs: f64 = means.iter().map(|m| m.height.powi(2) / 2.0).sum();
    assert!(
        (costs - total).abs() < 1e-9 * total,
        "Ward's costs add up to the total sum of squares"
    );

    let single = cluster(&x, Linkage::Single);
    let tree = dendrogram(spanning_tree(&x));
    assert!(
        single
            .iter()
            .zip(&tree)
            .all(|(a, b)| (a.height, a.size) == (b.height, b.size))
    );
    for merges in LINKAGES.map(|linkage| cluster(&x, linkage)) {
        assert_eq!((merges.len(), merges[498].size), (499, 500));
        assert!(merges.is_sorted_by(|a, b| a.height <= b.height));
        assert_eq!(numbered(cut(&merges, 7)).iter().max(), Some(&6));
    }
}
