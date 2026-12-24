//! The cashier reaches into the pocket. The compiler holds his hand.

mod guest {
    pub struct Guest {
        cents: u64, // private: nobody outside of this module may look
    }

    impl Guest {
        pub fn new(cents: u64) -> Self {
            Guest { cents }
        }
        pub fn pay(&mut self, price: u64) -> bool {
            let enough = self.cents >= price;
            if enough {
                self.cents -= price;
            }
            enough
        }
    }
}

fn main() {
    let mut ana = guest::Guest::new(1000);
    ana.pay(990);
    ana.cents -= 990;
}
