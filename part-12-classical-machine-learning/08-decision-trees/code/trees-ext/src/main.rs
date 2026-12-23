//! linfa-trees 0.9.0 checked against scikit-learn and against trees-rs, four small
//! experiments on how it searches for splits, and timings.

use linfa::prelude::*;
use linfa_trees::{DecisionTree, SplitQuality};
use ndarray::{Array1, Array2, s};
use std::error::Error;
use std::time::Instant;
use trees_rs::{Criterion, Data, Params, fit_exact};

type Table = (Array2<f32>, Array1<usize>);

/// Comma-separated rows; the last column is the class label.
fn load_csv(path: &str) -> Result<Table, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let rows: Vec<Vec<f64>> = text
        .lines()
        .filter(|l| !l.is_empty())
        .map(|l| l.split(',').map(str::parse).collect())
        .collect::<Result<_, _>>()?;
    let dim = rows[0].len() - 1;
    let x = Array2::from_shape_fn((rows.len(), dim), |(i, j)| rows[i][j] as f32);
    let y = rows.iter().map(|r| r[dim] as usize).collect();
    Ok((x, y))
}

fn to_data(x: &Array2<f32>, y: &Array1<usize>) -> Data {
    Data::new(
        x.iter().copied().collect(),
        x.ncols(),
        y.iter().map(|&c| c as u8).collect(),
    )
}

fn linfa(
    x: &Array2<f32>,
    y: &Array1<usize>,
    quality: SplitQuality,
    depth: Option<usize>,
    min_decrease: f32,
) -> Result<DecisionTree<f32, usize>, Box<dyn Error>> {
    let data = Dataset::new(x.clone(), y.clone());
    Ok(DecisionTree::params()
        .split_quality(quality)
        .max_depth(depth)
        .min_weight_split(2.0)
        .min_weight_leaf(1.0)
        .min_impurity_decrease(min_decrease)
        .fit(&data)?)
}

fn accuracy(pred: &Array1<usize>, y: &Array1<usize>) -> f64 {
    pred.iter().zip(y).filter(|(a, b)| a == b).count() as f64 / y.len() as f64
}

fn against_sklearn() -> Result<(), Box<dyn Error>> {
    println!("linfa-trees 0.9.0 against scikit-learn and trees-rs (breast cancer, fully grown)");
    let (x_tr, y_tr) = load_csv("../python/bc_train.csv")?;
    let (x_te, y_te) = load_csv("../python/bc_test.csv")?;
    let (train, test) = (to_data(&x_tr, &y_tr), to_data(&x_te, &y_te));
    for (name, quality, criterion) in [
        ("gini", SplitQuality::Gini, Criterion::Gini),
        ("entropy", SplitQuality::Entropy, Criterion::Entropy),
    ] {
        let sk = std::fs::read_to_string(format!("../python/bc_sklearn_{name}_pred.csv"))?;
        let sk: Vec<usize> = sk.lines().map(str::parse).collect::<Result<_, _>>()?;
        let model = linfa(&x_tr, &y_tr, quality, None, f32::EPSILON)?;
        let pred = model.predict(&x_te);
        let ours = fit_exact(
            &train,
            &Params {
                criterion,
                ..Params::default()
            },
        );
        let agree_sk = pred.iter().zip(&sk).filter(|(a, b)| a == b).count();
        let agree_ours = (0..test.len())
            .filter(|&i| ours.predict(test.row(i)) as usize == pred[i])
            .count();
        println!(
            "  {name:7}: {} leaves, depth {}, test accuracy {:.4}; agrees with sklearn on\
             \x20{agree_sk}/{n}, with trees-rs on {agree_ours}/{n}",
            model.num_leaves(),
            model.max_depth(),
            accuracy(&pred, &y_te),
            n = y_te.len()
        );
    }
    Ok(())
}

