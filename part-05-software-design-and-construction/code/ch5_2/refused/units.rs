// The compiler refuses this program, and this is its purpose.
#[derive(PartialEq, PartialOrd)]
struct Seconds(u64);
#[derive(PartialEq, PartialOrd)]
struct Cents(u64);

const FREE_TIME: Seconds = Seconds(300);
const CANCELLATION_FEE: Cents = Cents(300);

fn fee(waited: Seconds) -> Cents {
    if waited > CANCELLATION_FEE { FREE_TIME } else { Cents(0) }
}

fn main() {
    println!("{}", fee(Seconds(480)).0);
}
