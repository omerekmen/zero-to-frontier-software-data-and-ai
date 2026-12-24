//! What the office does. It knows no files, no databases and no telephones.

use crate::needs::{Post, Ride, Shelf};

const TAX_PERCENT: u64 = 6;

/// How much of a price is tax, rounded to the next cent?
pub fn tax_in(price: u64) -> u64 {
    let whole = 100 + TAX_PERCENT;
    price - (price * 100 + whole / 2) / whole
}

fn euros(cents: u64) -> String {
    format!("{}.{:02}", cents / 100, cents % 100)
}

pub fn finish<S: Shelf, P: Post>(
    ride: Ride,
    shelf: &mut S,
    post: &mut P,
) -> Result<(), S::Problem> {
    let text =
        format!("Your ride: {} euros, {} of it tax.", euros(ride.price), euros(tax_in(ride.price)));
    post.send(&ride.guest, &text);
    shelf.add(ride)
}

pub fn tax_due<S: Shelf, P: Post>(shelf: &S, post: &mut P) -> Result<(), S::Problem> {
    let total = shelf.rides()?.iter().map(|ride| ride.price).sum();
    post.send("tax@state.test", &format!("Tax of this month: {} euros.", euros(tax_in(total))));
    Ok(())
}
