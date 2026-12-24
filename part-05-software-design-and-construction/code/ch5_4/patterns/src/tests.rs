use crate::maps::{Counting, Map, Remembering, miles_ahead};
use crate::order::Order;
use crate::ride::{Button, State, press, typed};
use crate::{boxes, cafe};

#[test]
fn both_languages_play_the_same_scenes() {
    assert_eq!(cafe::all(), include_str!("../../cafe.out"));
}

#[test]
fn a_ride_goes_its_way() {
    let ride = [
        Button::Accept { driver: "ben".into() },
        Button::Start,
        Button::Finish { km: 5 },
        Button::Pay,
    ]
    .into_iter()
    .try_fold(State::New, press);
    assert_eq!(ride, Ok(State::Paid { cents: 800 }));
}

#[test]
fn nobody_cancels_a_ride_that_is_driving() {
    let driving = State::Driving { driver: "ben".into() };
    assert_eq!(press(driving.clone(), Button::Cancel), Err(driving));
}

#[test]
fn the_compiler_knows_the_order() {
    let paid = typed::Ride::new("ana").start().finish(5).pay();
    assert_eq!(paid, "ana has paid 8.00 euros");
}

#[test]
fn an_order_is_built_step_by_step() {
    let order = Order::new("museum", "airport").seats(3).child_seat().note("two bags");
    assert_eq!(order.text(), "museum to airport, 3 seats, with a child seat (two bags)");
}

#[test]
fn a_box_asks_only_once() {
    let inside = Counting::new(miles_ahead::Client);
    let outside = Counting::new(Remembering::new(&inside));
    let km: Vec<u32> = (0..3).map(|_| outside.km("museum", "airport")).collect();
    assert_eq!(km, [7, 7, 7]);
    assert_eq!((outside.questions.get(), inside.questions.get()), (3, 1));
}

#[test]
fn eight_boxes_add_eight_cents() {
    use boxes::{Plus, Price, boxed};
    assert_eq!(Plus(Plus(boxes::City)).price(5), 802);
    assert_eq!(boxed(8).price(5), 808);
}
