use cents::Cents;

fn main() {
    let wrong = Cents(250) + 2.75;
    println!("{wrong}");
}
