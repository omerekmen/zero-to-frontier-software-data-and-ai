//! The end of a ride. The bank is a trait, so a test can bring its own.

pub trait Bank {
    fn charge(&mut self, card: &str, cents: u32);
}

/// Works out the price, and takes the money.
pub fn finish(bank: &mut impl Bank, card: &str, km: u32) -> u32 {
    let cents = 325 + 95 * km;
    bank.charge(card, cents);
    cents
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Takes no money, but writes down who had to pay.
    #[derive(Default)]
    struct ToyBank(Vec<(String, u32)>);

    impl Bank for ToyBank {
        fn charge(&mut self, card: &str, cents: u32) {
            self.0.push((card.to_owned(), cents));
        }
    }

    #[test]
    fn whoever_has_ordered_pays() {
        let mut bank = ToyBank::default();
        assert_eq!(finish(&mut bank, "card of ana", 7), 990);
        assert_eq!(bank.0, [("card of ana".to_owned(), 990)]);
    }
}
