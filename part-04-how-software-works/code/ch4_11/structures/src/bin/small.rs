//! From how many things on is a hash table quicker than a look at everything?
//! Prints nanoseconds for each question. Half of the questions are about things that are not there.

use std::collections::HashSet;
use std::hint::black_box;
use std::time::Instant;
use structures::dice::Dice;

fn measure(questions: &[u32], there: impl Fn(&u32) -> bool) -> f64 {
    let begin = Instant::now();
    let found = questions.iter().filter(|key| black_box(there(key))).count();
    assert!(found > questions.len() / 3);
    begin.elapsed().as_secs_f64() * 1e9 / questions.len() as f64
}

fn main() {
    println!("things  look at all  hash table");
    let mut dice = Dice(1);
    for size in [4, 8, 16, 32, 64, 128, 256] {
        let list: Vec<u32> = (0..size).map(|_| dice.number() as u32).collect();
        let table: HashSet<u32> = list.iter().copied().collect();
        let questions: Vec<u32> = (0..5_000_000)
            .map(|_| if dice.below(2) == 0 { list[dice.below(size)] } else { dice.number() as u32 })
            .collect();
        let (all, hash) = (
            measure(&questions, |key| list.contains(key)),
            measure(&questions, |key| table.contains(key)),
        );
        println!("{size:6}{all:10.1} ns{hash:9.1} ns");
    }
}
