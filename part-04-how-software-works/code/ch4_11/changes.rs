// The compiler refuses this program, and this is its purpose.
use std::collections::HashMap;

fn main() {
    let mut table = HashMap::from([(4711, "umbrella"), (4718, "phone")]);
    for number in table.keys() {
        table.insert(number + 1, "a copy");
    }
}
