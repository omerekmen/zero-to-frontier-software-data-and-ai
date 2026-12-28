# cents

Money for Rides, as a whole number of cents. The reasons are in [decision 2](../decisions/0002-we-count-money-in-cents.md).

```rust
use cents::Cents;

let rides = [Cents(410), Cents(310), Cents(310)];
let total: Cents = rides.into_iter().sum();
assert_eq!(total.to_string(), "10.30 EUR");
```
