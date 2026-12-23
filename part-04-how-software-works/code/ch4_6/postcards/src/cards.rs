//! The two ends. They know nothing of sockets and clocks: somebody tells them what has arrived
//! and what time it is, and asks them what to send.

use std::collections::BTreeMap;

/// Microseconds since the beginning.
pub type Time = u64;

/// With all headers, a card with so many bytes fits into a packet of 1,500 bytes.
pub const CARD: usize = 1_400;

/// Sends a text as numbered cards, and repeats a card until somebody confirms it.
pub struct Sender {
    cards: Vec<Vec<u8>>,
    next: usize,                       // the first card that was never sent
    on_the_way: BTreeMap<usize, Time>, // cards without a receipt, and when they left
    window: usize,                     // so far it may run ahead of the oldest of them
    patience: Time,                    // so long it waits for a receipt
}

impl Sender {
    pub fn new(text: &[u8], window: usize, patience: Time) -> Self {
        let cards = text.chunks(CARD).map(<[u8]>::to_vec).collect();
        Self { cards, next: 0, on_the_way: BTreeMap::new(), window, patience }
    }

    /// The card that should leave now, if there is one.
    pub fn card(&mut self, now: Time) -> Option<(usize, &[u8])> {
        let late = |(_, left): &(&usize, &Time)| **left + self.patience <= now;
        let oldest = self.on_the_way.keys().next().copied().unwrap_or(self.next);
        let number = if let Some((&number, _)) = self.on_the_way.iter().find(late) {
            number // no receipt has come, so send it again
        } else if self.next < self.cards.len() && self.next < oldest + self.window {
            self.next += 1;
            self.next - 1
        } else {
            return None;
        };
        self.on_the_way.insert(number, now);
        Some((number, &self.cards[number]))
    }

    /// Somebody has confirmed a card.
    pub fn receipt(&mut self, number: usize) {
        self.on_the_way.remove(&number);
    }

    pub fn done(&self) -> bool {
        self.next == self.cards.len() && self.on_the_way.is_empty()
    }

    /// If nothing arrives until then, ask for a card again.
    pub fn alarm(&self) -> Option<Time> {
        self.on_the_way.values().min().map(|left| left + self.patience)
    }

    pub fn number_of_cards(&self) -> usize {
        self.cards.len()
    }
}

/// Puts the cards in order, and keeps the ones that come too early.
#[derive(Default)]
pub struct Receiver {
    pub text: Vec<u8>,
    pub next: usize,                 // the first card that is missing
    early: BTreeMap<usize, Vec<u8>>, // cards that have overtaken it
}

impl Receiver {
    /// Takes a card, in any order, and even twice. Send a receipt for each one:
    /// if it comes twice, the first receipt was probably lost.
    pub fn take(&mut self, number: usize, content: &[u8]) {
        if number >= self.next {
            self.early.insert(number, content.to_vec());
        }
        while let Some(content) = self.early.remove(&self.next) {
            self.text.extend(content);
            self.next += 1;
        }
    }

    pub fn waiting(&self) -> usize {
        self.early.len()
    }
}

/// On the wire, a card begins with its own number and the number of all cards.
pub fn write(number: usize, all: usize, content: &[u8]) -> Vec<u8> {
    let mut packet = Vec::with_capacity(8 + content.len());
    packet.extend(u32::try_from(number).unwrap().to_be_bytes());
    packet.extend(u32::try_from(all).unwrap().to_be_bytes());
    packet.extend(content);
    packet
}

/// Whatever comes from the network can be nonsense. Then the answer is `None`.
pub fn read(packet: &[u8]) -> Option<(usize, usize, &[u8])> {
    let (number, rest) = packet.split_first_chunk::<4>()?;
    let (all, content) = rest.split_first_chunk::<4>()?;
    let (number, all) = (u32::from_be_bytes(*number), u32::from_be_bytes(*all));
    (number < all).then_some((number as usize, all as usize, content))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cards_in_the_wrong_order_and_twice() {
        let mut receiver = Receiver::default();
        for (number, content) in [(2, "C"), (0, "A"), (2, "C"), (0, "A"), (1, "B")] {
            receiver.take(number, content.as_bytes());
        }
        assert_eq!((receiver.text.as_slice(), receiver.waiting()), (&b"ABC"[..], 0));
    }

    #[test]
    fn never_runs_ahead_of_a_lost_card_by_more_than_the_window() {
        let mut sender = Sender::new(&[0; 100 * CARD], 10, 1_000);
        while let Some((number, _)) = sender.card(0) {
            if number > 0 {
                sender.receipt(number); // only the first one gets lost
            }
        }
        assert_eq!(sender.next, 10);
        assert_eq!(sender.card(1_000).map(|(number, _)| number), Some(0));
    }

    #[test]
    fn nonsense_from_the_network_does_no_harm() {
        assert_eq!(read(&[]), None);
        assert_eq!(read(&[1, 2, 3, 4, 5]), None);
        assert_eq!(read(&write(7, 7, b"there is no card 7 of 7")), None);
        assert_eq!(read(&write(6, 7, b"the last one")), Some((6, 7, &b"the last one"[..])));
    }
}
