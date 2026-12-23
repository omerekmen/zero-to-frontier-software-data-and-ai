//! How often does a card leave when nothing gets lost? For exercise 10.

use postcards::cards::Sender;
use postcards::world::World;

fn main() {
    for way in [20_000, 100_000] {
        let mut sender = Sender::new(&[7; 1_000_000], 100, 60_000);
        let mut world = World::new(way, 0.0);
        world.deliver(&mut sender);
        let times = world.cards_sent as f64 / sender.number_of_cards() as f64;
        println!("{} ms there and back: every card is sent {times:.2} times", way / 500);
    }
}
