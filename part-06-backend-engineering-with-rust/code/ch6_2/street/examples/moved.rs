//! A note with a finger that points at one of its own words. What happens if it is carried away?
//!
//!     cargo run --release --example moved

use std::hint::black_box;
use std::ptr;

/// A sleeping task looks like this inside, if it holds a text and also a piece of this text.
struct Note {
    words: [u8; 14],
    finger: *const u8,
}

impl Note {
    /// The finger points at the place where this word stands now.
    fn point_at(&mut self, place: usize) {
        self.finger = &raw const self.words[place];
    }

    fn is_right(&self, place: usize) -> bool {
        ptr::eq(self.finger, &raw const self.words[place])
    }
}

fn main() {
    let mut note = Note { words: *b"black umbrella", finger: ptr::null() };
    note.point_at(6);
    println!("on my table, it points at the umbrella: {}", note.is_right(6));

    let carried = black_box(Box::new(note)); // a move: the bytes are copied to another place
    println!("in the cupboard, it still does:         {}", carried.is_right(6));

    let mut pinned = Box::pin(Note { words: *b"black umbrella", finger: ptr::null() });
    pinned.point_at(6);
    let carried = black_box(pinned); // only the key moves, and the note stays where it is
    println!("carried in a cupboard, with the key:    {}", carried.is_right(6));
}
