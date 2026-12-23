//! Four published crates on the same data as reduce-rs, with the seconds they take.

use linfa::prelude::*;
use linfa_ica::fast_ica::{FastIca, GFunc};
use linfa_reduction::Pca;
use linfa_tsne::TSneParams;
use manifolds_rs::{TsneParams, UmapParams, tsne, umap};
use ndarray::Array2;
use reduce_rs::{Matrix, dot, tsne::in_parallel, tsne::nearest};
use std::{error::Error, time::Instant};

const DATA: &str = "../python";

fn clock<T>(f: impl FnOnce() -> T) -> (T, f64) {
    let start = Instant::now();
    let result = f();
    (result, start.elapsed().as_secs_f64())
}

fn array(x: &Matrix) -> Array2<f64> {
    Array2::from_shape_vec((x.rows(), x.cols), x.data.clone()).expect("the shape fits")
}

/// The share of the ten nearest neighbours that are still among the ten nearest on the map,
/// for at most 5,000 of the points.
fn kept(x: &Matrix, map: &Matrix) -> f64 {
    let (n, step) = (x.rows(), x.rows().div_ceil(5_000));
    let kept = in_parallel(n.div_ceil(step), 2, |i| {
        let near = |m| {
            nearest(m, i * step, 10)
                .into_iter()
                .map(|p| p.index)
                .collect::<Vec<_>>()
        };
        let (a, b) = (near(x), near(map));
        a.iter().filter(|j| b.contains(j)).count()
    });
    kept.iter().sum::<usize>() as f64 / (10 * kept.len()) as f64
}

/// A map given as one list of coordinates for each axis, as pairs.
fn pairs(axes: &[Vec<f32>]) -> Matrix {
    let points = axes[0].iter().zip(&axes[1]);
    Matrix::new(
        points
            .flat_map(|(&a, &b)| [f64::from(a), f64::from(b)])
            .collect(),
        2,
    )
}

/// The largest correlation of every true source with one of the found ones.
fn matches(found: &Matrix, truth: &Matrix) -> Vec<f64> {
    let column = |m: &Matrix, j: usize| {
        let c: Vec<f64> = m.iter().map(|row| row[j]).collect();
        let mean = c.iter().sum::<f64>() / c.len() as f64;
        c.into_iter().map(|v| v - mean).collect::<Vec<_>>()
    };
    let cosine = |a: &[f64], b: &[f64]| dot(a, b).abs() / (dot(a, a) * dot(b, b)).sqrt();
    let best = |j| {
        let truth = column(truth, j);
        (0..found.cols)
            .map(|i| cosine(&column(found, i), &truth))
            .fold(0.0, f64::max)
    };
    (0..truth.cols).map(best).collect()
}

fn main() -> Result<(), Box<dyn Error>> {
    let read = |name: &str| Matrix::read_csv(format!("{DATA}/{name}.csv"));
    let digits = read("digits")?;

    println!("1. linfa-reduction: PCA of the digits, 10 components");
    let ours = reduce_rs::pca::Pca::fit(&digits, 10, 1);
    let theirs = Pca::params(10).fit(&DatasetBase::from(array(&digits)))?;
    let both = theirs.explained_variance().into_iter().zip(&ours.variances);
    let gap = both.map(|(a, b)| (a / b - 1.0).abs()).fold(0.0, f64::max);
    println!("   largest relative gap between the variances {gap:.1e}");

    println!("2. linfa-ica: correlation with scikit-learn's sources, by the seed");
    let (mixture, sources) = (read("mixture")?, read("mixture_sources")?);
    for seed in 0..3 {
        let model = FastIca::params()
            .ncomponents(3)
            .gfunc(GFunc::Logcosh(1.0))
            .random_state(seed)
            .fit(&DatasetBase::from(array(&mixture)))?;
        let found = model.predict(&array(&mixture));
        let found = Matrix::new(found.iter().copied().collect(), 3);
        let text: Vec<_> = matches(&found, &sources)
            .iter()
            .map(|c| format!("{c:.4}"))
            .collect();
        println!("   seed {seed}: {}", text.join("  "));
    }

    println!("3. Maps, perplexity 30, 1,000 steps: neighbours kept, seconds");
    let clothes = Matrix::read_f32(format!("{DATA}/clothes50.f32"), 50)?;
    let sets = [
        ("digits", digits),
        ("clothes", clothes.head(10_000)),
        ("clothes", clothes),
    ];
    for (name, x) in &sets {
        let n = x.rows();
        let floats: Vec<f32> = x.data.iter().map(|&v| v as f32).collect();
        let report = |method: &str, map: &Matrix, seconds: f64| {
            println!(
                "time {name:8} {n:6} {method:24} {:.3}   {seconds:.2} s",
                kept(x, map)
            );
        };
        if n <= 10_000 {
            let set = TSneParams::embedding_size(2)
                .perplexity(30.0)
                .approx_threshold(0.5);
            let (map, seconds) = clock(|| set.max_iter(1000).transform(array(x)));
            report(
                "linfa-tsne",
                &Matrix::new(map?.iter().copied().collect(), 2),
                seconds,
            );
        }
        let rows: Vec<&[f32]> = floats.chunks(x.cols).collect();
        let distance = |a: &&[f32], b: &&[f32]| {
            a.iter()
                .zip(*b)
                .map(|(a, b)| (a - b) * (a - b))
                .sum::<f32>()
                .sqrt()
        };
        for fft in [false, true] {
            if n > 10_000 && !fft {
                continue;
            }
            let (map, seconds) = clock(|| {
                let mut model = bhtsne::tSNE::<f32, &[f32], 2>::new(&rows);
                model.perplexity(30.0).epochs(1000);
                if fft {
                    model.fit_sne(distance)
                } else {
                    model.barnes_hut(0.5, distance)
                };
                model.embedding()
            });
            let map = Matrix::new(map.into_iter().map(f64::from).collect(), 2);
            report(
                if fft {
                    "bhtsne, FFT"
                } else {
                    "bhtsne, Barnes-Hut"
                },
                &map,
                seconds,
            );
        }
        let input = (&floats[..], n, x.cols);
        let set = TsneParams::new_default_2d(Some(30.0));
        for kind in ["bh", "fft"] {
            if n <= 10_000 || kind == "fft" {
                let (map, seconds) = clock(|| tsne(input, None, &set, kind, 0, 0));
                report(
                    &format!("manifolds-rs, t-SNE {kind}"),
                    &pairs(&map?),
                    seconds,
                );
            }
        }
        let set = UmapParams::new_default_2d(Some(0.1), None);
        let (map, seconds) = clock(|| umap(input, None, &set, 0, 0));
        report("manifolds-rs, UMAP", &pairs(&map?), seconds);
    }
    Ok(())
}
