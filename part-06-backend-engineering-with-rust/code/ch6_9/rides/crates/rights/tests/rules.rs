//! There are only a few roles and proofs. So we do not try a few cases, but all of them.

use accounts::Account;
use rights::{
    Dismiss, DropKey, FRESH, Holder, Invite, NewKey, Proof, Refused, Role, Visit, Visitor, Wish,
};
use std::time::{Duration, SystemTime};
use words::Guest;

const NOW: SystemTime = SystemTime::UNIX_EPOCH;

fn somebody(role: Role, proof: Proof) -> Visitor {
    let holder = match role {
        Role::Program => Holder::Program("harbour-desk".to_owned()),
        _ => Holder::Person(1),
    };
    Visitor {
        holder,
        role,
        account: (role != Role::Courier).then_some(Account { guest: Guest(9), metres: 3_000 }),
        courier: (role == Role::Courier).then(|| "Rui".to_owned()),
        proof,
        proved: NOW,
        until: NOW + Duration::from_hours(1),
    }
}

/// Everybody who may do this, right after his proof.
fn who_may<W: Wish + Copy>(wish: W) -> Vec<(Role, Proof)> {
    let everybody = Role::ALL.into_iter().flat_map(|role| Proof::ALL.map(|proof| (role, proof)));
    everybody.filter(|&(role, proof)| somebody(role, proof).may(wish, NOW).is_ok()).collect()
}

#[test]
fn only_a_manager_with_a_key_invites_and_dismisses() {
    let only = [(Role::Manager, Proof::Key)];
    assert_eq!(who_may(Invite { role: Role::Reception }), only);
    assert_eq!(who_may(Dismiss { managers_left: 1 }), only);
    assert!(who_may(Dismiss { managers_left: 0 }).is_empty());
    for role in [Role::Guest, Role::Program, Role::Courier] {
        assert!(who_may(Invite { role }).is_empty(), "nobody can make a {}", role.name());
    }
}

#[test]
fn no_program_gets_a_key_and_no_word_does_either() {
    for (keys, waited) in [(0, false), (0, true), (1, false), (1, true)] {
        let may = who_may(NewKey { keys, waited });
        assert!(may.iter().all(|&(role, proof)| role != Role::Program && proof != Proof::Word));
        let digits = may.iter().any(|&(_, proof)| proof == Proof::Digits);
        assert_eq!(digits, keys == 0 || waited);
    }
    assert!(who_may(DropKey).iter().all(|&(_, proof)| proof >= Proof::Paper));
}

#[test]
fn a_visit_depends_on_the_delivery_and_not_on_the_role() {
    assert!(who_may(Visit { carried_by: None }).is_empty());
    assert!(who_may(Visit { carried_by: Some("Inês") }).is_empty());
    assert_eq!(who_may(Visit { carried_by: Some("Rui") }).len(), Proof::ALL.len());
}

#[test]
fn a_proof_gets_old() {
    let (teresa, wish) = (somebody(Role::Manager, Proof::Key), Invite { role: Role::Reception });
    assert!(teresa.may(wish, NOW + FRESH).is_ok());
    let late = teresa.may(wish, NOW + FRESH + Duration::from_secs(1));
    assert_eq!(late.map(|_| ()), Err(Refused::ShowYourKey));
    let the_clock_of_the_database_is_ahead = NOW - Duration::from_secs(2);
    assert!(teresa.may(wish, the_clock_of_the_database_is_ahead).is_ok());
}
