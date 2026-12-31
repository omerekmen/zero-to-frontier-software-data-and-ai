//! Prints who may do what. The table comes out of the rules, so it cannot be wrong.

use accounts::Account;
use rights::{
    Counter, Dismiss, DropKey, Holder, Invite, NewKey, Proof, Role, SeeColleagues, SeeJournal,
    Visit, Visitor, Wish,
};
use std::time::{Duration, SystemTime};
use words::Guest;

const NOW: SystemTime = SystemTime::UNIX_EPOCH;

/// Somebody with this role, and with a proof of this kind that is fresh.
fn somebody(role: Role, proof: Proof) -> Visitor {
    let holder = match role {
        Role::Program => Holder::Program("harbour-desk".to_owned()),
        _ => Holder::Person(1),
    };
    let account = Account { guest: Guest(5), metres: 2_000 };
    let account = (role != Role::Courier).then_some(account);
    let courier = (role == Role::Courier).then(|| "Rui".to_owned());
    let until = NOW + Duration::from_hours(1);
    Visitor { holder, role, account, courier, proof, proved: NOW, until }
}

/// We try it with all kinds of proofs: a fresh one, and one of yesterday.
fn answer<W: Wish + Copy>(role: Role, wish: W) -> &'static str {
    let yes = |proof, now| somebody(role, proof).may(wish, now).is_ok();
    let yesterday = NOW + Duration::from_hours(24);
    if yes(Proof::Digits, yesterday) {
        "yes"
    } else if yes(Proof::Paper, NOW) {
        "key/paper"
    } else if yes(Proof::Key, NOW) {
        "key"
    } else {
        "-"
    }
}

fn row<W: Wish + Copy>(name: &str, wish: W) {
    print!("{name:40}");
    for role in Role::ALL {
        print!("{:>10}", answer(role, wish));
    }
    println!();
}

fn main() {
    print!("{:40}", "");
    for role in Role::ALL {
        print!("{:>10}", role.name());
    }
    println!();
    row("see what lies here, and have it brought", Counter);
    row("see an address, if Rui carries it", Visit { carried_by: Some("Rui") });
    row("see an address, if Inês carries it", Visit { carried_by: Some("Inês") });
    row("see the colleagues", SeeColleagues);
    row("invite somebody for the reception", Invite { role: Role::Reception });
    row("make somebody a courier", Invite { role: Role::Courier });
    row("dismiss somebody, one manager stays", Dismiss { managers_left: 1 });
    row("dismiss the last manager", Dismiss { managers_left: 0 });
    row("add the first key", NewKey { keys: 0, waited: false });
    row("add another key", NewKey { keys: 1, waited: false });
    row("add another key, after three days", NewKey { keys: 1, waited: true });
    row("take a key away", DropKey);
    row("read the journal", SeeJournal);
    println!("\nkey, key/paper: she has shown one of them within the last five minutes");
}
