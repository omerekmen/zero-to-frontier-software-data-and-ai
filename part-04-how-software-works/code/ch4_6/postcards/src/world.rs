//! A network inside of the program. Its time is only a number, so nobody has to wait, and the
//! same seed always gives the same bad luck.

use crate::cards::{Receiver, Sender, Time};
use std::cmp::Reverse;
use std::collections::BinaryHeap;

/// Small, quick, and good enough for a game (`SplitMix64`).
pub struct Dice(pub u64);

impl Dice {
    pub fn number(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        z ^ (z >> 31)
    }

    pub fn happens(&mut self, chance: f64) -> bool {
        (self.number() >> 11) as f64 / (1_u64 << 53) as f64 <= chance && chance > 0.0
    }
}

pub struct World {
    pub way: Time,      // from one end to the other
    pub detour: Time,   // some packets need up to so much longer, and get overtaken
    pub one_card: Time, // so long the wire is busy with a card
    pub lost: f64,
    pub doubled: f64,
    pub dice: Dice,
    pub cards_sent: usize,
}

#[derive(PartialEq, Eq, PartialOrd, Ord)]
enum Arrival {
    Card(usize, Vec<u8>),
    Receipt(usize),
}

impl World {
    /// 100 Mbit per second, and `way` microseconds from one end to the other.
    pub fn new(way: Time, lost: f64) -> Self {
        let dice = Dice(46);
        Self { way, detour: 0, one_card: 120, lost, doubled: 0.0, dice, cards_sent: 0 }
    }

    /// Carries a whole text from one end to the other. Returns the text and the time.
    pub fn deliver(&mut self, sender: &mut Sender) -> (Receiver, Time) {
        let mut receiver = Receiver::default();
        let mut under_way = BinaryHeap::new();
        let (mut now, mut wire_is_free) = (0, 0);
        while !sender.done() {
            while now >= wire_is_free
                && let Some((number, content)) = sender.card(now)
            {
                self.cards_sent += 1;
                wire_is_free = now + self.one_card;
                for time in self.fate(wire_is_free) {
                    let card = Arrival::Card(number, content.to_vec());
                    under_way.push(Reverse((time, card)));
                }
            }
            // Nothing happens before the next arrival, the next alarm, or a free wire.
            let arrival = under_way.peek().map(|Reverse((time, _))| *time);
            let alarm = sender.alarm().map(|time| time.max(wire_is_free));
            let free = (now < wire_is_free).then_some(wire_is_free);
            now = [arrival, alarm, free].into_iter().flatten().min().unwrap();
            while let Some(Reverse((time, _))) = under_way.peek()
                && *time <= now
            {
                match under_way.pop().unwrap().0.1 {
                    Arrival::Receipt(number) => sender.receipt(number),
                    Arrival::Card(number, content) => {
                        receiver.take(number, &content);
                        for time in self.fate(now) {
                            under_way.push(Reverse((time, Arrival::Receipt(number))));
                        }
                    }
                }
            }
        }
        (receiver, now)
    }

    /// When does a packet arrive that leaves now? Perhaps never, and perhaps twice.
    fn fate(&mut self, now: Time) -> Vec<Time> {
        let copies = if self.dice.happens(self.lost) {
            0
        } else {
            1 + usize::from(self.dice.happens(self.doubled))
        };
        let detour = self.detour + 1;
        (0..copies).map(|_| now + self.way + self.dice.number() % detour).collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::cards::CARD;

    #[test]
    fn a_text_survives_a_thousand_bad_worlds() {
        for seed in 0..1_000 {
            let mut dice = Dice(seed);
            let size = dice.number() as usize % (30 * CARD);
            let text: Vec<u8> = (0..size).map(|_| dice.number() as u8).collect();
            let window = 1 + dice.number() as usize % 20;
            let mut world = World {
                way: 20_000,
                detour: 50_000, // more than the way itself, so that many get overtaken
                one_card: 120,
                lost: 0.3,
                doubled: 0.2,
                dice,
                cards_sent: 0,
            };
            let (receiver, _) = world.deliver(&mut Sender::new(&text, window, 100_000));
            assert!(receiver.text == text, "world {seed} has damaged the text");
        }
    }
}
