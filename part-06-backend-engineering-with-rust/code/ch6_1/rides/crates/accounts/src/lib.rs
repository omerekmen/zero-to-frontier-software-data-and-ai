//! Who is asking? Every phone shows a badge with its letter.
//!
//! This is only the beginning. Chapter 6.9 makes it safe.

use std::collections::HashMap;
use words::Guest;

/// What Rides knows about somebody.
#[derive(Debug, Clone, Copy)]
pub struct Account {
    /// The number of the guest.
    pub guest: Guest,
    /// How far is it from our office to the house of the guest?
    pub metres: u32,
}

/// Everybody who has a badge.
#[derive(Debug, Default)]
pub struct Accounts {
    badges: HashMap<String, Account>,
}

impl Accounts {
    /// Gives a badge to somebody.
    pub fn add(&mut self, badge: &str, account: Account) {
        self.badges.insert(badge.to_owned(), account);
    }

    /// Whose badge is this?
    #[must_use]
    pub fn who(&self, badge: &str) -> Option<Account> {
        self.badges.get(badge).copied()
    }
}

#[cfg(test)]
mod tests {
    use super::{Account, Accounts};
    use words::Guest;

    #[test]
    fn a_strange_badge_is_nobody() {
        let mut accounts = Accounts::default();
        let ana = Account {
            guest: Guest(1),
            metres: 2_000,
        };
        accounts.add("ana-17", ana);
        assert_eq!(accounts.who("ana-17").map(|a| a.guest), Some(Guest(1)));
        assert!(accounts.who("ana-18").is_none());
    }
}
