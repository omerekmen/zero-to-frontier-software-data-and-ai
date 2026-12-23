//! Compares the crate with the Python version, and measures the time.

use std::{hint::black_box, io, path::Path, time::Instant};

use causal_rs::{
    forest::{Forest, Settings},
    graph::Graph,
    lottery::{ALL, Test},
    parallel::{self, cores},
    random::Random,
    rows::{Rows, read_f64},
    sums::{self, Sums},
    uplift::qini,
};

/// The two groups of one lottery among the customers.
fn groups(customers: &[[f64; 4]], treated: impl Fn(usize) -> bool) -> [Sums; 2] {
    let mut groups = [Sums::default(); 2];
    for (i, &[before, after, ..]) in customers.iter().enumerate() {
        groups[usize::from(treated(i))].add(before, after);
    }
    groups
}

/// The mean effect among the customers who had bought the same kinds of clothes before (columns
/// 1 and 2), for every new customer.
fn by_kind(x: &Rows, treated: &[bool], y: &[f32], new: &Rows) -> Vec<f32> {
    let kind = |row: &[f32]| usize::from(row[1] == 1.0) + 2 * usize::from(row[2] == 1.0);
    let mut groups = [[Sums::default(); 2]; 4];
    for i in 0..x.len() {
        groups[kind(x.row(i))][usize::from(treated[i])].add(0.0, f64::from(y[i]));
    }
    let effect = groups.map(|[no, yes]| sums::plain(&yes, &no).value as f32);
    (0..new.len()).map(|i| effect[kind(new.row(i))]).collect()
}

fn summary(values: &[f64]) -> String {
    let n = values.len() as f64;
    let mean = values.iter().sum::<f64>() / n;
    let spread = (values.iter().map(|v| (v - mean).powi(2)).sum::<f64>() / n).sqrt();
    format!("{mean:.1} ± {spread:.1}")
}

fn main() -> io::Result<()> {
    let folder = Path::new("../python/data/rust");
    let numbers = read_f64(&folder.join("customers.bin"))?;
    let customers = numbers.as_chunks::<4>().0;
    let answers = read_f64(&folder.join("answers.bin"))?;

    let [no, yes] = groups(customers, |i| customers[i][3] == 1.0);
    let clean = sums::without_past(&yes, &no);
    let mut orders = [Sums::default(); 2];
    for &[_, after, number, treated] in customers {
        orders[treated as usize].add(number, after);
    }
    let ratio = sums::ratio(&orders[1], &orders[0]);
    let mut found: Vec<f64> =
        [sums::plain(&yes, &no), clean, ratio].iter().flat_map(|e| [e.value, e.error]).collect();
    found.push(sums::anytime(clean, customers.len() as f64, 20_000.0, 0.05));
    let gap = found.iter().zip(&answers).map(|(a, b)| (a - b).abs()).fold(0.0, f64::max);
    println!("effects, errors, CUPED, ratio, any time: largest difference from Python {gap:.0e}");

    let arrows: Vec<(usize, usize)> = read_f64(&folder.join("arrows.bin"))?
        .as_chunks::<2>()
        .0
        .iter()
        .map(|&[a, b]| (a as usize, b as usize))
        .collect();
    let graph = Graph::new(16, &arrows);
    let start = Instant::now();
    let mut fair = graph.fair_sets(14, 15, 0);
    let time = start.elapsed();
    fair.sort_unstable();
    let same = fair.iter().map(|&set| set as f64).eq(read_f64(&folder.join("fair_sets.bin"))?);
    println!("\n{} smallest fair sets of a graph with 16 nodes, as in Python: {same}", fair.len());
    println!("  {:.2} ms", time.as_secs_f64() * 1e3);

    let names: Vec<String> = (0..1_000_000).map(|i| format!("customer-{i}")).collect();
    let test = Test { name: "button", traffic: ALL, shares: &[5000, 5000] };
    let start = Instant::now();
    let first = names.iter().filter(|name| test.group(name) == Some(0)).count();
    let time = start.elapsed().as_secs_f64() * 1e9 / names.len() as f64;
    println!("\nlottery: {first} of 1,000,000 customers in the first group, {time:.1} ns each");

    let start = Instant::now();
    let mut group = Sums::default();
    for _ in 0..500 {
        customers.iter().for_each(|&[before, after, ..]| group.add(before, after));
    }
    let time = start.elapsed().as_secs_f64() * 1e9 / black_box(group).count;
    println!("six numbers per group: {time:.1} ns for one more customer");

    println!("\n4,000 lotteries with nothing to find, 23,570 customers");
    for threads in [1, cores()] {
        let start = Instant::now();
        let alarms = parallel::collect(4000, threads, |range| {
            range
                .map(|round| {
                    let mut random = Random::new(round as u64);
                    let half = random.sample(customers.len() / 2, customers.len());
                    let mut treated = vec![false; customers.len()];
                    half.iter().for_each(|&i| treated[i as usize] = true);
                    let [no, yes] = groups(customers, |i| treated[i]);
                    [sums::plain(&yes, &no), sums::without_past(&yes, &no)]
                        .map(|e| u32::from((e.value / e.error).abs() > 1.96))
                })
                .collect()
        });
        let [a, b] = [0, 1].map(|k| alarms.iter().map(|alarm| alarm[k]).sum::<u32>());
        let share = |alarms: u32| f64::from(alarms) / 40.0;
        print!("  {threads} threads: {:4.0} ms", start.elapsed().as_secs_f64() * 1e3);
        println!(", false alarms {:.1}% plain, {:.1}% CUPED", share(a), share(b));
    }

    let x = Rows::read(&folder.join("emails.bin"), 10)?;
    let [mailed, visits] =
        ["mailed.bin", "visits.bin"].map(|name| Rows::read(&folder.join(name), 1));
    let (mailed, visits) = (mailed?.values, visits?.values);
    let settings = Settings { trees: 500, columns: 5, leaf: 100.0, seed: 0 };
    println!("\ncausal forest, women's mail, ten halves of {} customers", x.len());
    for threads in [1, cores()] {
        let (mut areas, mut simple, mut fit, mut predict) = (vec![], vec![], 0.0, 0.0);
        for round in 0..10 {
            let mut random = Random::new(round);
            let mut known = vec![false; x.len()];
            random.sample(x.len() / 2, x.len()).iter().for_each(|&i| known[i as usize] = true);
            let half = |wanted: bool| {
                let some: Vec<usize> = (0..x.len()).filter(|&i| known[i] == wanted).collect();
                let rows = some.iter().flat_map(|&i| x.row(i)).copied().collect();
                let treated: Vec<bool> = some.iter().map(|&i| mailed[i] == 1.0).collect();
                let y: Vec<f32> = some.iter().map(|&i| visits[i]).collect();
                (Rows::new(x.width, rows), treated, y)
            };
            let ((x, treated, y), (new, new_treated, new_y)) = (half(true), half(false));
            let start = Instant::now();
            let forest = Forest::fit(&x, &treated, &y, settings, threads);
            fit += start.elapsed().as_secs_f64() * 100.0;
            let start = Instant::now();
            let effects = forest.predict(&new, threads);
            predict += start.elapsed().as_secs_f64() * 100.0;
            areas.push(1000.0 * qini(&effects, &new_treated, &new_y));
            let table = by_kind(&x, &treated, &y, &new);
            simple.push(1000.0 * qini(&table, &new_treated, &new_y));
        }
        println!("  {threads} threads: learning {fit:.0} ms, predicting {predict:.0} ms");
        println!("    area above random: forest {}, table {}", summary(&areas), summary(&simple));
    }
    Ok(())
}
