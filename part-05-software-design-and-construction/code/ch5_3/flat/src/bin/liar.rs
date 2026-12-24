//! What happens to a map and to a sort if the order lies?

use std::collections::BTreeMap;

use flat::roughly::Roughly;

fn main() {
    // A thousand rides, and their prices jump up and down between 3 and 53 euros.
    let prices: Vec<Roughly> = (0..1000).map(|i| Roughly(300 + i * 2741 % 5000)).collect();
    let mut map = BTreeMap::new();
    for (number, &price) in prices.iter().enumerate() {
        map.insert(price, number);
    }
    println!("rides put into the map: {}", prices.len());
    println!("rides that it has kept: {}", map.len());
    let mut sorted = prices.clone();
    sorted.sort();
    println!("sorted: {:?} ...", &sorted[..8]);
}
