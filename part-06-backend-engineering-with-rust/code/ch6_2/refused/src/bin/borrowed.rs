//! The task may live longer than the list that it looks at.

#[tokio::main]
async fn main() {
    let things = vec!["black umbrella"];
    tokio::spawn(async { println!("{} things", things.len()) });
}
