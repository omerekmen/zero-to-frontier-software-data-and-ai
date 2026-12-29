//! How often does each library fly, for the same question? The tower counts it.

use diesel_async::AsyncPgConnection;
use diesel_async::pooled_connection::deadpool::Pool;
use diesel_async::pooled_connection::{
    AsyncDieselConnectionManager, ManagerConfig, RecyclingMethod,
};
use orms::{HOTEL, diesel_way, postgres_way, seaorm_way, sqlx_way};
use sea_orm::{ConnectOptions, Database};
use sqlx::postgres::PgPoolOptions;
use std::error::Error;
use std::path::PathBuf;
use std::time::Duration;
use std::{env, io};
use tokio::time::sleep;
use tokio_postgres::NoTls;
use tower::Tower;

const ANA: &str = "ana-17";
const ROUNDS: u64 = 10;

/// Asks some times, and prints what one time costs. In the first round, a line learns its question.
macro_rules! count {
    ($tower:ident, $name:literal, $ask:expr) => {{
        let _ = $ask;
        sleep(Duration::from_millis(50)).await;
        let _ = $tower.count();
        for _ in 0..ROUNDS {
            let _ = $ask;
            sleep(Duration::from_millis(5)).await; // the line goes back into its box
        }
        let count = $tower.count();
        let [flights, there, back] = [count.flights, count.there, count.back].map(|n| n / ROUNDS);
        println!("{:<52}{flights:>8}{there:>8}{back:>8}", $name);
    }};
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let folder = env::var("SHELF").map(PathBuf::from);
    let folder = folder.map_err(|_| io::Error::other("please start this with shelf.py"))?;
    let tower = Tower::open(&folder, Duration::ZERO)?;
    let address = format!("postgres://rides@127.0.0.1:{}/postgres", tower.port());

    println!("{:<52}{:>8}{:>8}{:>8}", "how far is it to Ana's door?", "flights", "there", "back");
    let (line, talk) = tokio_postgres::connect(&address, NoTls).await?;
    tokio::spawn(talk);
    count!(tower, "tokio-postgres, one line", postgres_way::metres(&line, ANA).await?);
    count!(tower, "tokio-postgres, with the type of the value", {
        postgres_way::metres_at_once(&line, ANA).await?
    });
    let sqlx = PgPoolOptions::new().max_connections(1).connect(&address).await?;
    count!(tower, "sqlx, from the box", sqlx_way::metres(&sqlx, ANA).await?);
    let trusting = PgPoolOptions::new().max_connections(1).test_before_acquire(false);
    let trusting = trusting.connect(&address).await?;
    count!(tower, "sqlx, and nobody asks whether the line is alive", {
        sqlx_way::metres(&trusting, ANA).await?
    });
    let mut options = ConnectOptions::new(&address);
    options.max_connections(1).sqlx_logging(false);
    let sea = Database::connect(options).await?;
    count!(tower, "SeaORM", seaorm_way::metres(&sea, ANA).await?);
    let manager = AsyncDieselConnectionManager::<AsyncPgConnection>::new(&address);
    let diesel = Pool::builder(manager).max_size(1).build()?;
    count!(tower, "diesel-async, from a box of deadpool", {
        diesel_way::metres(&mut *diesel.get().await?, ANA).await?
    });
    let mut config = ManagerConfig::default();
    config.recycling_method = RecyclingMethod::Fast;
    let fast = AsyncDieselConnectionManager::<AsyncPgConnection>::new_with_config(&address, config);
    let fast = Pool::builder(fast).max_size(1).build()?;
    count!(tower, "diesel-async, and nobody asks whether it is alive", {
        diesel_way::metres(&mut *fast.get().await?, ANA).await?
    });

    println!("\nthe hotel moves, in a transaction");
    count!(tower, "sqlx", sqlx_way::moves(&sqlx, HOTEL, 3_000).await?);
    count!(tower, "diesel-async", {
        diesel_way::moves(&mut *diesel.get().await?, HOTEL, 3_000).await?
    });
    count!(tower, "SeaORM: first look, then change", {
        seaorm_way::moves(&sea, HOTEL, 3_000).await?
    });

    println!("\nthe year of the hotel: 148 things");
    count!(tower, "sqlx, one after the other", sqlx_way::year(&sqlx, HOTEL).await?);
    count!(tower, "diesel-async, one after the other", {
        diesel_way::year(&mut *diesel.get().await?, HOTEL).await?
    });
    count!(tower, "SeaORM, one after the other", seaorm_way::year(&sea, HOTEL).await?);
    count!(tower, "sqlx, together", sqlx_way::better_year(&sqlx, HOTEL).await?);
    count!(tower, "diesel-async, together", {
        diesel_way::better_year(&mut *diesel.get().await?, HOTEL).await?
    });
    count!(tower, "SeaORM, together", seaorm_way::better_year(&sea, HOTEL).await?);
    count!(tower, "SeaORM, with the loader", seaorm_way::loaded_year(&sea, HOTEL).await?);
    Ok(())
}
