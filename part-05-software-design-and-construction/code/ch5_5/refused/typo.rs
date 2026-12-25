// A stand-in with a typing mistake. This program is not meant to compile.

trait Bank {
    fn charge(&mut self, card: &str, cents: u32);
}

struct ToyBank;

impl Bank for ToyBank {
    fn chrage(&mut self, card: &str, cents: u32) {
        println!("{card} pays {cents}");
    }
}

fn main() {
    ToyBank.charge("card of ana", 990);
}
