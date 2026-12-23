//! Chapter 3.1: a small WAV reader, kept in a library so that it can be tested.

/// The parts of a WAV file this chapter uses.
#[derive(Debug, PartialEq)]
pub struct Wav {
    pub format: u16,
    pub channels: u16,
    pub rate: u32,
    pub bits: u16,
    pub samples: Vec<i16>,
}

fn u16_at(b: &[u8], i: usize) -> u16 {
    u16::from_le_bytes([b[i], b[i + 1]])
}

fn u32_at(b: &[u8], i: usize) -> u32 {
    u32::from_le_bytes([b[i], b[i + 1], b[i + 2], b[i + 3]])
}

/// Parse a 16-bit mono PCM WAV file. A WAV file is a list of chunks: four letters, a length, then the content.
pub fn parse_wav(bytes: &[u8]) -> Result<Wav, String> {
    if bytes.len() < 12 || &bytes[0..4] != b"RIFF" || &bytes[8..12] != b"WAVE" {
        return Err("not a RIFF/WAVE file".into());
    }
    let (mut i, mut fmt, mut data) = (12, None, None);
    while i + 8 <= bytes.len() {
        let (id, len) = (&bytes[i..i + 4], u32_at(bytes, i + 4) as usize);
        let body = &bytes[i + 8..(i + 8 + len).min(bytes.len())];
        match id {
            b"fmt " => fmt = Some(body),
            b"data" => data = Some(body),
            _ => {}
        }
        i += 8 + len + len % 2; // chunks are padded to an even length
    }
    let fmt = fmt.filter(|f| f.len() >= 16).ok_or("no fmt chunk")?;
    let data = data.ok_or("no data chunk")?;
    let wav = Wav {
        format: u16_at(fmt, 0),
        channels: u16_at(fmt, 2),
        rate: u32_at(fmt, 4),
        bits: u16_at(fmt, 14),
        samples: data
            .as_chunks::<2>()
            .0
            .iter()
            .map(|&c| i16::from_le_bytes(c))
            .collect(),
    };
    if wav.format != 1 || wav.channels != 1 || wav.bits != 16 {
        return Err("this reader handles 16-bit mono PCM only".into());
    }
    Ok(wav)
}

/// Number of times consecutive samples change sign. A sine wave changes sign twice per cycle.
pub fn sign_changes(samples: &[i16]) -> usize {
    samples
        .windows(2)
        .filter(|w| (w[0] < 0) != (w[1] < 0))
        .count()
}

/// Root mean square: the typical size of a sample, ignoring its sign.
pub fn rms(samples: &[i16]) -> f64 {
    (samples.iter().map(|&s| f64::from(s).powi(2)).sum::<f64>() / samples.len() as f64).sqrt()
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Build a minimal WAV file in memory: RIFF header, fmt chunk, data chunk.
    fn wav_bytes(samples: &[i16], bits: u16) -> Vec<u8> {
        let data: Vec<u8> = samples.iter().flat_map(|s| s.to_le_bytes()).collect();
        let mut b = Vec::new();
        b.extend_from_slice(b"RIFF");
        b.extend_from_slice(&(36 + data.len() as u32).to_le_bytes());
        b.extend_from_slice(b"WAVEfmt ");
        b.extend_from_slice(&16u32.to_le_bytes());
        for v in [1u16, 1] {
            b.extend_from_slice(&v.to_le_bytes()); // PCM, mono
        }
        b.extend_from_slice(&8000u32.to_le_bytes());
        b.extend_from_slice(&16000u32.to_le_bytes()); // bytes per second
        b.extend_from_slice(&2u16.to_le_bytes()); // bytes per frame
        b.extend_from_slice(&bits.to_le_bytes());
        b.extend_from_slice(b"data");
        b.extend_from_slice(&(data.len() as u32).to_le_bytes());
        b.extend_from_slice(&data);
        b
    }

    #[test]
    fn reads_back_what_was_written() {
        let wav = parse_wav(&wav_bytes(&[0, 1000, -1000, 32767], 16)).unwrap();
        assert_eq!((wav.rate, wav.samples), (8000, vec![0, 1000, -1000, 32767]));
    }

    #[test]
    fn refuses_what_it_cannot_read() {
        assert!(parse_wav(b"not a wav file at all").is_err());
        assert!(parse_wav(&wav_bytes(&[0, 1], 8)).is_err());
    }

    #[test]
    fn counts_sign_changes_and_rms() {
        assert_eq!(sign_changes(&[1, -1, 1, -1]), 3);
        assert_eq!(sign_changes(&[0, 5, 9]), 0);
        assert!((rms(&[3, -4, 3, -4]) - 3.535_533_9).abs() < 1e-6);
    }
}
