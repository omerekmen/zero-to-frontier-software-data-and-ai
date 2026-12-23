//! The library on the data of python/export_for_rust.py: checks against scikit-learn, the work
//! that the bounds save, and the time that each method takes as the data grow.

use clusters_rs::Points;
use clusters_rs::dbscan::dbscan;
use clusters_rs::kmeans::fit;
use clusters_rs::linkage::{Linkage, cluster, cut, dendrogram, spanning_tree, ward};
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

fn clock<T>(work: impl FnOnce() -> T) -> (T, f64) {
    let start = Instant::now();
    let result = work();
    (result, start.elapsed().as_secs_f64())
}

fn sizes(labels: impl IntoIterator<Item = u32>) -> Vec<usize> {
    let mut sizes = Vec::new();
    for label in labels.into_iter().map(|c| c as usize) {
        sizes.resize(sizes.len().max(label + 1), 0);
        sizes[label] += 1;
    }
    sizes.sort_unstable_by(|a, b| b.cmp(a));
    sizes
}

fn main() -> Result<(), Box<dyn Error>> {
    let (x, start) = (csv("digits.csv")?, csv("digits_start.csv")?);
    let theirs = csv("digits_labels.csv")?;
    let found = fit(&x, &start, true, 1);
    let same = found
        .labels
        .iter()
        .zip(&theirs.data)
        .filter(|&(&a, &b)| f64::from(a) == b)
        .count();
    println!(
        "digits, k = 10, from scikit-learn's start: cost {:.6}",
        found.cost
    );
    println!(
        "the same cluster as scikit-learn for {same} of {} images",
        x.len()
    );
    let x = csv("penguins_x.csv")?;
    for linkage in [
        Linkage::Single,
        Linkage::Complete,
        Linkage::Average,
        Linkage::Ward,
    ] {
        let labels = cut(&cluster(&x, linkage), 3);
        println!("penguins, {linkage:?}, cut into 3: {:?}", sizes(labels));
    }

    println!("\nk-means, 200,000 points, 16 features, k = 64, from scikit-learn's k-means++ start");
    let (x, start) = (binary("blobs.f64", 16)?, csv("blobs_start.csv")?);
    for (name, skip, threads) in [
        ("every distance, 1 thread ", false, 1),
        ("every distance, 2 threads", false, 2),
        ("with bounds, 1 thread    ", true, 1),
        ("with bounds, 2 threads   ", true, 2),
    ] {
        let (found, seconds) = clock(|| fit(&x, &start, skip, threads));
        let share = found.distances as f64 / (found.rounds * x.len() * start.len()) as f64;
        let (rounds, cost) = (found.rounds, found.cost);
        println!(
            "time kmeans {name} {seconds:7.3} s   {rounds} rounds, {:5.1}% of the distances, cost {cost:.2}",
            100.0 * share
        );
    }

    println!("\nGrowth with the number of points in the plane");
    for n in [
        1000, 3000, 10_000, 20_000, 30_000, 100_000, 300_000, 1_000_000,
    ] {
        let x = binary(&format!("plane_{n}.f64"), 2)?;
        let ((labels, core), seconds) = clock(|| dbscan(&x, 0.4, 10));
        let clusters = labels.iter().flatten().max().map_or(0, |c| c + 1);
        let noise = labels.iter().filter(|c| c.is_none()).count();
        let core = core.iter().filter(|&&c| c).count();
        println!(
            "time grow DBSCAN {n:9} {seconds:9.4} s   {clusters} clusters, {core} core, {noise} noise"
        );
        if n <= 100_000 {
            let (merges, seconds) = clock(|| dendrogram(spanning_tree(&x)));
            println!(
                "time grow single {n:9} {seconds:9.4} s   last merge {:.4}",
                merges[n - 2].height
            );
            let (merges, seconds) = clock(|| ward(&x));
            println!(
                "time grow Ward   {n:9} {seconds:9.4} s   last merge {:.4}",
                merges[n - 2].height
            );
        }
        if n <= 20_000 {
            let (merges, seconds) = clock(|| cluster(&x, Linkage::Ward));
            println!(
                "time grow table  {n:9} {seconds:9.4} s   last merge {:.4}",
                merges[n - 2].height
            );
        }
    }
    Ok(())
}
