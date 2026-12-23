//! Chapter 2.9, layer 2: classical machine learning with linfa, on the million rides.

use ch2_9::{RIDES, load_rides, timed_ms};
use linfa::prelude::*;
use linfa_clustering::KMeans;
use linfa_linear::LinearRegression;
use linfa_logistic::LogisticRegression;
use linfa_trees::DecisionTree;
use ndarray::{Array1, Array2, Axis, s};

const N_TRAIN: usize = 800_000;

/// Rescales each column with the mean and standard deviation of the first `rows` rows.
fn standardize(x: &Array2<f64>, rows: usize) -> Array2<f64> {
    let head = x.slice(s![..rows, ..]);
    let (mean, std) = (
        head.mean_axis(Axis(0)).unwrap(),
        head.std_axis(Axis(0), 0.0),
    );
    (x - &mean) / &std
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let r = load_rides(RIDES)?;
    let n = r.fare.len();
    let mut cities: Vec<&str> = Vec::new(); // first-seen order
    for c in &r.city {
        if !cities.contains(&c.as_str()) {
            cities.push(c);
        }
    }
    let k = cities.len();
    let city: Vec<usize> = r
        .city
        .iter()
        .map(|c| cities.iter().position(|x| x == c).unwrap())
        .collect();
    let fare = Array1::from(r.fare.clone());

    // 1. Linear regression: an indicator and indicator x distance per city, no intercept.
    let x_lin = Array2::from_shape_fn((n, 2 * k), |(i, j)| match (city[i] == j % k, j < k) {
        (false, _) => 0.0,
        (true, true) => 1.0,
        (true, false) => r.distance[i],
    });
    let train = Dataset::new(
        x_lin.slice(s![..N_TRAIN, ..]).to_owned(),
        fare.slice(s![..N_TRAIN]).to_owned(),
    );
    let (ms, lin) = timed_ms(|| LinearRegression::new().with_intercept(false).fit(&train));
    let lin = lin?;
    let pred = lin.predict(&x_lin.slice(s![N_TRAIN.., ..]));
    let test_y = fare.slice(s![N_TRAIN..]);
    let ss_res = (&pred - &test_y).mapv(|e| e * e).sum();
    let ss_tot = test_y.mapv(|y| (y - test_y.mean().unwrap()).powi(2)).sum();
    println!(
        "1. linear regression: {ms:.0} ms, test R^2 {:.4}",
        1.0 - ss_res / ss_tot
    );
    for (i, c) in cities.iter().enumerate() {
        println!(
            "   {c:<9} base {:.3}, per km {:.4}",
            lin.params()[i],
            lin.params()[k + i]
        );
    }

    // 2. Logistic regression: is the ride in Madrid, from standardized distance and fare?
    let x2 = standardize(
        &Array2::from_shape_fn(
            (n, 2),
            |(i, j)| if j == 0 { r.distance[i] } else { r.fare[i] },
        ),
        N_TRAIN,
    );
    let madrid = cities.iter().position(|c| *c == "Madrid").unwrap();
    let y2: Array1<bool> = city.iter().map(|&c| c == madrid).collect();
    let train = Dataset::new(
        x2.slice(s![..N_TRAIN, ..]).to_owned(),
        y2.slice(s![..N_TRAIN]).to_owned(),
    );
    let test = Dataset::new(
        x2.slice(s![N_TRAIN.., ..]).to_owned(),
        y2.slice(s![N_TRAIN..]).to_owned(),
    );
    let (ms, logit) = timed_ms(|| {
        LogisticRegression::default()
            .max_iterations(200)
            .fit(&train)
    });
    let acc = logit?.predict(&test).confusion_matrix(&test)?.accuracy();
    let base = test.targets().iter().filter(|&&m| m).count() as f64 / test.nsamples() as f64;
    println!("2. logistic regression: {ms:.0} ms, test accuracy {acc:.4}, base rate {base:.4}");

    // 3. k-means, k = 6, on standardized distance and duration; one run, as in scikit-learn.
    let x3 = standardize(
        &Array2::from_shape_fn(
            (n, 2),
            |(i, j)| if j == 0 { r.distance[i] } else { r.duration[i] },
        ),
        n,
    );
    let data = DatasetBase::from(x3.clone());
    let (ms, km) = timed_ms(|| KMeans::params(6).n_runs(1).fit(&data));
    let km = km?;
    let member = km.predict(&x3);
    let inertia: f64 = x3
        .rows()
        .into_iter()
        .zip(member.iter())
        .map(|(p, &m)| (&p - &km.centroids().row(m)).mapv(|d| d * d).sum())
        .sum();
    println!("3. k-means: {ms:.0} ms, inertia {inertia:.1}");

    // 4. Decision tree: which city, from distance and fare?
    let y4 = Array1::from(city.clone());
    let train = Dataset::new(
        x2.slice(s![..N_TRAIN, ..]).to_owned(),
        y4.slice(s![..N_TRAIN]).to_owned(),
    );
    let test = Dataset::new(
        x2.slice(s![N_TRAIN.., ..]).to_owned(),
        y4.slice(s![N_TRAIN..]).to_owned(),
    );
    let (ms, tree) = timed_ms(|| DecisionTree::params().max_depth(Some(8)).fit(&train));
    let acc = tree?.predict(&test).confusion_matrix(&test)?.accuracy();
    println!("4. decision tree, depth 8: {ms:.0} ms, test accuracy {acc:.4}");
    Ok(())
}
