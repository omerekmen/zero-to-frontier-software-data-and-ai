//! Compares the crate with scikit-learn's answers and measures its speed on 70,000 pictures.
//! The files come from python/export_for_rust.py.

use reduce_rs::{
    Matrix,
    ica::Ica,
    pca::Pca,
    tsne::{self, Affinities, Settings},
};
use std::{io, time::Instant};

const DATA: &str = "../python";

fn clock<T>(f: impl FnOnce() -> T) -> (T, f64) {
    let start = Instant::now();
    let result = f();
    (result, start.elapsed().as_secs_f64())
}

fn largest_gap(a: &Matrix, b: &Matrix) -> f64 {
    a.data
        .iter()
        .zip(&b.data)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max)
}

/// The share of the ten nearest neighbours that are still among the ten nearest on the map, for
/// at most 5,000 of the points.
fn neighbours_kept(x: &Matrix, map: &Matrix) -> f64 {
    let step = x.rows().div_ceil(5_000);
    let kept = tsne::in_parallel(x.rows().div_ceil(step), 2, |i| {
        let near = |m| {
            tsne::nearest(m, i * step, 10)
                .into_iter()
                .map(|n| n.index)
                .collect::<Vec<_>>()
        };
        let (a, b) = (near(x), near(map));
        a.iter().filter(|j| b.contains(j)).count()
    });
    kept.iter().sum::<usize>() as f64 / (10 * kept.len()) as f64
}

fn main() -> io::Result<()> {
    let read = |name: &str| Matrix::read_csv(format!("{DATA}/{name}.csv"));
    let digits = read("digits")?;
    let pca = Pca::fit(&digits, 10, 1);
    let z = pca.transform(&digits);
    println!("the digits, 10 components: variance kept {:.1}%", {
        100.0 * pca.variances.iter().sum::<f64>() / pca.total
    });
    println!("largest gap to scikit-learn's scores {:.1e}", {
        largest_gap(&z, &read("digits_scores")?)
    });

    let mixture = read("mixture")?;
    let ica = Ica::fit(&mixture, &read("mixture_start")?, 1e-10);
    println!(
        "three signals: {} rounds, largest gap to scikit-learn's sources {:.1e}",
        { ica.rounds },
        largest_gap(&ica.sources(&mixture), &read("mixture_sources")?)
    );

    println!("\nt-SNE of the digits, 1,000 steps: divergence, neighbours kept");
    let start: Vec<[f64; 2]> = read("digits_start")?.data.as_chunks().0.to_vec();
    let p = Affinities::new(&digits, 30.0, 2);
    for theta in [0.0, 0.5] {
        let set = Settings {
            steps: 1000,
            theta,
            threads: 2,
        };
        let (map, seconds) = clock(|| tsne::fit(&p, start.clone(), &set));
        let loss = tsne::divergence(&map, &p, &Settings { theta: 0.0, ..set });
        let kept = neighbours_kept(&digits, &Matrix::new(map.concat(), 2));
        println!("time digits, theta {theta}   {seconds:.2} s   {loss:.4}   {kept:.3}");
    }

    println!("\n70,000 pictures of clothes, 784 features, 50 components");
    let clothes = Matrix::read_f32(format!("{DATA}/clothes.f32"), 784)?;
    for threads in [1, 2] {
        let (pca, seconds) = clock(|| Pca::fit(&clothes, 50, threads));
        let kept = pca.variances.iter().sum::<f64>() / pca.total;
        println!("time PCA, {threads} threads   {seconds:.2} s   variance kept {kept:.5}");
    }

    println!(
        "\nt-SNE from these components, two threads: seconds for the neighbours and for 1,000"
    );
    println!("steps, divergence, neighbours kept");
    let z = Matrix::read_f32(format!("{DATA}/clothes50.f32"), 50)?;
    for n in [1_000, 3_000, 10_000, 30_000, 70_000] {
        let x = z.head(n);
        let scale = 1e-4 / (x.iter().map(|r| r[0] * r[0]).sum::<f64>() / n as f64).sqrt();
        let start = x.iter().map(|r| [r[0] * scale, r[1] * scale]).collect();
        let (p, search) = clock(|| Affinities::new(&x, 30.0, 2));
        let set = Settings {
            steps: 1000,
            theta: 0.5,
            threads: 2,
        };
        let (map, layout) = clock(|| tsne::fit(&p, start, &set));
        let loss = tsne::divergence(&map, &p, &set);
        let kept = neighbours_kept(&x, &Matrix::new(map.concat(), 2));
        println!("time t-SNE {n:6}   {search:.2} s   {layout:.2} s   {loss:.3}   {kept:.3}");
    }
    Ok(())
}
