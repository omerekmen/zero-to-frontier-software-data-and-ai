use std::thread;

fn main() {
    let mut answered = 0;
    thread::scope(|all| {
        all.spawn(|| answered += 1);
        all.spawn(|| answered += 1);
    });
    println!("{answered}");
}
