//! We stop at every single byte of an evening, open the house again, and look what is there.

use small::log::{Disk, Line, Morning, open};
use std::collections::BTreeMap;

/// Three people work at the same time. Everybody brings home things, and each time, two rows
/// belong together: the thing is gone, and the courier has it.
const EVENING: u32 = 30;

fn delivered(who: u32) -> u32 {
    1_000 + who
}

fn in_the_bag(who: u32) -> u32 {
    2_000 + who
}

/// What one evening does to the disk, one step after the other.
enum Step {
    Write(Line),
    Sync,
    Tell(u32),
}

/// Everybody writes two changes and the end of his transaction, and the three of them take turns.
fn evening(tell_first: bool) -> Vec<Step> {
    let mut steps = vec![];
    for first in (0..EVENING).step_by(3) {
        let three = first..first + 3;
        steps.extend(three.clone().map(|who| Step::Write(Line::Change(who, delivered(who), 7))));
        steps.extend(three.clone().map(|who| Step::Write(Line::Change(who, in_the_bag(who), 7))));
        for who in three {
            steps.push(Step::Write(Line::Commit(who)));
            let mut end = [Step::Sync, Step::Tell(who)];
            if tell_first {
                end.reverse();
            }
            steps.extend(end);
        }
    }
    steps
}

/// How often did somebody hear *it is done*, and it is not? How often is only a half there? And
/// how often is there something that nobody has ever written?
#[derive(Default)]
struct Harm {
    stops: usize,
    lost: usize,
    half: usize,
    strange: usize,
}

fn look(rows: &BTreeMap<u32, i64>, told: &[u32], harm: &mut Harm) {
    let has = |name: u32| rows.contains_key(&name);
    let both = |who: u32| has(delivered(who)) && has(in_the_bag(who));
    harm.stops += 1;
    harm.lost += usize::from(told.iter().any(|who| !both(*who)));
    harm.half += usize::from((0..EVENING).any(|who| has(delivered(who)) != has(in_the_bag(who))));
    harm.strange += usize::from(rows.values().any(|value| *value != 7));
}

fn try_everything(steps: &[Step], morning: Morning) -> Harm {
    let (mut disk, mut told, mut harm) = (Disk::default(), vec![], Harm::default());
    for step in steps {
        match step {
            Step::Write(line) => disk.write(&line.to_bytes()),
            Step::Sync => disk.sync(),
            Step::Tell(who) => told.push(*who),
        }
        for arrived in 0..=disk.floating() {
            for zeros in [false, true] {
                look(&open(&disk.after_a_cut(arrived, zeros), morning), &told, &mut harm);
            }
        }
    }
    harm
}

fn main() {
    println!("{:<48} {:>6} {:>10} {:>5} {:>8}", "", "stops", "told, lost", "half", "strange");
    for (what, tell_first, morning) in [
        ("first the disk, then the guest", false, Morning::Careful),
        ("first the guest, then the disk", true, Morning::Careful),
        ("takes changes without an end", false, Morning::TakesEverything),
        ("does not look at the checksums", false, Morning::Trusting),
    ] {
        let Harm { stops, lost, half, strange } = try_everything(&evening(tell_first), morning);
        println!("{what:<48} {stops:>6} {lost:>10} {half:>5} {strange:>8}");
    }
}
