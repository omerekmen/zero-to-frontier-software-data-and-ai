//! warp: a path is a filter, and filters can be put together.

use warp::Filter;

#[tokio::main]
async fn main() {
    let hello = warp::path::end().map(|| small::HELLO);
    let thing = warp::path!("things" / u32).map(|number| warp::reply::json(&small::thing(number)));
    let heavy = warp::path!("heavy").map(small::count);
    warp::serve(hello.or(thing).or(heavy)).run(([127, 0, 0, 1], small::port())).await;
}
