//! There is a second Rui, and in our tables, the name of a courier is his key. So he needs a number.
//!
//! The tables have to change, and our program, too. But no one can change both of them in the same
//! moment. While a new program opens, the old one is still open, too. So there are four programs and
//! four states of the tables, and somebody has to know which of them get along with each other.

use sqlx::migrate::{MigrateError, Migrator};
use sqlx::{Error, PgConnection, query, query_scalar};

/// The four states of the tables. Each file leads from one to the next.
pub static STAIRS: Migrator = sqlx::migrate!();

/// A thousand rows at a time. In between, everybody else gets his turn.
const PIECE: i64 = 1_000;

/// Our program, four times. Each one is a little newer than the one before.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Program {
    /// Knows only names. This one is open today.
    A,
    /// Writes both, and still reads the name.
    B,
    /// Writes both, and already reads the number.
    C,
    /// Knows only numbers.
    D,
}

impl Program {
    /// All of them.
    pub const ALL: [Self; 4] = [Self::A, Self::B, Self::C, Self::D];

    /// Rui is on his way with this thing.
    ///
    /// # Errors
    /// If the tables are not as this program believes.
    pub async fn write(self, line: &mut PgConnection, thing: i32) -> Result<(), Error> {
        let sql = match self {
            Self::A => "INSERT INTO deliveries (thing, courier) VALUES ($1, 'Rui')",
            Self::B | Self::C => {
                "INSERT INTO deliveries (thing, courier, carrier)
                 SELECT $1, courier, number FROM couriers WHERE courier = 'Rui'"
            }
            Self::D => {
                "INSERT INTO deliveries (thing, carrier)
                 SELECT $1, number FROM couriers WHERE courier = 'Rui'"
            }
        };
        query(sql).bind(thing).execute(line).await?;
        Ok(())
    }

    /// Who brings it?
    ///
    /// # Errors
    /// If the tables are not as this program believes.
    pub async fn read(self, line: &mut PgConnection, thing: i32) -> Result<Option<String>, Error> {
        let sql = match self {
            Self::A | Self::B => "SELECT courier FROM deliveries WHERE thing = $1",
            Self::C | Self::D => {
                "SELECT couriers.courier FROM deliveries
                 LEFT JOIN couriers ON number = carrier WHERE thing = $1"
            }
        };
        query_scalar(sql).bind(thing).fetch_one(line).await
    }
}

/// Leads the tables into this state, from 1 to 4.
///
/// # Errors
/// If the database says no.
pub async fn lead(line: &mut PgConnection, state: i64) -> Result<(), MigrateError> {
    if state == 3 {
        fill(line).await?;
    }
    STAIRS.run_to(state, line).await
}

/// All old rows get the number of their courier, until none is left. Perhaps somebody changes a row
/// while we are waiting for it. So the question asks once more in the end whether it is still empty.
async fn fill(line: &mut PgConnection) -> Result<(), Error> {
    let left = "SELECT EXISTS (
                    SELECT FROM deliveries WHERE courier IS NOT NULL AND carrier IS NULL
                )";
    let piece = "WITH piece AS (
                     SELECT thing, number FROM deliveries JOIN couriers USING (courier)
                     WHERE carrier IS NULL ORDER BY thing LIMIT $1
                 )
                 UPDATE deliveries SET carrier = number FROM piece
                 WHERE deliveries.thing = piece.thing AND deliveries.carrier IS NULL";
    while query_scalar(left).fetch_one(&mut *line).await? {
        query(piece).bind(PIECE).execute(&mut *line).await?;
    }
    Ok(())
}
