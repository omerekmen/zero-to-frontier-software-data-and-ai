//! Published crates on the data of python/export_for_rust.py: do they give the answers of
//! scikit-learn, SciPy and clusters-rs, and how fast?

use clusters_rs::linkage::{Linkage, cluster};
use clusters_rs::{Points, Rng, dbscan::dbscan, kmeans, squared_distance};
use kodama::Method;
use linfa::prelude::*;
use linfa_clustering::{
    Dbscan, GaussianMixtureModel, GmmInitMethod, KMeans, KMeansAlgorithm, KMeansInit,
};
use linfa_nn::distance::L2Dist;
use ndarray::Array2;
use petal_clustering::Fit as _;
use rand_xoshiro::Xoshiro256Plus;
use rand_xoshiro::rand_core::SeedableRng;
use std::collections::HashMap;
use std::error::Error;
use std::time::Instant;

fn csv(name: &str) -> Result<Points, Box<dyn Error>> {
    let text = std::fs::read_to_string(format!("../python/{name}"))?;
    let columns = text
        .lines()
        .next()
        .ok_or("an empty file")?
        .split(',')
        .count();
    let numbers = text.split([',', '\n']).filter(|s| !s.is_empty());
    Ok(Points::new(
        numbers.map(str::parse).collect::<Result<_, _>>()?,
        columns,
    ))
}

fn binary(name: &str, dims: usize) -> Result<Points, Box<dyn Error>> {
    let bytes = std::fs::read(format!("../python/{name}"))?;
    let numbers = bytes.as_chunks().0.iter().map(|b| f64::from_le_bytes(*b));
    Ok(Points::new(numbers.collect(), dims))
}

fn array(x: &Points) -> Array2<f64> {
    Array2::from_shape_vec((x.len(), x.dims), x.data.clone()).expect("a full table")
}

fn petal_array(x: &Points) -> petal_ndarray::Array2<f64> {
    petal_ndarray::Array2::from_shape_vec((x.len(), x.dims), x.data.clone()).expect("a full table")
}

fn clock<T>(work: impl FnOnce() -> T) -> (T, f64) {
    let start = Instant::now();
    let result = work();
    (result, start.elapsed().as_secs_f64())
}

/// The adjusted Rand index of two clusterings; noise (-1) counts as a cluster of its own.
fn agreement(a: &[i64], b: &[i64]) -> f64 {
    let pairs =
        |counts: &mut dyn Iterator<Item = f64>| counts.map(|c| c * (c - 1.0) / 2.0).sum::<f64>();
    let (mut both, mut rows, mut columns) = (HashMap::new(), HashMap::new(), HashMap::new());
    for (&a, &b) in a.iter().zip(b) {
        *both.entry((a, b)).or_insert(0.0) += 1.0;
        *rows.entry(a).or_insert(0.0) += 1.0;
        *columns.entry(b).or_insert(0.0) += 1.0;
    }
    let both = pairs(&mut both.into_values());
    let (rows, columns) = (
        pairs(&mut rows.into_values()),
        pairs(&mut columns.into_values()),
    );
    let chance = rows * columns / pairs(&mut [a.len() as f64].into_iter());
    (both - chance) / (f64::midpoint(rows, columns) - chance)
}

/// petal-clustering returns the points of every cluster; this makes labels of them.
fn labels(clusters: &HashMap<usize, Vec<usize>>, n: usize) -> Vec<i64> {
    let mut labels = vec![-1; n];
    for (&c, points) in clusters {
        points.iter().for_each(|&i| labels[i] = c as i64);
    }
    labels
}

fn petal_hdbscan(x: &Points, smallest: usize) -> Vec<i64> {
    let mut model = petal_clustering::HDbscan {
        min_samples: smallest,
        min_cluster_size: smallest,
        ..Default::default()
    };
    labels(&model.fit(&petal_array(x), None).0, x.len())
}

fn hdbscan_crate(x: &Points, smallest: usize) -> Vec<i64> {
    let rows: Vec<Vec<f64>> = x.rows().map(<[f64]>::to_vec).collect();
    let options = hdbscan::HdbscanHyperParams::builder()
        .min_cluster_size(smallest)
        .min_samples(smallest)
        .build();
    let found = hdbscan::Hdbscan::new(&rows, options)
        .cluster()
        .expect("valid options");
    found.into_iter().map(i64::from).collect()
}

