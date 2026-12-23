//! The same three tables and the taxis with published crates.

use anomaly_rs::{
    few,
    forest::Forest,
    metrics,
    random::Random,
    rows::{Rows, read_f64},
    seasonal::{Seasonal, incidents},
};
use extended_isolation_forest::{Forest as Extended, ForestOptions};
use libsvm_rs::{
    SvmNode, SvmParameter, SvmProblem, SvmType, predict::predict_values, train::svm_train,
};
use ndarray::{Array2, ArrayView1};
use petal_neighbors::BallTree;
use rcf3::{Forest as CutForest, OnlineIForest};
use std::{error::Error, fs, path::Path, time::Instant};

type Answer<T> = Result<T, Box<dyn Error>>;

fn main() -> Answer<()> {
    libsvm_rs::set_quiet(true);
    let folder = Path::new("../python/data/rust");
    println!("AUC, and milliseconds for learning and scoring on one core");
    println!("{:40}{:>14}{:>14}{:>14}", "", "6_cardio", "32_shuttle", "38_thyroid");
    let tables = [
        table::<21>(folder, "6_cardio")?,
        table::<9>(folder, "32_shuttle")?,
        table::<6>(folder, "38_thyroid")?,
    ];
    for (k, (name, ..)) in tables[0].iter().enumerate() {
        let cells = tables.each_ref().map(|t| format!("{:.3} {:5.0}", t[k].1, t[k].2));
        println!("{name:40}{:>14}{:>14}{:>14}", cells[0], cells[1], cells[2]);
    }
    taxis(&read_f64(&folder.join("taxis.values"))?)
}

/// (method, AUC, milliseconds) for every method on one table with `N` columns.
fn table<const N: usize>(folder: &Path, name: &str) -> Answer<Vec<(&'static str, f64, f64)>> {
    let rows = Rows::read(&folder.join(format!("{name}.rows")), N)?;
    let bytes = fs::read(folder.join(format!("{name}.labels")))?;
    let strange: Vec<bool> = bytes.into_iter().map(|byte| byte == 1).collect();
    let (arrays, _) = rows.values.as_chunks::<N>();
    let mut results = Vec::new();
    let mut run = |method, work: &dyn Fn() -> Answer<Vec<f32>>| -> Answer<()> {
        let start = Instant::now();
        let scores = work()?;
        let ms = start.elapsed().as_secs_f64() * 1e3;
        results.push((method, metrics::auc(&scores, &strange), ms));
        Ok(())
    };
    run("this chapter, 8 random rows", &|| Ok(few::score(&rows, &rows, 100, 0, 1)))?;
    run("this chapter, isolation forest", &|| {
        Ok(Forest::fit(&rows, 100, 256, 0, 1).score(&rows, 1))
    })?;
    for (method, extension_level) in
        [("extended-isolation-forest, plain", 0), ("extended-isolation-forest, slanted", N - 1)]
    {
        run(method, &|| {
            let options = ForestOptions {
                n_trees: 100,
                sample_size: 256,
                max_tree_depth: None,
                extension_level,
            };
            let forest = Extended::from_slice(arrays, &options).map_err(|e| format!("{e:?}"))?;
            Ok(arrays.iter().map(|row| forest.score(row) as f32).collect())
        })?;
    }
    // A stream detector forgets, so the order matters: as in the file, and shuffled.
    let mut mixed: Vec<usize> = (0..rows.len()).collect();
    let mut random = Random::new(1);
    (1..mixed.len()).for_each(|i| mixed.swap(i, random.below(i + 1)));
    for (method, order) in [
        ("rcf3, cut forest, order of the file", (0..rows.len()).collect()),
        ("rcf3, cut forest, shuffled", mixed.clone()),
    ] {
        run(method, &|| {
            let mut forest = CutForest::builder(N).num_trees(100).seed(0).build()?;
            order.iter().try_for_each(|&i: &usize| forest.update(&arrays[i]))?;
            arrays.iter().map(|row| Ok(forest.score(row)? as f32)).collect()
        })?;
    }
    run("rcf3, online isolation forest, shuffled", &|| {
        let mut forest = OnlineIForest::builder(N).num_trees(100).seed(0).build()?;
        mixed.iter().try_for_each(|&i| forest.update(&arrays[i]))?;
        arrays.iter().map(|row| Ok(forest.score(row)? as f32)).collect()
    })?;
    run("petal-neighbors, 20th neighbour", &|| {
        let points = Array2::from_shape_vec((rows.len(), N), rows.values.clone())?;
        let tree = BallTree::euclidean(points)?;
        let far = |row: &[f32; N]| tree.query(&ArrayView1::from(row), 21).1[20];
        Ok(arrays.iter().map(far).collect())
    })?;
    run("libsvm-rs, one-class machine", &|| {
        let instances: Vec<Vec<SvmNode>> = arrays
            .iter()
            .map(|row| {
                (1..).zip(row).map(|(index, &x)| SvmNode { index, value: x.into() }).collect()
            })
            .collect();
        let param = SvmParameter { svm_type: SvmType::OneClass, nu: 0.5, ..Default::default() };
        let problem = SvmProblem { labels: vec![1.0; rows.len()], instances };
        let model = svm_train(&problem, &param);
        let score = |row: &Vec<SvmNode>| {
            let mut value = [0.0];
            predict_values(&model, row, &mut value);
            -value[0] as f32
        };
        Ok(problem.instances.iter().map(score).collect())
    })?;
    Ok(results)
}

/// A random cut forest knows no weeks. It sees windows of one day.
fn taxis(values: &[f64]) -> Answer<()> {
    let mut detector = Seasonal::new(7 * 48, 8);
    let verdicts: Vec<_> = values.iter().map(|&value| detector.push(value)).collect();
    let loud = |&i: &usize| verdicts[i].is_some_and(|z: f64| z.abs() > 4.0);
    let weekly = incidents((0..values.len()).filter(loud), 48);
    let count: usize = weekly.iter().map(|(_, _, count)| count).sum();

    let mut forest = CutForest::builder(1).shingle_size(48).num_trees(100).seed(0).build()?;
    let start = Instant::now();
    let scores = values
        .iter()
        .map(|&value| forest.update_and_score(&[value as f32]))
        .collect::<Result<Vec<_>, _>>()?;
    let each = start.elapsed().as_secs_f64() * 1e6 / values.len() as f64;
    let mut top: Vec<usize> = (8 * 7 * 48..values.len()).collect();
    top.sort_unstable_by(|&a, &b| scores[b].total_cmp(&scores[a]));
    top.truncate(count);
    top.sort_unstable();
    let daily = incidents(top.into_iter(), 48);
    let shared = weekly.iter().filter(|w| daily.iter().any(|d| d.0 <= w.1 && w.0 <= d.1)).count();
    println!("\ntaxis: {count} alarms of the weekly baseline are {} incidents", weekly.len());
    println!("  the {count} highest scores of a random cut forest are {}", daily.len());
    println!("  {shared} of the {} are among them; {each:.0} microseconds per value", weekly.len());
    Ok(())
}
