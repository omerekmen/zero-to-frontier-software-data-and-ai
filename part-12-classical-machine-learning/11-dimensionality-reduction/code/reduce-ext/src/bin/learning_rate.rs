//! Why the maps of bhtsne 0.7.14 keep few neighbours: its automatic learning rate, n / 48, is
//! scikit-learn's, made for a gradient with the factor 4. The crate's gradient has no such factor,
//! and its gains never exceed 2, so 1,000 steps are not enough. Larger rates repair it.

use reduce_rs::{Matrix, tsne::in_parallel, tsne::nearest};
use std::error::Error;

const DATA: &str = "../python";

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

fn main() -> Result<(), Box<dyn Error>> {
    let digits = Matrix::read_csv(format!("{DATA}/digits.csv"))?;
    let clothes = Matrix::read_f32(format!("{DATA}/clothes50.f32"), 50)?;
    println!("neighbours kept by bhtsne::fit_sne, 1,000 steps, by the learning rate");
    println!("     n   automatic    n/12     n/3       n");
    for x in [digits, clothes.head(10_000), clothes] {
        let n = x.rows();
        let floats: Vec<f32> = x.data.iter().map(|&v| v as f32).collect();
        let rows: Vec<&[f32]> = floats.chunks(x.cols).collect();
        let distance = |a: &&[f32], b: &&[f32]| {
            let squares = a.iter().zip(*b).map(|(a, b)| (a - b) * (a - b));
            squares.sum::<f32>().sqrt()
        };
        let share = |rate: Option<f32>| {
            let mut model = bhtsne::tSNE::<f32, &[f32], 2>::new(&rows);
            model.perplexity(30.0).epochs(1000);
            if let Some(rate) = rate {
                model.learning_rate(rate);
            }
            model.fit_sne(distance);
            let map = model.embedding().into_iter().map(f64::from).collect();
            kept(&x, &Matrix::new(map, 2))
        };
        let rate = |divisor: f32| Some(n as f32 / divisor);
        println!(
            "{n:6}   {:9.3}   {:5.3}   {:5.3}   {:5.3}",
            share(None),
            share(rate(12.0)),
            share(rate(3.0)),
            share(rate(1.0))
        );
    }
    Ok(())
}
