//! How many bytes does a function, a closure and an object need?

struct Tariff {
    start: u64,
    per_km: u64,
}

impl Tariff {
    fn price(&self, km: u64) -> u64 {
        self.start + self.per_km * km
    }
}

fn fixed(km: u64) -> u64 {
    325 + 95 * km
}

fn main() {
    let (start, per_km) = (325, 95);
    let closure = move |km| start + per_km * km;
    let object = Tariff { start, per_km };
    let boxed: Box<dyn Fn(u64) -> u64> = Box::new(closure);

    assert!([fixed(5), closure(5), object.price(5), boxed(5)] == [800; 4]);
    println!("a function                     {:>2} bytes", size_of_val(&fixed));
    println!("a closure with two numbers     {:>2} bytes", size_of_val(&closure));
    println!("an object with two numbers     {:>2} bytes", size_of_val(&object));
    println!("a box with an unknown closure  {:>2} bytes", size_of_val(&boxed));
}
