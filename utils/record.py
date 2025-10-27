# utils/record.py
import queue, sys, sounddevice as sd, soundfile as sf, numpy as np
from datetime import datetime

def list_input_devices():
    """Return (index, name) for devices with input channels."""
    out = []
    for i, d in enumerate(sd.query_devices()):
        if d['max_input_channels'] > 0:
            out.append((i, d['name']))
    return out

def record_wav(duration_sec=5, samplerate=16000, channels=1, outfile=None, input_index=None):
    """
    Record mic audio to mono 16k WAV. Returns outfile path.
    """
    if input_index is not None:
        sd.default.device = (input_index, None)

    if outfile is None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        outfile = f"recording_{stamp}.wav"

    q = queue.Queue()

    def callback(indata, frames, time, status):
        if status:
            print("[record] status:", status, file=sys.stderr, flush=True)
        q.put(indata.copy())  # float32 [-1, 1]

    with sf.SoundFile(outfile, mode="w", samplerate=samplerate, channels=channels, subtype="PCM_16") as f:
        with sd.InputStream(samplerate=samplerate, channels=channels, dtype="float32", callback=callback, blocksize=2048):
            print(f"[record] Recording {duration_sec}s... Speak now.", flush=True)
            total = 0
            target = duration_sec * samplerate
            while total < target:
                data = q.get()
                # optional tiny VU meter:
                rms = float(np.sqrt(np.mean(np.square(data))))
                bar = "#" * int(min(30, rms * 300))
                print(f"\r[VU] {bar:<30} rms={rms:.3f}", end="", flush=True)
                f.write((np.clip(data, -1.0, 1.0) * 32767).astype("int16"))
                total += len(data)
    print(f"\n[record] Saved: {outfile}", flush=True)
    return outfile
