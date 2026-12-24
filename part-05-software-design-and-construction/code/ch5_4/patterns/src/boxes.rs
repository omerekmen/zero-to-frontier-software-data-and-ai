//! Boxes around a price. Every box asks the one inside, and adds a cent.

pub trait Price {
    fn price(&self, km: u64) -> u64;
}

pub struct City;

impl Price for City {
    fn price(&self, km: u64) -> u64 {
        325 + 95 * km
    }
}

/// The compiler knows what is inside, and can see through the box.
pub struct Plus<P>(pub P);

impl<P: Price> Price for Plus<P> {
    fn price(&self, km: u64) -> u64 {
        self.0.price(km) + 1
    }
}

/// The compiler does not know what is inside. The program asks while it runs.
pub struct DynPlus(pub Box<dyn Price>);

impl Price for DynPlus {
    fn price(&self, km: u64) -> u64 {
        self.0.price(km) + 1
    }
}

/// So many boxes, chosen while the program runs.
pub fn boxed(boxes: usize) -> Box<dyn Price> {
    let mut price: Box<dyn Price> = Box::new(City);
    for _ in 0..boxes {
        price = Box::new(DynPlus(price));
    }
    price
}
