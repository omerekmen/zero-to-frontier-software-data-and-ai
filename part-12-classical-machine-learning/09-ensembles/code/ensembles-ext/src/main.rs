//! Published ensemble crates checked against ensembles-rs, and an XGBoost model served from
//! Rust. Reads the files that export_for_rust.py writes.

use ensembles_rs::Matrix;
use ensembles_rs::forest::{self, Forest};
use linfa::prelude::*;
use linfa_ensemble::RandomForestParams;
use linfa_trees::DecisionTree;
use ndarray::{Array1, Array2};
use perpetual::objective::Objective;
use perpetual::{Matrix as Columns, PerpetualBooster};
use rand::SeedableRng;
use rand::rngs::SmallRng;
use serde_json::Value;
use std::error::Error;
use std::time::Instant;

const DATA: &str = "../python";

/// Rows of features with a 0-1 label in the last column.
fn load_csv(name: &str) -> Result<(Vec<f32>, Vec<bool>), Box<dyn Error>> {
    let (mut x, mut y) = (Vec::new(), Vec::new());
    for line in std::fs::read_to_string(format!("{DATA}/{name}"))?.lines() {
        let mut row: Vec<f32> = line.split(',').map(str::parse).collect::<Result<_, _>>()?;
        y.push(row.pop().ok_or("an empty line")? > 0.5);
        x.extend(row);
    }
    Ok((x, y))
}

fn load_f32(name: &str) -> Result<Vec<f32>, Box<dyn Error>> {
    let bytes = std::fs::read(format!("{DATA}/{name}"))?;
    Ok(bytes
        .as_chunks()
        .0
        .iter()
        .map(|b| f32::from_le_bytes(*b))
        .collect())
}

fn mean_and_sd(values: &[f64]) -> String {
    let mean = values.iter().sum::<f64>() / values.len() as f64;
    let variance = values.iter().map(|v| (v - mean).powi(2)).sum::<f64>() / values.len() as f64;
    format!("{mean:.4} (sd {:.4})", variance.sqrt())
}

/// linfa draws the features of a forest once per tree, with replacement; Breiman's forest
/// draws them anew for every split.
fn linfa_forest() -> Result<(), Box<dyn Error>> {
    println!("linfa-ensemble 0.9.0 on breast cancer, 201 trees, 10 seeds: test accuracy");
    let (x, y) = load_csv("bc_train.csv")?;
    let (x_test, y_test) = load_csv("bc_test.csv")?;
    let wide =
        |x: &[f32]| Array2::from_shape_fn((x.len() / 30, 30), |(i, j)| f64::from(x[30 * i + j]));
    let labels = Array1::from_iter(y.iter().map(|&v| usize::from(v)));
    let (train, test) = (Dataset::new(wide(&x), labels), wide(&x_test));
    let grow = |features: usize, trees: usize, seed: u64| {
        RandomForestParams::new_fixed_rng(DecisionTree::params(), SmallRng::seed_from_u64(seed))
            .ensemble_size(trees)
            .feature_proportion(features as f64 / 30.0)
            .fit(&train)
    };
    for features in [5, 15, 30] {
        let mut theirs = Vec::new();
        for seed in 0..10 {
            let predicted = grow(features, 201, seed)?.predict(&test);
            let hits = predicted
                .iter()
                .zip(&y_test)
                .filter(|(p, y)| (**p == 1) == **y);
            theirs.push(hits.count() as f64 / y_test.len() as f64);
        }
        println!(
            "  linfa, {features:2} features drawn per tree   {}",
            mean_and_sd(&theirs)
        );
    }
    let matrix = Matrix::from_rows(&x, 30);
    let mut ours = Vec::new();
    for seed in 0..10 {
        let p = forest::Params {
            trees: 201,
            features: 5,
            min_leaf: 1,
            seed,
            threads: 2,
        };
        let shares = Forest::fit(&matrix, &y, &p).probabilities(&x_test, 30);
        let hits = shares
            .iter()
            .zip(&y_test)
            .filter(|(p, y)| (**p > 0.5) == **y);
        ours.push(hits.count() as f64 / y_test.len() as f64);
    }
    println!(
        "  ensembles-rs, 5 features per split   {}",
        mean_and_sd(&ours)
    );

    let even = grow(5, 10, 0)?;
    let first = even.predict(&test);
    let mut changed = vec![false; y_test.len()];
    for _ in 0..100 {
        let again = even.predict(&test);
        changed
            .iter_mut()
            .zip(first.iter().zip(&again))
            .for_each(|(c, (a, b))| *c |= a != b);
    }
    println!(
        "  one linfa forest of 10 trees, asked 100 more times: {} of {} predictions changed",
        changed.iter().filter(|c| **c).count(),
        y_test.len()
    );
    Ok(())
}

