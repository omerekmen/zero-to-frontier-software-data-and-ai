//! How long do 10 MB need, when only so many cards may be on their way? The time is computed in
//! a small world inside of the program: 100 Mbit per second, 20 ms from one end to the other.

use postcards::cards::Sender;
use postcards::world::World;

fn main() {
    let text = vec![7; 10_000_000];
    println!("{:>7}{:>10}{:>10}{:>10}", "window", "0% lost", "1% lost", "10% lost");
    for window in [1, 10, 100, 1_000] {
        print!("{window:7}");
        for lost in [0.0, 0.01, 0.1] {
            let mut world = World::new(20_000, lost);
            let (receiver, time) = world.deliver(&mut Sender::new(&text, window, 60_000));
            assert!(receiver.text == text);
            print!("{:8.1} s", time as f64 / 1e6);
        }
        println!();
    }
}
