use std::rc::Rc;

fn main() {
    let shared = Rc::new(vec![1, 2, 3]);
    let handle = std::thread::spawn(move || shared.len());
    println!("{}", handle.join().unwrap());
}
