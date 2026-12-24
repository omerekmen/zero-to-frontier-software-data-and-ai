// The compiler refuses this program, and this is its purpose.
use std::collections::HashMap;

/// So many ways lead up a staircase, if Ben takes one step or two at a time.
fn ways(steps: u32, memory: &mut HashMap<u32, u64>) -> u64 {
    if steps < 2 {
        return 1;
    }
    *memory.entry(steps).or_insert_with(|| ways(steps - 1, memory) + ways(steps - 2, memory))
}

fn main() {
    println!("{}", ways(50, &mut HashMap::new()));
}
