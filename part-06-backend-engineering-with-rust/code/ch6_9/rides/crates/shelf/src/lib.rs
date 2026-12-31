//! The shelf of chapter 6.8. One question has moved to somebody else: whose badge is this? Now the
//! porter knows it. The office, the counter and both doors do not notice anything.

pub use old::{Asked, Date, Delivery, Fault, Lying, Wanted};

use accounts::Account;
use porter::Porter;
use rights::Counter;
use sqlx::postgres::PgListener;
use std::sync::Arc;
use std::time::SystemTime;
use words::{Cents, Guest, Ride, Thing};

/// The shelf, and the porter in front of it.
#[derive(Debug, Clone)]
pub struct Shelf {
    old: old::Shelf,
    porter: Arc<Porter>,
}

impl Shelf {
    /// From now on, nobody comes to this shelf who has not been at the porter.
    #[must_use]
    pub const fn new(old: old::Shelf, porter: Arc<Porter>) -> Self {
        Self { old, porter }
    }

    /// Whose badge is this? And may he stand at the counter at all? A courier has a good badge, but
    /// not for this door. Whoever hears no hears nothing else.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn who(&self, badge: &str) -> Result<Option<Account>, Fault> {
        let visitor = self.porter.who(badge).await?;
        let allowed = visitor.as_ref().and_then(|who| who.may(Counter, SystemTime::now()).ok());
        Ok(allowed.and_then(|allowed| allowed.who().account))
    }
}

/// Everything else stays as it was.
impl Shelf {
    /// See [`old::Shelf::mine`].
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
        self.old.mine(guest, after, since, wanted, most).await
    }

    /// See [`old::Shelf::one`].
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn one(
        &self,
        guest: Guest,
        thing: Thing,
        since: Date,
    ) -> Result<Option<Lying>, Fault> {
        self.old.one(guest, thing, since).await
    }

    /// See [`old::Shelf::bring`].
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn bring(
        &self,
        guest: Guest,
        thing: Thing,
        ring: (&str, Option<i32>),
        cents: Cents,
        days: (Date, Date),
    ) -> Result<Option<Asked>, Fault> {
        self.old.bring(guest, thing, ring, cents, days).await
    }

    /// See [`old::Shelf::on_its_way`].
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn on_its_way(&self, thing: Thing, courier: &str) -> Result<(), Fault> {
        self.old.on_its_way(thing, courier).await
    }

    /// See [`old::Shelf::forget`].
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn forget(&self, thing: Thing) -> Result<(), Fault> {
        self.old.forget(thing).await
    }

    /// See [`old::Shelf::delivery`].
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn delivery(&self, guest: Guest, thing: Thing) -> Result<Option<Delivery>, Fault> {
        self.old.delivery(guest, thing).await
    }

    /// See [`old::Shelf::find`].
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn find(&self, ride: Ride, what: &str, day: Date) -> Result<Option<Thing>, Fault> {
        self.old.find(ride, what, day).await
    }

    /// See [`old::Shelf::couriers`].
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn couriers(&self) -> Result<Vec<String>, Fault> {
        self.old.couriers().await
    }

    /// See [`old::Shelf::bells`].
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn bells(&self) -> Result<PgListener, Fault> {
        self.old.bells().await
    }

    /// See [`old::Shelf::has_changed`].
    pub fn has_changed(&self, guest: Option<u32>) {
        self.old.has_changed(guest);
    }

    /// See [`old::Shelf::sleep`].
    pub fn sleep(&self) {
        self.old.sleep();
    }

    /// See [`old::Shelf::wake_up`].
    pub fn wake_up(&self) {
        self.old.wake_up();
    }
}
