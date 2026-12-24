//! Which shelf keeps which promise?

use flat::exam::exam;
use flat::shelves::{MemoryShelf, TidyShelf};

fn main() {
    let (memory, tidy) = (exam(|_| MemoryShelf::default()), exam(|_| TidyShelf::default()));
    println!("{:30}{:>8}{:>8}", "", "memory", "tidy");
    for ((words, first), (_, second)) in memory.iter().zip(&tidy) {
        let word = |passed: &bool| if *passed { "yes" } else { "NO" };
        println!("{words:30}{:>8}{:>8}", word(first), word(second));
    }
}
