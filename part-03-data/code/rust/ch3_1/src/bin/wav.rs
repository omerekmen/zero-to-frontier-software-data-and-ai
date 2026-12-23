//! Chapter 3.1: read a WAV file byte by byte, then describe the sound from its samples.

use ch3_1::{parse_wav, rms, sign_changes};
use std::{env, error::Error, fs};

fn main() -> Result<(), Box<dyn Error>> {
    let path = env::args()
        .nth(1)
        .unwrap_or_else(|| "../../python/data/tone.wav".into());
    let bytes = fs::read(&path)?;
    let wav = parse_wav(&bytes)?;
    println!("1. {path}: {} bytes", bytes.len());
    println!(
        "   format {} (1 = PCM), {} channel, {} samples/s, {} bits a sample",
        wav.format, wav.channels, wav.rate, wav.bits
    );
    let seconds = wav.samples.len() as f64 / f64::from(wav.rate);
    let peak = wav
        .samples
        .iter()
        .map(|s| s.unsigned_abs())
        .max()
        .unwrap_or(0);
    let crossings = sign_changes(&wav.samples);
    println!(
        "2. {} samples = {seconds} s; peak {peak}, RMS {:.0}",
        wav.samples.len(),
        rms(&wav.samples)
    );
    println!(
        "   {crossings} sign changes, so about {:.0} cycles a second",
        crossings as f64 / 2.0 / seconds
    );
    Ok(())
}
