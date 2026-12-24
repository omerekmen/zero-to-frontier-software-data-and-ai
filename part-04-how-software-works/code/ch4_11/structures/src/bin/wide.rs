//! Two million numbers in B-trees with narrow and with wide nodes. How high do they grow, and
//! how long does it take to find one number?

use std::hint::black_box;
use std::time::Instant;
use structures::dice::Dice;
use structures::tree::Tree;

fn measure<const MOST: usize>(numbers: &[u64], questions: &[u64]) {
    let begin = Instant::now();
    let mut tree = Tree::<u64, u64, MOST>::default();
    for &number in numbers {
        tree.insert(number, number);
    }
    let insert = begin.elapsed().as_secs_f64() * 1e9 / numbers.len() as f64;
    let begin = Instant::now();
    for question in questions {
        assert!(black_box(tree.get(question)).is_some());
    }
    let find = begin.elapsed().as_secs_f64() * 1e9 / questions.len() as f64;
    println!("{MOST:14}{:8}{insert:11.0} ns{find:9.0} ns", tree.depth());
}

fn main() {
    let mut dice = Dice(1);
    let numbers: Vec<u64> = (0..2_000_000).map(|_| dice.number()).collect();
    let questions: Vec<u64> = (0..1_000_000).map(|_| numbers[dice.below(numbers.len())]).collect();
    println!("keys in a node   depth    to insert   to find");
    measure::<2>(&numbers, &questions);
    measure::<5>(&numbers, &questions);
    measure::<11>(&numbers, &questions);
    measure::<31>(&numbers, &questions);
    measure::<127>(&numbers, &questions);
    measure::<511>(&numbers, &questions);
    measure::<2047>(&numbers, &questions);
}
