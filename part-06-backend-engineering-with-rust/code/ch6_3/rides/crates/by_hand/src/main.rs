//! The first door. Every sign is read by hand.

mod server;

use std::io;
use std::sync::Arc;

#[tokio::main]
async fn main() -> io::Result<()> {
    let (desk, door) = desk::open()?;
    desk::welcome(&desk, door, |phone, closing| {
        server::one_phone(Arc::clone(&desk), phone, closing)
    })
    .await;
    Ok(())
}