/// The split search walks one global sorted order per feature and skips a candidate when
/// the next value in that global order is equal, even if that next row is in another node.
fn ties_across_nodes() -> Result<(), Box<dyn Error>> {
    println!("\nRepeated values: digits (pixel intensities 0 to 16), fully grown trees");
    let (x, y) = load_csv("../python/digits.csv")?;
    for min_decrease in [f32::EPSILON, 1e-5] {
        let model = linfa(&x, &y, SplitQuality::Gini, None, min_decrease)?;
        println!(
            "  linfa-trees, min_impurity_decrease {min_decrease:e}: {} leaves, training accuracy\
             \x20{:.4}",
            model.num_leaves(),
            accuracy(&model.predict(&x), &y)
        );
    }
    let ours = fit_exact(&to_data(&x, &y), &Params::default());
    println!(
        "  trees-rs: {} leaves, training accuracy {:.4}",
        ours.n_leaves(),
        ours.accuracy(&to_data(&x, &y))
    );

    println!("\nThe smallest case: y = x1 AND x2 on four rows, in two row orders");
    for (label, rows) in [
        (
            "rows (1,0) (1,1) (0,0) (0,1)",
            [[1.0, 0.0], [1.0, 1.0], [0.0, 0.0], [0.0, 1.0]],
        ),
        (
            "rows (0,0) (1,0) (1,1) (0,1)",
            [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
        ),
    ] {
        let x = Array2::from_shape_fn((4, 2), |(i, j)| rows[i][j] as f32);
        let y: Array1<usize> = x
            .rows()
            .into_iter()
            .map(|r| usize::from(r[0] > 0.5 && r[1] > 0.5))
            .collect();
        let model = linfa(&x, &y, SplitQuality::Gini, None, f32::EPSILON)?;
        println!(
            "  {label}: linfa-trees leaves {}, training accuracy {:.2}; trees-rs training accuracy {:.2}",
            model.num_leaves(),
            accuracy(&model.predict(&x), &y),
            fit_exact(&to_data(&x, &y), &Params::default()).accuracy(&to_data(&x, &y))
        );
    }
    Ok(())
}

fn small_details() -> Result<(), Box<dyn Error>> {
    println!("\nValues closer together than 1e-5: x = 0, 1e-6, 2e-6, 3e-6 with y = 0, 0, 1, 1");
    let x = Array2::from_shape_fn((4, 1), |(i, _)| i as f32 * 1e-6);
    let y = Array1::from(vec![0usize, 0, 1, 1]);
    let model = linfa(&x, &y, SplitQuality::Gini, None, f32::EPSILON)?;
    println!(
        "  linfa-trees: {} leaf, training accuracy {:.2}; trees-rs: training accuracy {:.2}",
        model.num_leaves(),
        accuracy(&model.predict(&x), &y),
        fit_exact(&to_data(&x, &y), &Params::default()).accuracy(&to_data(&x, &y))
    );

    println!("\nA point exactly on the threshold: trained on x = 0 (y = 0) and x = 1 (y = 1)");
    let x = Array2::from_shape_vec((2, 1), vec![0.0f32, 1.0])?;
    let y = Array1::from(vec![0usize, 1]);
    let model = linfa(&x, &y, SplitQuality::Gini, None, f32::EPSILON)?;
    let (_, threshold, _) = model.root_node().split();
    let on = Array2::from_shape_vec((1, 1), vec![threshold])?;
    println!(
        "  threshold {threshold}; linfa-trees predicts class {} for x = {threshold}\
         \x20(its fit sends x <= threshold left, to class 0); trees-rs predicts {}",
        model.predict(&on)[0],
        fit_exact(&to_data(&x, &y), &Params::default()).predict(&[threshold])
    );
    Ok(())
}

fn timings() -> Result<(), Box<dyn Error>> {
    let xb = std::fs::read("../python/syn_x.f32")?;
    let yb = std::fs::read("../python/syn_y.u8")?;
    let flat: Vec<f32> = xb
        .as_chunks::<4>()
        .0
        .iter()
        .map(|b| f32::from_le_bytes(*b))
        .collect();
    let x_all = Array2::from_shape_vec((1_100_000, 20), flat)?;
    let y_all: Array1<usize> = yb.iter().map(|&c| usize::from(c)).collect();
    let (x_te, y_te) = (
        x_all.slice(s![1_000_000.., ..]).to_owned(),
        y_all.slice(s![1_000_000..]).to_owned(),
    );
    println!(
        "\nlinfa-trees, Gini, synthetic data of timings.py, 100,000 test points; seconds, best of 3"
    );
    println!("  depth      n        fit   predict   leaves     acc");
    for (depth, sizes) in [
        (Some(10), &[10_000usize, 30_000, 100_000, 300_000][..]),
        (None, &[10_000, 30_000][..]),
    ] {
        for &n in sizes {
            let (x, y) = (
                x_all.slice(s![..n, ..]).to_owned(),
                y_all.slice(s![..n]).to_owned(),
            );
            let mut best = f64::INFINITY;
            let mut model = None;
            for _ in 0..3 {
                let t0 = Instant::now();
                model = Some(linfa(&x, &y, SplitQuality::Gini, depth, f32::EPSILON)?);
                best = best.min(t0.elapsed().as_secs_f64());
            }
            let m = model.expect("fitted three times");
            let mut t_pred = f64::INFINITY;
            let mut acc = 0.0;
            for _ in 0..3 {
                let t0 = Instant::now();
                let pred = m.predict(&x_te);
                t_pred = t_pred.min(t0.elapsed().as_secs_f64());
                acc = accuracy(&pred, &y_te);
            }
            let shown = depth.map_or("full".to_string(), |d| d.to_string());
            println!(
                "  {shown:>5}  {n:7}  {best:9.3}  {t_pred:8.3}  {:7}  {acc:.4}",
                m.num_leaves()
            );
        }
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    against_sklearn()?;
    ties_across_nodes()?;
    small_details()?;
    timings()?;
    Ok(())
}
