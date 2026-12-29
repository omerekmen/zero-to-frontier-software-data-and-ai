//! A whole evening: a real server, real letters, and people who go away in the middle.

#![allow(clippy::unwrap_used)]

use city::{Bank, Couriers};
use rides::office::{No, Office};
use rides::server::serve;
use std::fs;
use std::net::SocketAddr;
use std::path::PathBuf;
use std::sync::Arc;
use std::time::Duration;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};
use tokio::sync::oneshot;
use tokio::time::{Instant, sleep, timeout};
use words::{Day, Thing};

const ANA: &str = "ana-17";
const JOAO: &str = "joao-04";
const UMBRELLA: Thing = Thing(3);
const TAP: &str = "POST /things/3/bring";

fn ms(ms: u64) -> Duration {
    Duration::from_millis(ms)
}

/// Ana was in ride 7, and João in ride 8.
fn folder(name: &str) -> PathBuf {
    let folder = std::env::temp_dir().join(format!("async-{}-{name}", std::process::id()));
    let _ = fs::remove_dir_all(&folder);
    fs::create_dir_all(&folder).unwrap();
    fs::write(folder.join("accounts.txt"), "ana-17 1 2000\njoao-04 2 500\n").unwrap();
    fs::write(folder.join("trips.txt"), "7 1\n8 2\n").unwrap();
    let day = "found 3 7 10 black umbrella\nfound 4 8 11 a \"red\" wallet\n";
    fs::write(folder.join("day.log"), day).unwrap();
    folder
}

/// A house with its neighbours. Whoever drops the stick tells the server to stop.
struct House {
    folder: PathBuf,
    address: SocketAddr,
    stick: Option<oneshot::Sender<()>>,
    server: tokio::task::JoinHandle<()>,
}

async fn house(name: &str, bank: u64, free: usize) -> House {
    let folder = folder(name);
    let (bank, couriers) = (Bank::new(ms(bank)), Couriers::new(ms(9), free));
    let office = Office::open(&folder, Day(12), bank, couriers).unwrap();
    let door = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let address = door.local_addr().unwrap();
    let (stick, told) = oneshot::channel::<()>();
    let stop = async {
        let _ = told.await;
    };
    let server = tokio::spawn(serve(Arc::new(office), door, stop));
    House { folder, address, stick: Some(stick), server }
}

impl House {
    /// The status and the body, for one line of a letter and one badge.
    async fn say(&self, line: &str, badge: &str) -> (u16, String) {
        say(self.address, line, badge).await
    }

    fn day(&self) -> String {
        fs::read_to_string(self.folder.join("day.log")).unwrap()
    }
}

async fn say(address: SocketAddr, line: &str, badge: &str) -> (u16, String) {
    let mut phone = TcpStream::connect(address).await.unwrap();
    let letter = format!("{line} HTTP/1.1\r\nauthorization: Bearer {badge}\r\n\r\n");
    phone.write_all(letter.as_bytes()).await.unwrap();
    let mut answer = String::new();
    phone.read_to_string(&mut answer).await.unwrap();
    let status = answer.split(' ').nth(1).unwrap().parse().unwrap();
    (status, answer.split_once("\r\n\r\n").unwrap().1.to_owned())
}

#[tokio::test]
async fn everybody_sees_only_his_own_things() {
    let rides = house("own", 25, 1).await;
    let umbrella = r#"[{"thing":3,"what":"black umbrella","home":"7.20 euros"}]"#;
    assert_eq!(rides.say("GET /things", ANA).await, (200, umbrella.into()));
    let wallet = r#"[{"thing":4,"what":"a \"red\" wallet","home":"5.55 euros"}]"#;
    assert_eq!(rides.say("GET /things", JOAO).await, (200, wallet.into()));
    assert_eq!(rides.say("GET /things", "ana-18").await.0, 401);
    let nothing = rides.say("POST /things/99/bring", ANA).await;
    assert_eq!(nothing.0, 404);
    assert_eq!(rides.say("POST /things/4/bring", ANA).await, nothing);
}

#[tokio::test]
async fn twenty_taps_are_one_wish() {
    let rides = house("taps", 25, 20).await;
    let taps: Vec<_> = (0..20).map(|_| tokio::spawn(say(rides.address, TAP, ANA))).collect();
    let mut answers = vec![];
    for tap in taps {
        answers.push(tap.await.unwrap());
    }
    let many = |wanted| answers.iter().filter(|(status, _)| *status == wanted).count();
    assert_eq!([many(201), many(200)], [1, 19]);
    assert_eq!(rides.day().matches("bring 3 1 720 black umbrella\n").count(), 1);
}

