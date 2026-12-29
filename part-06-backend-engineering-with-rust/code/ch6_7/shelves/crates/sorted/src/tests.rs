use super::*;
use std::fs;

/// An empty folder, which is gone after the test.
struct Folder(PathBuf);
impl Folder {
    fn new(name: &str) -> Self {
        let path = std::env::temp_dir().join(format!("sorted-{}-{name}", std::process::id()));
        let _ = fs::remove_dir_all(&path);
        fs::create_dir(&path).unwrap();
        Self(path)
    }
}
impl Drop for Folder {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn small(folder: &Folder) -> Sorted {
    Sorted::new(folder.0.clone(), Plan { room: 400, runs: 3, bits: 10.0 }).unwrap()
}

#[test]
fn the_youngest_one_is_right() {
    let folder = Folder::new("youngest");
    let mut shelf = small(&folder);
    for value in [b"old", b"new"] {
        shelf.put(b"car 7", value).unwrap();
        shelf.flush().unwrap();
    }
    assert_eq!(shelf.runs(), [1, 1]);
    assert_eq!(shelf.get(b"car 7").unwrap(), Some(b"new".to_vec()));
    shelf.remove(b"car 7").unwrap();
    assert_eq!(shelf.get(b"car 7").unwrap(), None);
    shelf.tidy_up().unwrap();
    assert_eq!((shelf.runs(), shelf.bytes()), (vec![0], 0));
}

#[test]
fn it_answers_like_a_tree_in_memory() {
    let folder = Folder::new("tree");
    let (mut shelf, mut tree) = (small(&folder), BTreeMap::new());
    let mut dice = 7u64;
    for step in 0..20_000 {
        dice = dice.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
        let key = format!("{:03}", (dice >> 33) % 500).into_bytes();
        if (dice >> 50).is_multiple_of(4) {
            shelf.remove(&key).unwrap();
            tree.remove(&key);
        } else {
            shelf.put(&key, &dice.to_le_bytes()).unwrap();
            tree.insert(key.clone(), dice.to_le_bytes().to_vec());
        }
        assert_eq!(shelf.get(&key).unwrap(), tree.get(&key).cloned());
        if step % 1_000 == 0 {
            let all: Vec<_> = shelf.from(&key).map(Result::unwrap).collect();
            let right: Vec<_> = tree.range(key..).map(|(k, v)| (k.clone(), v.clone())).collect();
            assert_eq!(all, right);
        }
    }
}

#[test]
fn a_filter_never_forgets_and_is_seldom_wrong() {
    let mut filter = Filter::new(10_000, 10.0);
    (0..10_000u32).for_each(|key| filter.add(&key.to_le_bytes()));
    assert!((0..10_000u32).all(|key| filter.perhaps(&key.to_le_bytes())));
    let wrong = (10_000..110_000u32).filter(|key| filter.perhaps(&key.to_le_bytes())).count();
    assert!((700..1_100).contains(&wrong), "{wrong} of 100000");
    assert!(Filter::new(10_000, 0.0).perhaps(b"anything"));
}
