//! All wishes, each with its rule. Nothing else in the house decides who may do what.

use crate::{Answer, Proof, Role, Visitor, Wish};
/// To stand at the counter: to see what lies here for this account, and to have it brought home.
#[derive(Debug, Clone, Copy)]
pub struct Counter;

impl Wish for Counter {
    const NAME: &'static str = "counter";

    /// Whoever is here for an account may do both. If the hotel wants to have somebody who may only
    /// look, this has to become two wishes.
    fn rule(&self, who: &Visitor) -> Answer {
        match who.role {
            Role::Guest | Role::Reception | Role::Manager | Role::Program => Answer::Yes,
            Role::Courier => Answer::No,
        }
    }
}

/// To see the address of a delivery, with the name at the bell.
#[derive(Debug, Clone, Copy)]
pub struct Visit<'a> {
    /// Who carries it at the moment?
    pub carried_by: Option<&'a str>,
}

impl Wish for Visit<'_> {
    const NAME: &'static str = "visit";

    /// It does not matter who he is. It matters what he has to do with this delivery.
    fn rule(&self, who: &Visitor) -> Answer {
        match (&who.courier, self.carried_by) {
            (Some(me), Some(courier)) if me == courier => Answer::Yes,
            _ => Answer::No,
        }
    }
}

/// To see who else works for this account.
#[derive(Debug, Clone, Copy)]
pub struct SeeColleagues;

impl Wish for SeeColleagues {
    const NAME: &'static str = "see colleagues";

    fn rule(&self, who: &Visitor) -> Answer {
        match who.role {
            Role::Reception | Role::Manager => Answer::Yes,
            Role::Guest | Role::Program | Role::Courier => Answer::No,
        }
    }
}

/// To give somebody a role.
#[derive(Debug, Clone, Copy)]
pub struct Invite {
    /// Which one?
    pub role: Role,
}

impl Wish for Invite {
    const NAME: &'static str = "invite";

    fn rule(&self, who: &Visitor) -> Answer {
        match (who.role, self.role) {
            (Role::Manager, Role::Reception | Role::Manager) => Answer::WithAFresh(Proof::Key),
            _ => Answer::No, // nobody can make a guest, a program or a courier out of somebody
        }
    }
}

/// To take the role away again.
#[derive(Debug, Clone, Copy)]
pub struct Dismiss {
    /// So many managers would stay.
    pub managers_left: i64,
}

impl Wish for Dismiss {
    const NAME: &'static str = "dismiss";

    fn rule(&self, who: &Visitor) -> Answer {
        match who.role {
            // If the last one goes, nobody can invite anybody any more.
            Role::Manager if self.managers_left > 0 => Answer::WithAFresh(Proof::Key),
            _ => Answer::No,
        }
    }
}

/// To add a key to one's own account.
#[derive(Debug, Clone, Copy)]
pub struct NewKey {
    /// So many she has already.
    pub keys: usize,
    /// She has lost all of them, and has gone the long way. See [`Wait`].
    pub waited: bool,
}

impl Wish for NewKey {
    const NAME: &'static str = "new key";

    /// The first key comes with the digits of a message, because there is nothing better yet. From
    /// then on, only a key opens the door for another key, or the paper from a better day. Otherwise,
    /// whoever has taken over her number for one hour would have a key for ever.
    fn rule(&self, who: &Visitor) -> Answer {
        match who.role {
            Role::Program => Answer::No,
            _ if who.proof < Proof::Digits => Answer::No,
            _ if self.keys == 0 || self.waited => Answer::Yes,
            _ => Answer::WithAFresh(Proof::Paper),
        }
    }
}

/// To take a key away, because the phone lies in the river. Whoever may add one may also do this.
#[derive(Debug, Clone, Copy)]
pub struct DropKey;

impl Wish for DropKey {
    const NAME: &'static str = "drop key";

    fn rule(&self, who: &Visitor) -> Answer {
        match who.role {
            Role::Program => Answer::No,
            _ => Answer::WithAFresh(Proof::Paper),
        }
    }
}

/// The long way, for somebody who has lost everything: she asks for a new key, and waits for three
/// days. In this time, we tell it to everybody who could be the right one.
#[derive(Debug, Clone, Copy)]
pub struct Wait;

impl Wish for Wait {
    const NAME: &'static str = "wait";

    fn rule(&self, who: &Visitor) -> Answer {
        match who.role {
            Role::Program => Answer::No,
            _ if who.proof < Proof::Digits => Answer::No,
            _ => Answer::Yes,
        }
    }
}

/// To read what has happened at the door of this account.
#[derive(Debug, Clone, Copy)]
pub struct SeeJournal;

impl Wish for SeeJournal {
    const NAME: &'static str = "see journal";

    fn rule(&self, who: &Visitor) -> Answer {
        match who.role {
            Role::Guest | Role::Manager => Answer::Yes,
            Role::Reception | Role::Program | Role::Courier => Answer::No,
        }
    }
}

/// To go home, here or everywhere.
#[derive(Debug, Clone, Copy)]
pub struct Leave;

impl Wish for Leave {
    const NAME: &'static str = "leave";

    /// Nobody has to prove anything for that. Whoever has lost her phone is in a hurry.
    fn rule(&self, _: &Visitor) -> Answer {
        Answer::Yes
    }
}
