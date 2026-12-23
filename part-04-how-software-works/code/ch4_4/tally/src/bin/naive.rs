//! The first try: it works, until somebody writes `| head` behind it.

use std::collections::HashMap;

fn main() {
    let mut counts = HashMap::new();
    for line in std::io::stdin().lines() {
        *counts.entry(line.unwrap()).or_insert(0) += 1;
    }
    let mut lines: Vec<_> = counts.into_iter().collect();
    lines.sort_by_key(|(_, count)| std::cmp::Reverse(*count));
    for (line, count) in lines {
        println!("{count:7} {line}");
    }
}
