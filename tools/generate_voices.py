#!/usr/bin/env python3
"""Pre-render every line in data/script.json to audio/vo/<id>.mp3.

Uses Kokoro (Apache-2.0, runs offline, no API key):
    pip install kokoro-onnx soundfile
    download kokoro-v1.0.onnx and voices-v1.0.bin from
    https://github.com/thewh1teagle/kokoro-onnx/releases (model-files-v1.0)
    python tools/generate_voices.py --models /path/to/models [--only id1,id2]

Needs ffmpeg on PATH. To use real actors instead, drop recordings with the
same file names into audio/vo/ and the game picks them up.
"""
import argparse, json, os, subprocess, sys, tempfile

# voice, speed, pitch shift in semitones, gain (dB)
CAST = {
    "lisa_vo": ("bf_emma", 0.90, 0, 0),
    "lisa":    ("bf_emma", 0.95, 0, 0),
    "peter":    ("bm_george", 0.95, 0, 0),
    "layla":      ("af_nicole", 0.90, 3.0, 2),
    "layla_true": ("af_nicole", 0.82, 3.0, 2),
    "psych":     ("bf_isabella", 0.90, 0, 0),
    "mother":    ("bf_alice", 0.95, -1.5, 0),
    "officer":   ("bm_lewis", 0.97, 0, 0),
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=".")
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    import soundfile as sf
    from kokoro_onnx import Kokoro
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    data = json.load(open(os.path.join(root, "data", "script.json")))
    out = os.path.join(root, "audio", "vo")
    os.makedirs(out, exist_ok=True)
    k = Kokoro(os.path.join(a.models, "kokoro-v1.0.onnx"), os.path.join(a.models, "voices-v1.0.bin"))
    only = set(filter(None, a.only.split(",")))
    for lid, (who, text) in data["lines"].items():
        dst = os.path.join(out, lid + ".mp3")
        if only and lid not in only: continue
        if not only and not a.force and os.path.exists(dst): continue
        voice, speed, semis, gain = CAST[who]
        samples, sr = k.create(text, voice=voice, speed=speed, lang="en-gb" if voice.startswith("b") else "en-us")
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            sf.write(tmp.name, samples, sr)
        r = 2 ** (semis / 12)
        flt = []
        if semis:
            flt += [f"asetrate={sr}*{r:.5f}", f"aresample={sr}", f"atempo={1/r:.5f}"]
        flt += ["silenceremove=start_periods=1:start_threshold=-50dB", f"volume={gain}dB",
                "loudnorm=I=-19:TP=-2:LRA=11", "apad=pad_dur=0.15"]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp.name, "-af", ",".join(flt),
                        "-ac", "1", "-ar", "44100", "-b:a", "80k", dst], check=True)
        os.unlink(tmp.name)
        print(lid, who, flush=True)

if __name__ == "__main__":
    sys.exit(main())
