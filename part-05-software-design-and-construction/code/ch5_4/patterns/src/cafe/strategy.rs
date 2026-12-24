//! Strategy. Free to change: how something is worked out.

type Eaten = [(&'static str, u32)];

fn equal_parts(eaten: &Eaten) -> Vec<u32> {
    let all: u32 = eaten.iter().map(|(_, cents)| cents).sum();
    vec![all / eaten.len() as u32; eaten.len()]
}

fn each_his_own(eaten: &Eaten) -> Vec<u32> {
    eaten.iter().map(|(_, cents)| *cents).collect()
}

fn bill(eaten: &Eaten, split: impl Fn(&Eaten) -> Vec<u32>) -> String {
    let share =
        |((name, _), cents): (&(&str, u32), u32)| format!("{name} {:.2}", f64::from(cents) / 100.0);
    eaten.iter().zip(split(eaten)).map(share).collect::<Vec<_>>().join(", ")
}

pub fn show() -> Vec<String> {
    let eaten = [("ana", 400), ("ben", 1800)];
    vec![
        format!("in equal parts: {}", bill(&eaten, equal_parts)),
        format!("each his own: {}", bill(&eaten, each_his_own)),
    ]
}
