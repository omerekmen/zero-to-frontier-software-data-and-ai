//! Plays small scenes in every order that is possible, and asks each time: could this also have
//! happened if everybody had come one after the other? The scenes stand in `orders.txt`.

use small::versions::{Level, Step, Store, Transaction, Why};
use std::collections::{BTreeMap, BTreeSet};

const LEVELS: [Level; 3] = [Level::ReadCommitted, Level::RepeatableRead, Level::Serializable];

type Values = BTreeMap<char, i64>;

/// Something like `x+30`, `y-10` or `x+y`.
fn sum(text: &str, values: &Values) -> i64 {
    let text = text.replace('-', "+-");
    let part = |part: &str| {
        let (sign, word) = part.strip_prefix('-').map_or((1, part), |word| (-1, word));
        let value = word.parse().unwrap_or_else(|_| values[&word.chars().next().unwrap_or('?')]);
        sign * value
    };
    text.split('+').filter(|part| !part.is_empty()).map(part).sum()
}

struct Person {
    name: String,
    acts: Vec<String>,
    says: Vec<String>,
}

struct Scene {
    name: String,
    boxes: Vec<(u32, i64)>,
    people: Vec<Person>,
}

fn scenes(text: &str) -> Vec<Scene> {
    let lines: Vec<&str> = text.lines().filter(|line| !line.starts_with('#')).collect();
    let blocks = lines.split(|line| line.is_empty()).filter(|block| !block.is_empty());
    let scene = |block: &[&str]| {
        let boxes = block[1].split_whitespace().filter_map(|word| {
            let (name, value) = word.split_once('=')?;
            Some((name.parse().ok()?, value.parse().ok()?))
        });
        let people = block[2..].iter().filter_map(|line| {
            let (name, acts) = line.trim().split_once(": ")?;
            let mut acts: Vec<String> = acts.split(" | ").map(str::to_owned).collect();
            let says = acts.pop_if(|act| act.starts_with("say "));
            let says =
                says.iter().flat_map(|act| act.split_whitespace().skip(1).map(str::to_owned));
            let says = says.collect();
            Some(Person { name: name.to_owned(), acts, says })
        });
        Scene { name: block[0].to_owned(), boxes: boxes.collect(), people: people.collect() }
    };
    blocks.map(scene).collect()
}

/// Somebody in the middle of his transaction.
struct Playing {
    me: Transaction,
    next: usize,
    values: Values,
    waits_for: Option<Transaction>,
    end: Option<Result<(), Why>>,
}

/// One act, for example `x=count 10 19` or `put 11 1 if x<2`.
fn act(store: &mut Store, me: Transaction, text: &str, values: &mut Values) -> Result<Step, Why> {
    let (text, only_if) = text.split_once(" if ").unwrap_or((text, ""));
    let more = |sides: (&str, &str)| sum(sides.0, values) > sum(sides.1, values);
    let turned = only_if.split_once('<').map(|(left, right)| (right, left));
    if only_if.split_once('>').or(turned).is_some_and(|sides| !more(sides)) {
        return Ok(Step::Done);
    }
    let words: Vec<&str> = text.split_whitespace().collect();
    let first = sum(words[1], values) as u32;
    let last = words.get(2).map_or(i64::from(first), |word| sum(word, values));
    match words[0] {
        "write" => return store.change(me, first, |_| last),
        "add" => return store.change(me, first, |old| old + last),
        "put" => return store.put(me, first, last),
        _ => {}
    }
    let seen = store.look(me, first..=last as u32)?;
    let (into, what) = words[0].split_once('=').unwrap_or(("x", words[0]));
    let value =
        if what == "count" { seen.len() as i64 } else { seen.iter().map(|row| row.1).sum() };
    values.extend(into.chars().next().map(|into| (into, value)));
    Ok(Step::Done)
}

/// What came out in the end: the boxes, and what everybody has said.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]
struct End {
    boxes: Vec<(u32, i64)>,
    said: Vec<Vec<i64>>,
}

struct Played {
    end: End,
    waited: BTreeSet<usize>,
    again: Vec<(usize, Why)>,
}

