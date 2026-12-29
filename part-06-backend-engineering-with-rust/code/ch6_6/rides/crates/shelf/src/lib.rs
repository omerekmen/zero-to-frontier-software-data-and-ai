//! Everything that the house says to its database. No other crate knows SQL.
//!
//! While this crate is compiled, the database looks at every question that stands here. If there is
//! no database, the answers that it has given once are enough. They lie in the folder `.sqlx`.

use accounts::Account;
use sqlx::migrate::{MigrateError, Migrator};
use sqlx::postgres::{PgConnection, PgListener, PgPool, PgPoolOptions};
use sqlx::{Connection, query, query_as, query_scalar};
use std::time::Duration;
use tokio::time::sleep;
use words::{Cents, Guest, Ride, Thing};

pub use sqlx::Error as Fault;
pub use sqlx::types::time::Date;

/// All changes of our tables, one after the other. They travel inside of the program.
pub static TABLES: Migrator = sqlx::migrate!();

/// So many times, a change of our tables lets everybody else pass before it gives up.
const TRIES: u32 = 100;

/// Whoever has got no line after this time goes home, and comes back later.
pub const PATIENCE: Duration = Duration::from_millis(300);

/// The shelf, and a few lines to it that are always open.
#[derive(Debug, Clone)]
pub struct Shelf {
    lines: PgPool,
}

/// Something that lies on the shelf. This is one row, and nothing in it is a secret.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Lying {
    /// Its number.
    pub thing: i32,
    /// What is it?
    pub what: String,
    /// When did we find it?
    pub day: Date,
    /// If somebody wants to have it brought home: the price that we have promised.
    pub promised: Option<i32>,
}

/// Something that shall go home.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Delivery {
    /// The name at the bell.
    pub ring: String,
    /// The floor, if somebody has said it.
    pub floor: Option<i32>,
    /// What we have promised.
    pub cents: i32,
    /// Who brings it? As long as there is nothing here, somebody is still asking the couriers.
    pub courier: Option<String>,
}

/// A wish has arrived.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Asked {
    /// Was this the first one for this thing?
    pub first: bool,
    /// Who brings it? See [`Delivery::courier`].
    pub courier: Option<String>,
}

/// Which things does somebody want to see? The last word says what something is.
#[derive(Debug, Clone, Default)]
pub struct Wanted {
    /// Words such as `umbrella`. If there are none, he wants to see everything.
    pub last_words: Option<Vec<String>>,
    /// Everything *but* these?
    pub all_others: bool,
}

async fn change(line: &mut PgConnection) -> Result<(), MigrateError> {
    // The first file is the shelf of chapter 6.5. Clara and Oscar have built it by hand. If it is
    // there already, we only write down that this is done.
    let by_hand =
        "SELECT to_regclass('things') IS NOT NULL AND to_regclass('_sqlx_migrations') IS NULL";
    if query_scalar(by_hand).fetch_one(&mut *line).await? {
        TABLES.skip(&mut *line, Some(1)).await?;
    }
    TABLES.run(line).await
}

/// Somebody uses the table, and we did not want to wait any longer.
fn is_busy(no: &MigrateError) -> bool {
    let (MigrateError::Execute(why) | MigrateError::ExecuteMigration(why, _)) = no else {
        return false;
    };
    why.as_database_error().and_then(|why| why.code()).as_deref() == Some("55P03")
}

impl Shelf {
    /// Opens the box. The first line is opened at once, and all others when somebody needs them.
    ///
    /// # Errors
    /// If nobody is at home at this address.
    pub async fn open(address: &str, most: u32) -> Result<Self, Fault> {
        let lines = PgPoolOptions::new().max_connections(most).acquire_timeout(PATIENCE);
        Ok(Self { lines: lines.connect(address).await? })
    }

    /// For everybody who wants to ask something else.
    #[must_use]
    pub fn lines(&self) -> &PgPool {
        &self.lines
    }

