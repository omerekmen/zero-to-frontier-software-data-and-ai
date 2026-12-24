// The compiler refuses this program, and this is its purpose.

mod taxi {
    pub struct Meter {
        cents: u32,
    }

    impl Meter {
        pub fn new() -> Meter {
            Meter { cents: 325 }
        }

        pub fn drive(&mut self, km: u32) {
            self.cents += 95 * km;
        }

        pub fn read(&self) -> u32 {
            self.cents
        }
    }
}

fn main() {
    let mut meter = taxi::Meter::new();
    meter.drive(3);
    println!("{}", meter.read());
    meter.cents = 0;
}
