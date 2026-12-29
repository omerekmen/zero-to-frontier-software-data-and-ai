//! Nobody has written `await`, so nothing happens.

#![deny(unused_must_use)]

async fn tell_the_courier() {
    println!("please bring thing 3 to guest 1");
}

#[tokio::main]
async fn main() {
    tell_the_courier();
}
