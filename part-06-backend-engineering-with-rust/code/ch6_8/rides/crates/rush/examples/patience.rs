//! Redis is gone. How long does a guest wait until somebody notices it?

use board::Board;
use redis::aio::{ConnectionManager, ConnectionManagerConfig};
use redis::{Client, cmd};
use std::error::Error;
use std::time::{Duration, Instant};

const NOBODY: &str = "redis+unix:///there/is/nothing";

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    println!(
        "{:44}{:>14}{:>14}",
        "milliseconds until we go to the shelf", "first guest", "second guest"
    );
    let line = ConnectionManager::new_lazy_with_config(
        Client::open(NOBODY)?,
        ConnectionManagerConfig::new(),
    )?;
    let mut waits = vec![];
    for _ in 0..2 {
        let begin = Instant::now();
        let note = cmd("GET").arg("hotel").query_async::<Option<String>>(&mut line.clone()).await;
        assert!(note.is_err());
        waits.push(begin.elapsed().as_secs_f64() * 1e3);
    }
    println!("{:44}{:>14.0}{:>14.0}", "the crate, as it comes out of its box", waits[0], waits[1]);

    let board = Board::at(NOBODY)?;
    let mut waits = vec![];
    for _ in 0..2 {
        let begin = Instant::now();
        let ask = async || Ok::<_, &str>("148".to_owned());
        assert_eq!(board.exactly("hotel", Duration::from_mins(1), ask).await?, "148");
        waits.push(begin.elapsed().as_secs_f64() * 1e3);
    }
    println!("{:44}{:>14.0}{:>14.2}", "our board, with a patience of its own", waits[0], waits[1]);
    Ok(())
}