    /// Changes the tables until they are as this program needs them. If two houses open at the same
    /// moment, one of them waits for the other.
    ///
    /// # Errors
    /// If somebody has changed a file that was used already, or if the database says no.
    pub async fn renew(&self) -> Result<(), MigrateError> {
        // A line of our own. Its settings must not get into the box.
        let mut line = PgConnection::connect_with(&self.lines.connect_options()).await?;
        // Whoever changes a table waits until nobody uses it, and all others wait behind him. So he
        // only waits for a moment, lets them pass, and tries it again.
        query("SET lock_timeout = '50ms'").execute(&mut line).await?;
        for _ in 1..TRIES {
            match change(&mut line).await {
                Err(no) if is_busy(&no) => sleep(Duration::from_millis(100)).await,
                done => return done,
            }
        }
        change(&mut line).await
    }

    /// Whose badge is this?
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn who(&self, badge: &str) -> Result<Option<Account>, Fault> {
        let row = query!("SELECT guest, metres FROM guests WHERE badge = $1", badge)
            .fetch_optional(&self.lines)
            .await?;
        Ok(row.map(|row| Account {
            guest: Guest(row.guest.cast_unsigned()),
            metres: row.metres.cast_unsigned(),
        }))
    }

    /// What this guest has left behind, one after the other. What is older than `since` has gone,
    /// unless somebody has asked for it.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn mine(
        &self,
        guest: Guest,
        after: Thing,
        since: Date,
        wanted: &Wanted,
        most: i64,
    ) -> Result<Vec<Lying>, Fault> {
        query_as!(
            Lying,
            r#"SELECT thing, what, things.day, cents AS "promised?"
             FROM rides
             JOIN things USING (ride)
             LEFT JOIN deliveries USING (thing)
             WHERE guest = $1 AND thing > $2
               AND (things.day > $3 OR deliveries.thing IS NOT NULL)
               AND ($4::text[] IS NULL OR (split_part(what, ' ', -1) = ANY ($4)) <> $5)
             ORDER BY thing
             LIMIT $6"#,
            guest.0.cast_signed(),
            after.0.cast_signed(),
            since,
            wanted.last_words.as_deref(),
            wanted.all_others,
            most,
        )
        .fetch_all(&self.lines)
        .await
    }

    /// One single thing. If it is not hers, there is nothing.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn one(
        &self,
        guest: Guest,
        thing: Thing,
        since: Date,
    ) -> Result<Option<Lying>, Fault> {
        query_as!(
            Lying,
            r#"SELECT thing, what, things.day, cents AS "promised?"
             FROM things
             JOIN rides USING (ride)
             LEFT JOIN deliveries USING (thing)
             WHERE thing = $1 AND guest = $2
               AND (things.day > $3 OR deliveries.thing IS NOT NULL)"#,
            thing.0.cast_signed(),
            guest.0.cast_signed(),
            since,
        )
        .fetch_optional(&self.lines)
        .await
    }

    /// Ana taps *bring it home*. The key decides who was first, no matter how many houses are open.
    /// Whoever comes later can still change the bell. One flight, and it brings back everything
    /// that we have to know: it is not hers, she is the first one, or somebody is on his way.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn bring(
        &self,
        guest: Guest,
        thing: Thing,
        (ring, floor): (&str, Option<i32>),
        Cents(cents): Cents,
        (today, since): (Date, Date),
    ) -> Result<Option<Asked>, Fault> {
        query_as!(
            Asked,
            r#"INSERT INTO deliveries (thing, day, ring, floor, cents)
               SELECT thing, $3, $4, $5, $6
               FROM things
               JOIN rides USING (ride)
               LEFT JOIN deliveries USING (thing)
               WHERE thing = $1 AND guest = $2
                 AND (things.day > $7 OR deliveries.thing IS NOT NULL)
               ON CONFLICT (thing) DO UPDATE SET ring = excluded.ring, floor = excluded.floor
               RETURNING old.thing IS NULL AS "first!", courier"#,
            thing.0.cast_signed(),
            guest.0.cast_signed(),
            today,
            ring,
            floor,
            cents.cast_signed(),
            since,
        )
        .fetch_optional(&self.lines)
        .await
    }

    /// Somebody is on his way. This also rings the bell in every house.
    ///
    /// # Errors
    /// If the database does not answer. Then nobody knows about it, and it has not happened.
    pub async fn on_its_way(&self, thing: Thing, courier: &str) -> Result<(), Fault> {
        query!(
            "UPDATE deliveries SET courier = $2 WHERE thing = $1
             RETURNING pg_notify('brought', thing::text)",
            thing.0.cast_signed(),
            courier,
        )
        .execute(&self.lines)
        .await?;
        Ok(())
    }

    /// No courier is free, so there is no wish any more. She can try it again.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn forget(&self, thing: Thing) -> Result<(), Fault> {
        query!(
            "DELETE FROM deliveries WHERE thing = $1 AND courier IS NULL
             RETURNING pg_notify('brought', thing::text)",
            thing.0.cast_signed(),
        )
        .execute(&self.lines)
        .await?;
        Ok(())
    }

    /// What has become of a wish?
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn delivery(&self, guest: Guest, thing: Thing) -> Result<Option<Delivery>, Fault> {
        query_as!(
            Delivery,
            "SELECT ring, floor, cents, courier
             FROM deliveries
             JOIN things USING (thing)
             JOIN rides USING (ride)
             WHERE thing = $1 AND guest = $2",
            thing.0.cast_signed(),
            guest.0.cast_signed(),
        )
        .fetch_optional(&self.lines)
        .await
    }

    /// What has become of all these wishes? One flight, no matter how many they are.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn deliveries(
        &self,
        guest: Guest,
        things: &[i32],
    ) -> Result<Vec<(i32, Delivery)>, Fault> {
        let rows = query!(
            "SELECT thing, ring, floor, cents, courier
             FROM deliveries
             JOIN things USING (thing)
             JOIN rides USING (ride)
             WHERE thing = ANY ($1) AND guest = $2",
            things,
            guest.0.cast_signed(),
        )
        .fetch_all(&self.lines)
        .await?;
        let delivery = |ring, floor, cents, courier| Delivery { ring, floor, cents, courier };
        Ok(rows
            .into_iter()
            .map(|row| (row.thing, delivery(row.ring, row.floor, row.cents, row.courier)))
            .collect())
    }

    /// The whole year of a guest: everything that he has left behind, and what has become of it.
    /// The rows are flat. If there is no wish, its four columns are empty, and we have to put this
    /// together again.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn whole_year(&self, guest: Guest) -> Result<Vec<(Lying, Option<Delivery>)>, Fault> {
        let rows = query!(
            r#"SELECT thing, what, things.day,
                      ring AS "ring?", floor, cents AS "cents?", courier
               FROM rides
               JOIN things USING (ride)
               LEFT JOIN deliveries USING (thing)
               WHERE guest = $1
               ORDER BY thing"#,
            guest.0.cast_signed(),
        )
        .fetch_all(&self.lines)
        .await?;
        let together = rows.into_iter().map(|row| {
            let lying =
                Lying { thing: row.thing, what: row.what, day: row.day, promised: row.cents };
            let wish = row.ring.zip(row.cents);
            let (floor, courier) = (row.floor, row.courier);
            (lying, wish.map(|(ring, cents)| Delivery { ring, floor, cents, courier }))
        });
        Ok(together.collect())
    }

    /// Somebody has found something. It gets the next number, and the bell rings in every house. It
    /// says for whom it rings, so everybody else can stay where he is. If nobody has booked this
    /// ride, nothing happens.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn find(&self, ride: Ride, what: &str, day: Date) -> Result<Option<Thing>, Fault> {
        let row = query!(
            r#"WITH next AS (
                   UPDATE numbers SET last = last + 1 FROM rides
                   WHERE numbers.what = 'thing' AND ride = $1
                   RETURNING last, ride, guest
               )
               INSERT INTO things (thing, ride, day, what)
               SELECT last, ride, $2, $3 FROM next
               RETURNING thing, (SELECT pg_notify('found', guest::text) FROM next) AS "bell: ()""#,
            ride.0.cast_signed(),
            day,
            what,
        )
        .fetch_optional(&self.lines)
        .await?;
        Ok(row.map(|row| Thing(row.thing.cast_unsigned())))
    }

    /// Everybody who can bring something home.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn couriers(&self) -> Result<Vec<String>, Fault> {
        query_scalar!("SELECT courier FROM couriers ORDER BY courier").fetch_all(&self.lines).await
    }

    /// A line on which we only listen, in every house. `found` rings with the number of a guest, and
    /// `brought` with the number of a thing.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn bells(&self) -> Result<PgListener, Fault> {
        let mut bells = PgListener::connect_with(&self.lines).await?;
        bells.listen_all(["found", "brought"]).await?;
        Ok(bells)
    }
}
