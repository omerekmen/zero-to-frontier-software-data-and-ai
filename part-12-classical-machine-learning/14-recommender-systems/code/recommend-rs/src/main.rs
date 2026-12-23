//! Trains and tests the models on six million ratings, and measures what they cost.

use std::error::Error;
use std::path::Path;
use std::time::{Duration, Instant};

use recommend_rs::data::{BOOKS, Ratings};
use recommend_rs::factors::{Factors, Settings, fold_in, shared};
use recommend_rs::lists::best;
use recommend_rs::neighbours::Neighbours;
use recommend_rs::search::{Catalogue, Reader};
use recommend_rs::trial::{Random, Trial};

const THREADS: usize = 2;
const LENGTH: usize = 10;

fn timed<T>(work: impl FnOnce() -> T) -> (T, Duration) {
    let start = Instant::now();
    let result = work();
    (result, start.elapsed())
}

fn main() -> Result<(), Box<dyn Error>> {
    let path = Path::new("../python/data/ratings.csv");
    let (all, time) = timed(|| Ratings::read(path));
    let all = all?;
    println!("{} ratings read in {time:.2?}", all.len());

    let trial = Trial::at_random(&all);
    let (seen, readers) = (&trial.seen, &trial.readers);
    println!(
        "a tenth hidden at random, {} readers, {THREADS} threads",
        readers.len()
    );
    let (near, time) = timed(|| Neighbours::fit(seen, 20, THREADS));
    let value = trial.quality(THREADS, |u, scores| near.scores(seen.row(u), scores));
    println!("  neighbours          fit {time:8.2?}   NDCG {value:.4}");
    let settings = |k| Settings {
        k,
        alpha: 0.3,
        lambda: 0.003,
        sweeps: 8,
        threads: THREADS,
    };
    for k in [16, 32, 64, 128] {
        let (model, time) = timed(|| Factors::fit(seen, settings(k)));
        let value = trial.quality(THREADS, |u, scores| model.scores(model.reader(u), scores));
        println!("  factors, k = {k:3}    fit {time:8.2?}   NDCG {value:.4}");
    }

    let settings = settings(64);
    let model = Factors::fit(seen, settings);
    let some = &readers[..20_000];
    println!("one reader, one thread, k = 64");
    let everybody = shared(&model.books, settings.k, settings.alpha);
    let mut vector = vec![0.0; settings.k];
    let (_, time) = timed(|| {
        for &u in some {
            fold_in(seen.row(u), &model.books, &everybody, settings, &mut vector);
        }
    });
    println!(
        "  the vector of a new reader                {:7.1?}",
        time / 20_000
    );
    let mut scores = vec![0.0; BOOKS];
    let (_, time) = timed(|| {
        for &u in some {
            model.scores(model.reader(u), &mut scores);
            assert_eq!(best(&scores, seen.row(u), LENGTH).len(), LENGTH);
        }
    });
    println!(
        "  the ten best of 10,000, one by one        {:7.1?}",
        time / 20_000
    );
    let books = Catalogue::new(model.books.clone(), settings.k);
    let ask = |&u: &usize| Reader {
        vector: model.reader(u),
        known: seen.row(u),
    };
    let (_, time) = timed(|| {
        for u in some {
            assert_eq!(books.exact(&[ask(u)], LENGTH)[0].len(), LENGTH);
        }
    });
    println!(
        "  the ten best of 10,000, 64 at a time      {:7.1?}",
        time / 20_000
    );

    // a million books: a hundred variations of every real one
    let size = (model.books.iter().map(|x| x * x).sum::<f32>() / model.books.len() as f32).sqrt();
    let mut random = Random::new(7);
    let many = (0..100).flat_map(|_| model.books.iter());
    let noisy = many.map(|x| x + 0.5 * size * (random.uniform() + random.uniform() - 1.0));
    let books = Catalogue::new(noisy.collect(), settings.k);
    let asked: Vec<Reader> = readers.iter().step_by(530).take(100).map(ask).collect();
    println!(
        "one reader, one thread, the ten best of {} books",
        books.len()
    );
    let (truth, time) = timed(|| {
        asked
            .iter()
            .map(|&r| books.exact(&[r], LENGTH).remove(0))
            .collect::<Vec<_>>()
    });
    println!(
        "  exactly, one reader after the other       {:7.2?}",
        time / 100
    );
    let (_, time) = timed(|| books.exact(&asked, LENGTH));
    println!(
        "  exactly, 100 readers at once              {:7.2?}",
        time / 100
    );
    for few in [10, 20, 50] {
        let (lists, time) = timed(|| {
            asked
                .iter()
                .map(|&r| books.rough(r, few, LENGTH))
                .collect::<Vec<_>>()
        });
        let same = |(a, b): (&Vec<u32>, &Vec<u32>)| a.iter().filter(|x| b.contains(x)).count();
        let found: usize = lists.iter().zip(&truth).map(same).sum();
        println!(
            "  one byte per number, then the best {few}     {:7.2?}   {:.1}% found",
            time / 100,
            found as f64 / 10.0
        );
    }
    Ok(())
}
