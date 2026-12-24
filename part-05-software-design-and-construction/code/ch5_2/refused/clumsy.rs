// This program is right. But clippy, the linter of Rust, has four ideas.
pub fn total(prices: &Vec<u64>) -> u64 {
    let mut sum = 0;
    for i in 0..prices.len() {
        sum = sum + prices[i];
    }
    return sum;
}
