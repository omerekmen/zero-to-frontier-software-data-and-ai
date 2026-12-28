//! The worker: it does what nobody has to wait for.
//!
//! It reads the same file that the server writes, from the place where it stopped the last time.

use std::fs::{self, File, OpenOptions};
use std::io::{self, Read, Seek, SeekFrom, Write};
use std::path::Path;

/// Does everything that has been left for later, and says how much it was.
///
/// The mails come first, and the place comes last. If the power fails in between, somebody gets
/// a mail twice. The other way round, somebody would get none, and nobody would ever know.
///
/// # Errors
/// If a file cannot be read or written. Then nothing is lost: the next worker begins at the old place.
pub fn once(folder: &Path) -> io::Result<usize> {
    let place = folder.join("worker.place");
    let begin: u64 = match fs::read_to_string(&place) {
        Ok(text) => text.trim().parse().map_err(io::Error::other)?,
        Err(error) if error.kind() == io::ErrorKind::NotFound => 0,
        Err(error) => return Err(error),
    };
    let mut day = File::open(folder.join("day.log"))?;
    day.seek(SeekFrom::Start(begin))?;
    let mut new = String::new();
    day.read_to_string(&mut new)?;
    let whole = new.rfind('\n').map_or(0, |end| end + 1); // the last line may not be finished yet

    let jobs: Vec<String> = new[..whole].lines().filter_map(mail).collect();
    if !jobs.is_empty() {
        let mut post = OpenOptions::new()
            .create(true)
            .append(true)
            .open(folder.join("mails.txt"))?;
        post.write_all((jobs.join("\n") + "\n").as_bytes())?;
        post.sync_data()?;
    }
    let fresh = folder.join("worker.place.new");
    let mut file = File::create(&fresh)?;
    writeln!(file, "{}", begin + whole as u64)?;
    file.sync_all()?;
    fs::rename(&fresh, &place)?; // the old place, or the new one, and nothing in between
    Ok(jobs.len())
}

/// Not every line is work for us.
fn mail(line: &str) -> Option<String> {
    let mut words = line.strip_prefix("bring ")?.splitn(4, ' ');
    let (thing, guest, _, what) = (words.next()?, words.next()?, words.next()?, words.next()?);
    Some(format!(
        "To the courier: please bring thing {thing} ({what}) to guest {guest}"
    ))
}
