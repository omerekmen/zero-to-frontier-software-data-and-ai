//! Three styles, and one answer.

use crate::dice::Dice;
use crate::{fatma, oscar, paula};

/// The same random evening, written down by all three of them.
fn an_evening(dice: &mut Dice) -> (Vec<paula::Ride>, Vec<Box<dyn oscar::Ride>>, Vec<fatma::Ride>) {
    let mut three = (Vec::new(), Vec::new(), Vec::new());
    for _ in 0..dice.below(12) {
        let (km, airport, cancelled) =
            (1 + dice.below(30) as u32, dice.below(3) == 0, dice.below(4) == 0);
        three.0.push(paula::Ride { airport, km, cancelled });
        three.1.push(match (airport, cancelled) {
            (false, false) => Box::new(oscar::City { km }) as Box<dyn oscar::Ride>,
            (true, false) => Box::new(oscar::Airport { km }),
            (false, true) => Box::new(oscar::Cancelled(oscar::City { km })),
            (true, true) => Box::new(oscar::Cancelled(oscar::Airport { km })),
        });
        three.2.push(match (airport, cancelled) {
            (_, true) => fatma::Ride::Cancelled,
            (false, false) => fatma::Ride::City { km },
            (true, false) => fatma::Ride::Airport { km },
        });
    }
    three
}

#[test]
fn all_three_agree() {
    let mut dice = Dice(51);
    for _ in 0..2_000 {
        let (p, o, f) = an_evening(&mut dice);
        let right = paula::payout(&p);
        assert_eq!(oscar::payout(&o), right);
        assert_eq!(fatma::payout(&f), right);
    }
}

#[test]
fn an_empty_evening() {
    assert_eq!(paula::payout(&[]), 0);
    assert_eq!(oscar::payout(&[]), 0);
    assert_eq!(fatma::payout(&[]), 0);
}

#[test]
fn the_evening_of_ben() {
    let evening = [
        fatma::Ride::City { km: 5 },
        fatma::Ride::Airport { km: 12 },
        fatma::Ride::Cancelled,
        fatma::Ride::City { km: 3 },
        fatma::Ride::City { km: 7 },
        fatma::Ride::Airport { km: 14 },
    ];
    assert_eq!(fatma::payout(&evening), 6120);
}