fn main() -> Result<(), Box<dyn Error>> {
    println!(
        "1. linfa-clustering: k-means on the digits, k = 10; ours and scikit-learn's cost 1165160.38"
    );
    let (digits, start) = (csv("digits.csv")?, csv("digits_start.csv")?);
    let data = Dataset::from(array(&digits));
    let ours = kmeans::fit(&digits, &start, true, 1);
    let cost = |model: &KMeans<f64, L2Dist>| {
        let nearest = |row: &[f64]| {
            let to = |c: ndarray::ArrayView1<f64>| squared_distance(row, &c.to_vec());
            model
                .centroids()
                .rows()
                .into_iter()
                .map(to)
                .fold(f64::INFINITY, f64::min)
        };
        digits.rows().map(nearest).sum::<f64>()
    };
    let own: Vec<i64> = ours.labels.iter().map(|&c| i64::from(c)).collect();
    for algorithm in [KMeansAlgorithm::Lloyd, KMeansAlgorithm::Hamerly] {
        for tolerance in [1e-4, 1e-9] {
            let model = KMeans::params(10)
                .init_method(KMeansInit::Precomputed(array(&start)))
                .algorithm(algorithm)
                .n_runs(1)
                .tolerance(tolerance)
                .fit(&data)?;
            let found: Vec<i64> = model
                .predict(data.records())
                .iter()
                .map(|&c| c as i64)
                .collect();
            println!(
                "   {algorithm:?}, tolerance {tolerance:e}: cost {:.2}, agreement with ours {:.3}",
                cost(&model),
                agreement(&own, &found)
            );
        }
    }
    let rng = Xoshiro256Plus::seed_from_u64;
    let mut wrong = 0;
    for seed in 0..20 {
        let model = KMeans::params_with_rng(10, rng(seed))
            .n_runs(5)
            .fit(&data)?;
        let mut counts = [0.0; 10];
        model
            .predict(data.records())
            .iter()
            .for_each(|&c| counts[c] += 1.0);
        wrong += usize::from(
            model
                .cluster_count()
                .iter()
                .zip(counts)
                .any(|(a, b)| (a - b).abs() > 20.0),
        );
    }
    println!(
        "   5 runs with Lloyd: cluster_count() is off by more than 20 images for {wrong} of 20 seeds"
    );

    println!("2. linfa-clustering: a Gaussian mixture on the penguins, k = 3");
    let x = csv("penguins_x.csv")?;
    let data = Dataset::from(array(&x));
    let fit = |seed, runs, init| {
        let start = GaussianMixtureModel::params_with_rng(3, rng(seed)).init_method(init);
        start
            .n_runs(runs)
            .max_n_iterations(2000)
            .tolerance(1e-7)
            .fit(&data)
    };
    let sizes = |model: &GaussianMixtureModel<f64>| {
        let mut sizes = vec![0; 3];
        model
            .predict(data.records())
            .iter()
            .for_each(|&c| sizes[c] += 1);
        sizes.sort_unstable();
        sizes
    };
    println!(
        "   from k-means: sizes {:?}; scikit-learn's best: [67, 119, 147]",
        sizes(&fit(0, 1, GmmInitMethod::KMeans)?)
    );
    let answers = |runs| -> Vec<bool> {
        let good = |seed| {
            fit(seed, runs, GmmInitMethod::Random).is_ok_and(|m| sizes(&m) == [67, 119, 147])
        };
        (0..20).map(good).collect()
    };
    let (one, ten) = (answers(1), answers(10));
    let count = |found: &[bool]| found.iter().filter(|&&good| good).count();
    println!(
        "   from random shares, 1 run: that answer for {} of 20 seeds",
        count(&one)
    );
    println!(
        "   from random shares, 10 runs: {} of 20, the same seeds: {}",
        count(&ten),
        one == ten
    );

    println!("3. DBSCAN and HDBSCAN on two moons, against scikit-learn");
    let moons = csv("moons.csv")?;
    let x = Points::new(moons.rows().flat_map(|r| &r[..2]).copied().collect(), 2);
    let column = |c: usize| moons.rows().map(|r| r[c] as i64).collect::<Vec<_>>();
    let (dense, stable) = (column(2), column(4));
    let linfa: Vec<i64> = Dbscan::params(5)
        .tolerance(0.15)
        .transform(&array(&x))?
        .iter()
        .map(|c| c.map_or(-1, |c| c as i64))
        .collect();
    let petal =
        petal_clustering::Dbscan::new(0.15, 5, petal_neighbors::distance::Euclidean::default())
            .fit(&petal_array(&x), None)
            .0;
    println!(
        "   DBSCAN: linfa {:.3}, petal {:.3}",
        agreement(&dense, &linfa),
        agreement(&dense, &labels(&petal, 400))
    );
    println!(
        "   HDBSCAN: petal {:.3}, hdbscan {:.3}",
        agreement(&stable, &petal_hdbscan(&x, 20)),
        agreement(&stable, &hdbscan_crate(&x, 20))
    );

    let mut order: Vec<usize> = (0..400).collect();
    let mut random = Rng(0);
    for (name, method) in [
        ("petal", petal_hdbscan as fn(&Points, usize) -> Vec<i64>),
        ("hdbscan", hdbscan_crate),
    ] {
        let first = method(&x, 5);
        let mut lowest = 1.0_f64;
        for _ in 0..20 {
            for i in (1..400).rev() {
                order.swap(i, (random.uniform() * (i + 1) as f64) as usize);
            }
            let shuffled = Points::new(order.iter().flat_map(|&i| x.row(i)).copied().collect(), 2);
            let before: Vec<i64> = order.iter().map(|&i| first[i]).collect();
            lowest = lowest.min(agreement(&before, &method(&shuffled, 5)));
        }
        println!(
            "   {name}, clusters of 5 or more, rows shuffled 20 times: lowest agreement {lowest:.3}"
        );
    }

    println!("4. kodama against SciPy's heights on the penguins");
    let (x, heights) = (csv("penguins_x.csv")?, csv("penguins_heights.csv")?);
    let table = |x: &Points| {
        let pairs = (0..x.len()).flat_map(|i| {
            (i + 1..x.len()).map(move |j| squared_distance(x.row(i), x.row(j)).sqrt())
        });
        pairs.collect::<Vec<f64>>()
    };
    for (c, method) in [
        Method::Single,
        Method::Complete,
        Method::Average,
        Method::Ward,
    ]
    .into_iter()
    .enumerate()
    {
        let tree = kodama::linkage(&mut table(&x), x.len(), method);
        let gaps = tree
            .steps()
            .iter()
            .zip(heights.rows())
            .map(|(s, row)| (s.dissimilarity - row[c]).abs());
        println!(
            "   {method:?}: largest gap {:.1e}",
            gaps.fold(0.0, f64::max)
        );
    }

    println!("5. Time");
    let (x, start) = (binary("blobs.f64", 16)?, csv("blobs_start.csv")?);
    let data = Dataset::from(array(&x));
    for algorithm in [KMeansAlgorithm::Lloyd, KMeansAlgorithm::Hamerly] {
        let init = KMeansInit::Precomputed(array(&start));
        let params = KMeans::params(64)
            .init_method(init)
            .algorithm(algorithm)
            .n_runs(1)
            .tolerance(1e-9);
        let (model, seconds) = clock(|| params.fit(&data));
        println!(
            "time linfa k-means {algorithm:?} 200000 {seconds:9.3} s   cost {:.2}",
            model?.inertia() * 200_000.0
        );
    }
    for n in [10_000, 30_000, 100_000] {
        let x = binary(&format!("plane_{n}.f64"), 2)?;
        let ((own, core), seconds) = clock(|| dbscan(&x, 0.4, 10));
        println!("time clusters-rs DBSCAN {n:7} {seconds:9.3} s");
        let own: Vec<i64> = own.iter().map(|c| c.map_or(-1, i64::from)).collect();
        let rows = array(&x);
        let (found, seconds) = clock(|| Dbscan::params(10).tolerance(0.4).transform(&rows));
        let found: Vec<i64> = found?.iter().map(|c| c.map_or(-1, |c| c as i64)).collect();
        println!(
            "time linfa DBSCAN {n:7} {seconds:9.3} s   agreement {:.3}",
            agreement(&own, &found)
        );
        let rows = petal_array(&x);
        let mut model =
            petal_clustering::Dbscan::new(0.4, 10, petal_neighbors::distance::Euclidean::default());
        let (found, seconds) = clock(|| model.fit(&rows, None).0);
        let found = labels(&found, n);
        let lost = core
            .iter()
            .zip(&found)
            .filter(|&(&core, &c)| core && c < 0)
            .count();
        println!(
            "time petal DBSCAN {n:7} {seconds:9.3} s   agreement {:.3}, core points called noise: {lost}",
            agreement(&own, &found)
        );
        let (first, seconds) = clock(|| petal_hdbscan(&x, 50));
        println!("time petal HDBSCAN {n:7} {seconds:9.3} s");
        if n <= 30_000 {
            let (second, seconds) = clock(|| hdbscan_crate(&x, 50));
            println!(
                "time hdbscan HDBSCAN {n:7} {seconds:9.3} s   agreement {:.3}",
                agreement(&first, &second)
            );
        }
    }
    for n in [10_000, 20_000] {
        let x = binary(&format!("plane_{n}.f64"), 2)?;
        let (_, seconds) = clock(|| kodama::linkage(&mut table(&x), n, Method::Ward));
        println!("time kodama Ward {n:7} {seconds:9.3} s");
        let (_, seconds) = clock(|| cluster(&x, Linkage::Ward));
        println!("time clusters-rs Ward {n:7} {seconds:9.3} s");
    }
    Ok(())
}
