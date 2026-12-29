//! A hundred guests listen to our news. Ten times, somebody finds something, and it belongs to none
//! of them. How often does our house fly for this?
//!
//! It depends on what the bell carries.

use flights::{folder, shelf_at};
use line::Place;
use shelf::{Date, Shelf, Wanted};
use std::sync::Arc;
use std::time::Duration;
use tokio::sync::broadcast;
use tokio::time::sleep;
use tower::Tower;
use words::{Guest, Ride, Thing};

const LISTENERS: u32 = 100;
const FINDS: u64 = 10;

/// Waits for the bell, and then looks whether there is something for him. Does he know for whom it
/// has rung?
async fn listen(shelf: Arc<Shelf>, me: Guest, mut bell: broadcast::Receiver<u32>, knows: bool) {
    let (nothing, since) = (Wanted::default(), Date::from_ordinal_date(2026, 1).expect("a day"));
    while let Ok(guest) = bell.recv().await {
        if !knows || guest == me.0 {
            let after = Thing(1_000_000_000);
            shelf.mine(me, after, since, &nothing, 20).await.expect("an answer");
        }
    }
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let tower = Tower::open(&folder()?, Duration::ZERO)?;
    let shelf = Arc::new(shelf_at(&Place::Port(tower.port()), 10).await?);
    shelf.renew().await?;
    let today = Date::from_ordinal_date(2026, 365)?;
    println!("one find, and {LISTENERS} guests are listening:");
    for (name, knows) in [("the bell says: something is here", false), ("... and for whom", true)] {
        let bell = broadcast::Sender::new(1_024);
        for guest in 0..LISTENERS {
            tokio::spawn(listen(Arc::clone(&shelf), Guest(100 + guest), bell.subscribe(), knows));
        }
        let mut bells = shelf.bells().await?;
        let mut flights = 0;
        for round in 0..=FINDS {
            let _ = tower.count();
            shelf.find(Ride(1), "pink hat", today).await?;
            let guest = bells.recv().await?.payload().parse()?;
            let _ = bell.send(guest);
            sleep(Duration::from_millis(300)).await;
            flights += if round == 0 { 0 } else { tower.count().flights };
        }
        println!("{name:36}{:4} flights", flights / FINDS);
    }
    Ok(())
}
