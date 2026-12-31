//! Who may do what? Here is no database, no network and no clock, so we can try out everything.
//!
//! There are three ideas in this crate. Whoever has no rule gets a no. The answer is not a `true`
//! that somebody could forget to look at: it is a value, [`Allowed`], and only [`Visitor::may`] can
//! make one. And whoever does something dangerous asks for this value, and not for the visitor.

mod wishes;

pub use wishes::{
    Counter, Dismiss, DropKey, Invite, Leave, NewKey, SeeColleagues, SeeJournal, Visit, Wait,
};

use accounts::Account;
use std::time::{Duration, SystemTime};

/// After this time, a proof is no longer fresh.
pub const FRESH: Duration = Duration::from_mins(5);

/// Who is it?
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum Holder {
    /// A person, by her number.
    Person(i32),
    /// A program of a hotel, by its name.
    Program(String),
}

/// What is he for this account?
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Role {
    /// It is her own account.
    Guest,
    /// She works for a hotel.
    Reception,
    /// She also says who works there.
    Manager,
    /// A program that works for a hotel.
    Program,
    /// He drives for us. He has no account, but he has a name.
    Courier,
}

impl Role {
    /// All of them.
    pub const ALL: [Self; 5] =
        [Self::Guest, Self::Reception, Self::Manager, Self::Program, Self::Courier];

    /// As it stands in our table.
    #[must_use]
    pub const fn name(self) -> &'static str {
        match self {
            Self::Guest => "guest",
            Self::Reception => "reception",
            Self::Manager => "manager",
            Self::Program => "program",
            Self::Courier => "courier",
        }
    }

    /// The other way round. A word that we do not know is no role.
    #[must_use]
    pub fn read(name: &str) -> Option<Self> {
        Self::ALL.into_iter().find(|role| role.name() == name)
    }
}

/// How do we know it? The later ones are the stronger ones.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Proof {
    /// He knew a word. This is all that we had until chapter 6.8.
    Word,
    /// She has read the digits that we have sent to her phone.
    Digits,
    /// She has a sheet of paper with spare codes, from a better day.
    Paper,
    /// A key has signed our question, and nobody else has this key.
    Key,
}

impl Proof {
    /// All of them.
    pub const ALL: [Self; 4] = [Self::Word, Self::Digits, Self::Paper, Self::Key];

    /// As it stands in our table.
    #[must_use]
    pub const fn name(self) -> &'static str {
        match self {
            Self::Word => "word",
            Self::Digits => "digits",
            Self::Paper => "paper",
            Self::Key => "key",
        }
    }

    /// The other way round.
    #[must_use]
    pub fn read(name: &str) -> Option<Self> {
        Self::ALL.into_iter().find(|proof| proof.name() == name)
    }
}

/// Somebody who stands inside, and all that we have found out about him at the door.
#[derive(Debug, Clone)]
pub struct Visitor {
    /// Who is it?
    pub holder: Holder,
    /// What is he here?
    pub role: Role,
    /// For which account? A courier has none.
    pub account: Option<Account>,
    /// The name of a courier.
    pub courier: Option<String>,
    /// How do we know it?
    pub proof: Proof,
    /// And since when?
    pub proved: SystemTime,
    /// Until then, his badge is good.
    pub until: SystemTime,
}

/// The answer of a rule.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Answer {
    /// Go ahead.
    Yes,
    /// Yes, but this is dangerous. So prove it once more, right now, and at least in this way.
    WithAFresh(Proof),
    /// No.
    No,
}

/// Something that somebody wants to do. Whoever invents a new wish has to write down its rule, or it
/// does not compile.
pub trait Wish {
    /// For the journal.
    const NAME: &'static str;
    /// May this visitor do it?
    fn rule(&self, who: &Visitor) -> Answer;
}

/// Why he may not.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Refused {
    /// This is not for you.
    NotForYou,
    /// It could be for you. Show us your key once more.
    ShowYourKey,
}

/// This visitor may do this. There is no other way to get such a value: nobody outside of this crate
/// can write it down.
///
/// ```compile_fail,E0451
/// use rights::{Allowed, Leave, Visitor};
///
/// fn a_little_shorter(who: &Visitor) -> Allowed<'_, Leave> {
///     Allowed { who, wish: Leave } // field `who` of struct `Allowed` is private
/// }
/// ```
#[derive(Debug, Clone, Copy)]
pub struct Allowed<'a, W> {
    who: &'a Visitor,
    wish: W,
}

impl<W> Allowed<'_, W> {
    /// Who does it?
    #[must_use]
    pub const fn who(&self) -> &Visitor {
        self.who
    }

    /// And what?
    #[must_use]
    pub const fn wish(&self) -> &W {
        &self.wish
    }
}

impl Visitor {
    /// May he do it, now?
    ///
    /// # Errors
    /// See [`Refused`].
    pub fn may<W: Wish>(&self, wish: W, now: SystemTime) -> Result<Allowed<'_, W>, Refused> {
        // The clock of the database may be a second ahead of ours. Then the proof is brand new.
        let fresh = now.duration_since(self.proved).unwrap_or_default() <= FRESH;
        match wish.rule(self) {
            Answer::No => Err(Refused::NotForYou),
            Answer::WithAFresh(least) if self.proof < least || !fresh => Err(Refused::ShowYourKey),
            Answer::Yes | Answer::WithAFresh(_) => Ok(Allowed { who: self, wish }),
        }
    }
}