/// Perpetual replaces the usual knobs by one budget and stops on its own.
fn perpetual_booster() -> Result<(), Box<dyn Error>> {
    println!("\nperpetual 2.6.2 on the synthetic data of timings.py, one thread");
    println!("        n   budget   trees        fit     acc");
    let x = load_f32("syn_x.f32")?;
    let y: Vec<f64> = std::fs::read(format!("{DATA}/syn_y.u8"))?
        .iter()
        .map(|&v| f64::from(v))
        .collect();
    let columns = |rows: std::ops::Range<usize>| -> Vec<f64> {
        let part = &x[20 * rows.start..20 * rows.end];
        (0..20)
            .flat_map(|j| part[j..].iter().step_by(20).map(|&v| f64::from(v)))
            .collect()
    };
    let test = columns(1_000_000..1_100_000);
    let test = Columns::new(&test, 100_000, 20);
    for (n, budget) in [(10_000, 0.5), (10_000, 1.0), (100_000, 0.5)] {
        let train = columns(0..n);
        let start = Instant::now();
        let mut model = PerpetualBooster::default()
            .set_objective(Objective::LogLoss)
            .set_budget(budget)
            .set_num_threads(Some(1));
        model.fit(&Columns::new(&train, n, 20), &y[..n], None, None)?;
        let seconds = start.elapsed().as_secs_f64();
        let margins = model.predict(&test, false);
        let hits = margins
            .iter()
            .zip(&y[1_000_000..])
            .filter(|(m, y)| (**m > 0.0) == (**y > 0.5));
        println!(
            "  {n:7}   {budget:6.1}   {:5}   {seconds:8.3}  {:.4}",
            model.trees.len(),
            hits.count() as f64 / 100_000.0
        );
    }
    Ok(())
}

/// What a node of an XGBoost tree does with a value.
enum Rule {
    Leaf(f32),
    /// left if the value is below the threshold
    Below(f32),
    /// left unless the category is in the set
    NotIn(Vec<bool>),
}

struct Node {
    rule: Rule,
    feature: usize,
    /// the left child; the right child is the next node
    left: usize,
    missing_left: bool,
}

/// A binary classifier read from XGBoost's JSON model format.
struct Model {
    base: f32,
    trees: Vec<Vec<Node>>,
}

impl Model {
    fn load(path: &str) -> Result<Self, Box<dyn Error>> {
        let json: Value = serde_json::from_str(&std::fs::read_to_string(path)?)?;
        let learner = &json["learner"];
        let base = learner["learner_model_param"]["base_score"].as_str();
        let base: f32 = base
            .ok_or("no base_score")?
            .trim_matches(['[', ']'])
            .parse()?;
        let trees = learner["gradient_booster"]["model"]["trees"].as_array();
        let trees = trees.ok_or("no trees")?.iter().map(Self::tree).collect();
        Ok(Self {
            base: (base / (1.0 - base)).ln(), // stored as a probability
            trees,
        })
    }

    fn tree(tree: &Value) -> Vec<Node> {
        let numbers = |key: &str| -> Vec<f64> {
            let values = tree[key].as_array().into_iter().flatten();
            values.filter_map(Value::as_f64).collect()
        };
        let (left, feature) = (numbers("left_children"), numbers("split_indices"));
        let (split, missing_left) = (numbers("split_conditions"), numbers("default_left"));
        let categories = numbers("categories");
        let mut nodes: Vec<Node> = (0..left.len())
            .map(|k| Node {
                rule: match left[k] {
                    -1.0 => Rule::Leaf(split[k] as f32),
                    _ => Rule::Below(split[k] as f32),
                },
                feature: feature[k] as usize,
                left: left[k].max(0.0) as usize,
                missing_left: missing_left[k] == 1.0,
            })
            .collect();
        let sets = numbers("categories_segments")
            .into_iter()
            .zip(numbers("categories_sizes"));
        for (node, (start, size)) in numbers("categories_nodes").into_iter().zip(sets) {
            let mut set = Vec::new();
            for &category in &categories[start as usize..(start + size) as usize] {
                set.resize(set.len().max(category as usize + 1), false);
                set[category as usize] = true;
            }
            nodes[node as usize].rule = Rule::NotIn(set);
        }
        nodes
    }

    fn margin(&self, row: &[f32]) -> f32 {
        let leaf = |tree: &Vec<Node>| {
            let mut node = &tree[0];
            loop {
                let v = row[node.feature];
                let left = match &node.rule {
                    Rule::Leaf(value) => return *value,
                    _ if v.is_nan() => node.missing_left,
                    Rule::Below(threshold) => v < *threshold,
                    Rule::NotIn(set) => !set.get(v as usize).is_some_and(|&inside| inside),
                };
                node = &tree[node.left + usize::from(!left)];
            }
        };
        self.trees
            .iter()
            .fold(self.base, |sum, tree| sum + leaf(tree))
    }
}

fn serve_xgboost() -> Result<(), Box<dyn Error>> {
    println!("\nThe XGBoost model of the flights, read from JSON and served from Rust");
    let start = Instant::now();
    let model = Model::load(&format!("{DATA}/flights_model.json"))?;
    let load = start.elapsed().as_secs_f64();
    let nodes = model.trees.iter().flatten();
    let by_category = nodes
        .clone()
        .filter(|n| matches!(n.rule, Rule::NotIn(_)))
        .count();
    println!(
        "  {} trees, {} nodes, {by_category} splits on categories, loaded in {:.0} ms",
        model.trees.len(),
        nodes.count(),
        1000.0 * load
    );
    let (rows, theirs) = (
        load_f32("flights_rows.f32")?,
        load_f32("flights_margins.f32")?,
    );
    let mut best = f64::INFINITY;
    let mut ours = Vec::new();
    for _ in 0..5 {
        let start = Instant::now();
        ours = rows
            .as_chunks::<18>()
            .0
            .iter()
            .map(|row| model.margin(row))
            .collect();
        best = best.min(start.elapsed().as_secs_f64());
    }
    let gaps = ours.iter().zip(&theirs).map(|(a, b)| (a - b).abs());
    println!(
        "  {} flights: largest gap in the margin {:.1e}, {:.2} microseconds per flight",
        ours.len(),
        gaps.fold(0.0, f32::max),
        1e6 * best / ours.len() as f64
    );
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    linfa_forest()?;
    perpetual_booster()?;
    serve_xgboost()
}