#[tokio::test]
async fn if_she_hangs_up_the_work_goes_on() {
    let rides = house("hangs-up", 100, 1).await;
    let mut phone = TcpStream::connect(rides.address).await.unwrap();
    let letter = format!("{TAP} HTTP/1.1\r\nauthorization: Bearer {ANA}\r\n\r\n");
    phone.write_all(letter.as_bytes()).await.unwrap();
    sleep(ms(20)).await;
    drop(phone); // a tunnel
    sleep(ms(200)).await;
    assert!(rides.day().ends_with("bring 3 1 720 black umbrella\n"));
    assert_eq!(rides.say(TAP, ANA).await.0, 200);
}

#[tokio::test]
async fn a_slow_bank_does_not_make_her_wait() {
    let rides = house("slow-bank", 900, 1).await;
    let begin = Instant::now();
    assert_eq!(rides.say(TAP, ANA).await.0, 202); // we are still working on it
    assert!(begin.elapsed() < ms(800));
    sleep(ms(500)).await;
    let (status, body) = rides.say(TAP, ANA).await;
    assert_eq!((status, body.contains("on its way")), (200, true));
}

#[tokio::test]
async fn whoever_is_inside_gets_his_answer_before_the_door_is_locked() {
    let mut rides = house("goodbye", 200, 1).await;
    let ana = tokio::spawn(say(rides.address, TAP, ANA));
    sleep(ms(50)).await;
    drop(rides.stick.take()); // somebody tells the server to stop
    assert_eq!(ana.await.unwrap().0, 201);
    timeout(ms(1_000), &mut rides.server).await.unwrap().unwrap();
    assert!(TcpStream::connect(rides.address).await.is_err());
    assert!(rides.day().ends_with("bring 3 1 720 black umbrella\n"));
}

/// The clock of this test stands still, and jumps whenever everybody sleeps. So ten seconds
/// take no time.
#[tokio::test(start_paused = true)]
async fn one_sign_every_four_seconds_is_too_slow() {
    let rides = house("slow-letter", 25, 1).await;
    let begin = Instant::now();
    let mut phone = TcpStream::connect(rides.address).await.unwrap();
    let mut signs = 0;
    while phone.write_all(b"x").await.is_ok() && signs < 100 {
        signs += 1;
        sleep(Duration::from_secs(4)).await;
    }
    assert!((3..=6).contains(&signs), "{signs} signs in {:?}", begin.elapsed());
}

#[tokio::test(start_paused = true)]
async fn she_hears_it_before_the_bank_gives_the_money_back() {
    let folder = folder("no-courier");
    let (bank, couriers) = (Bank::new(ms(250)), Couriers::new(ms(90), 0));
    let office = Office::open(&folder, Day(12), bank.clone(), couriers.clone()).unwrap();
    let (office, begin) = (Arc::new(office), Instant::now());
    let mut wish = office.bring(ANA, UMBRELLA).unwrap();
    assert_eq!(wish.result().await.unwrap_err(), No::Courier);
    assert_eq!(begin.elapsed(), ms(250));
    assert!(bank.holds(UMBRELLA));
    office.quiet().await;
    assert_eq!(begin.elapsed(), ms(500));
    assert!(!bank.holds(UMBRELLA));
    assert!(!fs::read_to_string(folder.join("day.log")).unwrap().contains("bring"));
}

/// She hears *sorry*, and taps again at once. The letter that gives the old money back is late,
/// and must not give back the new money.
#[tokio::test(start_paused = true)]
async fn a_new_try_does_not_meet_the_old_one() {
    let folder = folder("again");
    let (bank, couriers) = (Bank::new(ms(250)), Couriers::new(ms(90), 1));
    let office = Office::open(&folder, Day(12), bank.clone(), couriers.clone()).unwrap();
    let office = Arc::new(office);
    let joao = couriers.ask(Thing(4)).await.unwrap(); // the only courier is with João
    let mut wish = office.bring(ANA, UMBRELLA).unwrap();
    sleep(ms(1)).await;
    bank.next_letter_is_late(ms(1_000));
    assert_eq!(wish.result().await.unwrap_err(), No::Courier);
    couriers.send_home(joao).await;
    while office.bring(ANA, UMBRELLA).unwrap().result().await.is_err() {
        sleep(ms(50)).await;
    }
    office.quiet().await;
    sleep(ms(2_000)).await;
    assert!(couriers.comes(UMBRELLA));
    assert!(bank.holds(UMBRELLA));
}