fn play(scene: &Scene, level: Level, order: &[usize]) -> Played {
    let mut store = Store::default();
    let start = store.begin(level);
    for (name, value) in &scene.boxes {
        store.put(start, *name, *value).expect("the first one");
    }
    store.commit(start).expect("nobody else is here");
    let begin = |store: &mut Store| Playing {
        me: store.begin(level),
        next: 0,
        values: Values::new(),
        waits_for: None,
        end: None,
    };
    let mut people: Vec<Playing> = scene.people.iter().map(|_| begin(&mut store)).collect();
    let (mut waited, mut again) = (BTreeSet::new(), vec![]);

    let turn = |store: &mut Store, who: usize, person: &mut Playing| {
        let acts = &scene.people[who].acts;
        let done = match acts.get(person.next) {
            Some(text) => act(store, person.me, text, &mut person.values),
            None => store.commit(person.me).map(|()| Step::Done),
        };
        person.waits_for = None;
        match done {
            Ok(Step::WaitFor(other)) => person.waits_for = Some(other),
            Ok(Step::Done) if person.next == acts.len() => person.end = Some(Ok(())),
            Ok(Step::Done) => person.next += 1,
            Err(why) => person.end = Some(Err(why)),
        }
    };

    // Whoever has to wait misses his turns. He does them in the end.
    let rest = (0..scene.people.len()).cycle().take(1_000);
    for who in order.iter().copied().chain(rest) {
        if people[who].end.is_none() && people[who].waits_for.is_none() {
            turn(&mut store, who, &mut people[who]);
            waited.extend(people[who].waits_for.map(|_| who));
        }
        // Has somebody finished, and does somebody wait for him?
        while let Some(who) = (0..people.len()).find(|who| {
            let other = people[*who].waits_for;
            other.is_some_and(|other| people.iter().any(|one| one.me == other && one.end.is_some()))
        }) {
            turn(&mut store, who, &mut people[who]);
        }
        for (who, person) in people.iter().enumerate() {
            if let Some(Err(why)) = person.end
                && again.iter().all(|(other, _)| *other != who)
            {
                again.push((who, why));
            }
        }
    }
    // Whoever was refused begins again, when all others have gone.
    for (who, _) in &again {
        people[*who] = begin(&mut store);
        while people[*who].end.is_none() {
            turn(&mut store, *who, &mut people[*who]);
        }
    }
    let last = store.begin(Level::ReadCommitted);
    let boxes = store.look(last, 0..=u32::MAX).expect("looking is always allowed");
    let said = scene.people.iter().zip(&people);
    let said = said.map(|(one, person)| one.says.iter().map(|text| sum(text, &person.values)));
    Played { end: End { boxes, said: said.map(Iterator::collect).collect() }, waited, again }
}

/// Every order in which the steps can follow each other. Nobody can overtake himself.
fn orders(left: &mut [usize], so_far: &mut Vec<usize>, all: &mut Vec<Vec<usize>>) {
    if left.iter().all(|n| *n == 0) {
        all.push(so_far.clone());
    }
    for who in 0..left.len() {
        if left[who] > 0 {
            left[who] -= 1;
            so_far.push(who);
            orders(left, so_far, all);
            so_far.pop();
            left[who] += 1;
        }
    }
}

/// Everybody comes one after the other. Then nobody can get in the way of anybody.
fn one_after_the_other(scene: &Scene) -> BTreeSet<End> {
    let mut all = vec![];
    orders(&mut vec![1; scene.people.len()], &mut vec![], &mut all);
    let whole = |who: usize| vec![who; scene.people[who].acts.len() + 1];
    all.iter()
        .map(|order| order.iter().flat_map(|who| whole(*who)).collect::<Vec<_>>())
        .map(|order| play(scene, Level::ReadCommitted, &order).end)
        .collect()
}

fn show(scene: &Scene, order: &[usize], played: &Played, right: bool) -> String {
    let letter = |who: &usize| scene.people[*who].name.chars().next().unwrap_or('?');
    let order: String = order.iter().map(letter).collect();
    let boxes: Vec<String> =
        played.end.boxes.iter().map(|(name, value)| format!("{name}={value}")).collect();
    let mut line = format!("{order} {}", boxes.join(" "));
    for (who, said) in played.end.said.iter().enumerate() {
        if !said.is_empty() {
            let said: Vec<String> = said.iter().map(ToString::to_string).collect();
            line += &format!(", {} says {}", scene.people[who].name, said.join(" "));
        }
    }
    for who in &played.waited {
        line += &format!(", {} waits", scene.people[*who].name);
    }
    for (who, why) in &played.again {
        line += &format!(", {} again: {why:?}", scene.people[*who].name);
    }
    line + if right { "" } else { ", WRONG" }
}

fn main() {
    let mut arguments = std::env::args().skip(1);
    let file = arguments.next().unwrap_or_else(|| "../orders.txt".into());
    let every = arguments.next().is_some();
    let text = std::fs::read_to_string(file).expect("the scenes");
    println!("{:<44} {:>6}   ReadCommitted  RepeatableRead  Serializable", "", "orders");
    println!("{:<44} {:>6}  {}", "", "", "  wrong  again".repeat(3));
    for scene in scenes(&text) {
        let right = one_after_the_other(&scene);
        let mut all = vec![];
        let mut steps: Vec<usize> = scene.people.iter().map(|one| one.acts.len() + 1).collect();
        orders(&mut steps, &mut vec![], &mut all);
        let (mut counts, mut lines) = (String::new(), vec![]);
        for level in LEVELS {
            let (mut wrong, mut again) = (0, 0);
            for order in &all {
                let played = play(&scene, level, order);
                let is_right = right.contains(&played.end);
                wrong += usize::from(!is_right);
                again += usize::from(!played.again.is_empty());
                lines.push(format!("{level:?} {}", show(&scene, order, &played, is_right)));
            }
            counts += &format!(" {wrong:>6} {again:>6}");
        }
        println!("{:<44} {:>6}  {counts}", scene.name, all.len());
        if every {
            println!("{}", lines.join("\n"));
        }
    }
}
