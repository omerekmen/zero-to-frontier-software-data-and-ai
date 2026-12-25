//! Everything that is technology: a door, a shelf and a bank.

pub mod console;

use std::collections::BTreeMap;

use model::money::Money;
use office::{
    No,
    needs::{Bank, Boxes, Refused, Shelf},
};

/// A shelf in the memory.
#[derive(Default)]
pub struct MemoryShelf {
    pub kept: Boxes,
}

impl Shelf for MemoryShelf {
    fn work<T>(&mut self, job: impl FnOnce(&mut Boxes) -> Result<T, No>) -> Result<T, No> {
        let mut copy = self.kept.clone();
        let answer = job(&mut copy)?; // with an error, we leave here, and the copy is forgotten
        self.kept = copy;
        Ok(answer)
    }
}

/// A bank for tests. It takes no money, but it writes down who has paid.
#[derive(Default)]
pub struct PaperBank {
    pub without_money: Vec<String>,
    pub paid: BTreeMap<u32, (String, Money)>,
}

impl Bank for PaperBank {
    fn charge(&mut self, bill: u32, guest: &str, amount: Money) -> Result<(), Refused> {
        if self.without_money.iter().any(|poor| poor == guest) {
            return Err(Refused);
        }
        self.paid
            .entry(bill)
            .or_insert_with(|| (guest.to_owned(), amount));
        Ok(())
    }
}
