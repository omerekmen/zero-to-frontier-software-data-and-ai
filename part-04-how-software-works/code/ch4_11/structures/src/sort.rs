//! Four old ways to sort, to compare them with those of the standard library.

use crate::dice::Dice;

/// Takes one after the other, and puts it into its place among those before it.
pub fn insertion<T: Ord>(items: &mut [T]) {
    for end in 1..items.len() {
        let mut place = end;
        while place > 0 && items[place] < items[place - 1] {
            items.swap(place, place - 1);
            place -= 1;
        }
    }
}

/// Sorts both halves, and then merges them.
pub fn merge<T: Ord + Copy>(items: &mut [T]) {
    let mut room = items.to_vec();
    merge_with(items, &mut room);
}

fn merge_with<T: Ord + Copy>(items: &mut [T], room: &mut [T]) {
    if items.len() < 2 {
        return;
    }
    let middle = items.len() / 2;
    merge_with(&mut items[..middle], &mut room[..middle]);
    merge_with(&mut items[middle..], &mut room[middle..]);
    room.copy_from_slice(items);
    let (mut left, mut right) = room.split_at(middle);
    for place in items {
        // If both are equal, the left one goes first. This keeps the old order.
        let side = if left.is_empty() || !right.is_empty() && right[0] < left[0] {
            &mut right
        } else {
            &mut left
        };
        *place = side[0];
        *side = &side[1..];
    }
}

/// Chooses one item. The smaller ones go to the left, the larger ones to the right.
pub fn quick<T: Ord + Copy>(items: &mut [T]) {
    quick_with(items, &mut Dice(4));
}

/// Never compares two numbers. It only counts how often each of them occurs.
pub fn counting(numbers: &mut [u16]) {
    let mut counts = vec![0; 1 << 16];
    for number in &*numbers {
        counts[usize::from(*number)] += 1;
    }
    let mut rest = numbers;
    for (number, count) in (0..=u16::MAX).zip(counts) {
        let (equal, others) = rest.split_at_mut(count);
        equal.fill(number);
        rest = others;
    }
}

fn quick_with<T: Ord + Copy>(mut items: &mut [T], dice: &mut Dice) {
    while items.len() > 16 {
        let chosen = items[dice.below(items.len())];
        let (mut left, mut place, mut right) = (0, 0, items.len());
        while place < right {
            if items[place] < chosen {
                items.swap(left, place);
                left += 1;
                place += 1;
            } else if chosen < items[place] {
                right -= 1;
                items.swap(place, right);
            } else {
                place += 1; // equal ones stay in the middle, and are finished
            }
        }
        let (small, rest) = items.split_at_mut(left);
        let large = &mut rest[right - left..];
        // First the shorter part. So the stack stays low, even with bad luck.
        let (short, long) = if small.len() < large.len() { (small, large) } else { (large, small) };
        quick_with(short, dice);
        items = long;
    }
    insertion(items);
}
