//! The same tasks with published crates: discorec and hnsw_rs.

use std::error::Error;
use std::path::Path;
use std::time::{Duration, Instant};

use discorec::RecommenderBuilder;
use hnsw_rs::prelude::{DistL2, Hnsw};
use recommend_rs::data::Ratings;
use recommend_rs::factors::{Factors, Settings};
use recommend_rs::linalg::dot;
use recommend_rs::search::{Catalogue, Reader};
use recommend_rs::trial::{Random, Trial};

const THREADS: usize = 2;

fn timed<T>(work: impl FnOnce() -> T) -> (T, Duration) {
    let start = Instant::now();
    let result = work();
    (result, start.elapsed())
}

fn scores(readers: &[f32], books: &[f32], k: usize, reader: usize, scores: &mut [f32]) {
    let vector = &readers[reader * k..][..k];
    for (score, book) in scores.iter_mut().zip(books.chunks_exact(k)) {
        *score = dot(vector, book);
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    let all = Ratings::read(Path::new("../python/data/ratings.csv"))?;
    let trial = Trial::at_random(&all);
    let seen = &trial.seen;
    println!(
        "a tenth hidden at random, {} readers, {THREADS} threads, k = 64, 8 sweeps",
        trial.readers.len()
    );

    let settings = Settings {
        k: 64,
        alpha: 0.3,
        lambda: 0.003,
        sweeps: 8,
        threads: THREADS,
    };
    let k = settings.k;
    let (model, time) = timed(|| Factors::fit(seen, settings));
    let value = trial.quality(THREADS, |u, out| {
        scores(&model.readers, &model.books, k, u, out)
    });
    println!("  recommend-rs, factors          {time:8.2?}   NDCG {value:.4}");
    let triples: Vec<(u32, u32, f32)> = (0..seen.height())
        .flat_map(|u| seen.row(u).iter().map(move |&b| (u as u32, b, 1.0)))
        .collect();
    let (fitted, time) = timed(|| {
        let mut builder = RecommenderBuilder::new();
        builder
            .factors(64)
            .iterations(8)
            .alpha(1.0 / 0.3)
            .regularization(70.0)
            .seed(1);
        builder.fit_implicit(&triples)
    });
    let (mut readers, mut books) = (
        vec![0.0f32; seen.height() * 64],
        vec![0.0f32; seen.width * 64],
    );
    for (id, place) in readers.chunks_exact_mut(k).enumerate() {
        if let Some(vector) = fitted.user_factors(&(id as u32)) {
            place.copy_from_slice(&vector[..k]);
        }
    }
    for (id, place) in books.chunks_exact_mut(k).enumerate() {
        if let Some(vector) = fitted.item_factors(&(id as u32)) {
            place.copy_from_slice(&vector[..k]);
        }
    }
    let value = trial.quality(THREADS, |u, out| scores(&readers, &books, 64, u, out));
    println!("  discorec, one thread           {time:8.2?}   NDCG {value:.4}");

    let copies: usize = std::env::args().nth(1).map_or(Ok(20), |n| n.parse())?;
    let size = (model.books.iter().map(|x| x * x).sum::<f32>() / model.books.len() as f32).sqrt();
    let mut random = Random::new(7);
    let many = (0..copies).flat_map(|_| model.books.iter());
    let vectors: Vec<f32> = many
        .map(|x| x + 0.5 * size * (random.uniform() + random.uniform() - 1.0))
        .collect();
    let longest = vectors
        .chunks_exact(k)
        .map(|v| dot(v, v))
        .fold(0.0, f32::max);
    // one more number makes all vectors equally long: now the nearest one is also the best one
    let extended: Vec<Vec<f32>> = vectors
        .chunks_exact(k)
        .map(|v| {
            v.iter()
                .copied()
                .chain([(longest - dot(v, v)).max(0.0).sqrt()])
                .collect()
        })
        .collect();
    let index = Hnsw::<f32, DistL2>::new(16, extended.len(), 16, 100, DistL2 {});
    let pairs: Vec<(&Vec<f32>, usize)> = extended.iter().zip(0..).collect();
    let (_, time) = timed(|| index.parallel_insert(&pairs));
    println!(
        "hnsw_rs, {} books: index built in {time:.1?}",
        extended.len()
    );
    let books = Catalogue::new(vectors, 64);
    let asked: Vec<&[f32]> = trial
        .readers
        .iter()
        .step_by(53)
        .take(1000)
        .map(|&u| model.reader(u))
        .collect();
    let ask: Vec<Reader> = asked
        .iter()
        .map(|&vector| Reader { vector, known: &[] })
        .collect();
    let (truth, time) = timed(|| {
        ask.iter()
            .map(|&r| books.exact(&[r], 10).remove(0))
            .collect::<Vec<_>>()
    });
    println!(
        "  exactly, one after the other   {:8.1?} per reader",
        time / 1000
    );
    let queries: Vec<Vec<f32>> = asked
        .iter()
        .map(|v| v.iter().copied().chain([0.0]).collect())
        .collect();
    for effort in [20, 50, 100, 200, 400] {
        let (lists, time) = timed(|| {
            queries
                .iter()
                .map(|q| index.search(q, 10, effort))
                .collect::<Vec<_>>()
        });
        let found: usize = lists
            .iter()
            .zip(&truth)
            .map(|(list, truth)| {
                list.iter()
                    .filter(|n| truth.contains(&(n.d_id as u32)))
                    .count()
            })
            .sum();
        println!(
            "  index, effort {effort:3}              {:8.1?} per reader   {:.1}% found",
            time / 1000,
            found as f64 / 100.0
        );
    }
    Ok(())
}
