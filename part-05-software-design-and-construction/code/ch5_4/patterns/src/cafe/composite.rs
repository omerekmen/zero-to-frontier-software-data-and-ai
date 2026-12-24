//! Composite. Free to change: one thing, or many things as if they were one.

enum Order {
    Dish(u32),
    Together(Vec<Order>),
}

impl Order {
    fn cents(&self) -> u32 {
        match self {
            Order::Dish(cents) => *cents,
            Order::Together(orders) => orders.iter().map(Order::cents).sum(),
        }
    }
}

pub fn show() -> Vec<String> {
    let ana = Order::Together(vec![Order::Dish(700), Order::Dish(250)]);
    let first = format!("ana: {:.2} euros", f64::from(ana.cents()) / 100.0);
    let table = Order::Together(vec![ana, Order::Dish(2150)]);
    vec![first, format!("the whole table: {:.2} euros", f64::from(table.cents()) / 100.0)]
}
