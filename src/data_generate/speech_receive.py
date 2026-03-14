from pathlib import Path
import importlib
import time
import re

import numpy as np


# ====== Built-in parameters ======
RECORD_SECONDS = 1.0
SAMPLE_RATE_HZ = 16000
SPEECH_CONTENT = "short speech sample"


def project_root() -> Path:
	return Path(__file__).resolve().parents[2]


def data_dir() -> Path:
	folder = project_root() / "data"
	folder.mkdir(parents=True, exist_ok=True)
	return folder


def find_next_available_serial(folder: Path) -> int:
	used = set()
	pattern = re.compile(r"^[BMD]_fs\d+_n\d+_(\d+)\.txt(?:\.txt)?$")
	for path in folder.iterdir():
		if not path.is_file():
			continue
		m = pattern.match(path.name)
		if m:
			used.add(int(m.group(1)))

	serial = 0
	while serial in used:
		serial += 1
	return serial


def float_to_uint16(signal: np.ndarray) -> np.ndarray:
	clipped = np.clip(signal, -1.0, 1.0)
	scaled = np.round((clipped + 1.0) * 65535.0 / 2.0)
	return scaled.astype(np.uint16)


def write_data_file(path: Path, fs: int, values: np.ndarray, desc: str) -> None:
	n = int(values.size)
	with path.open("w", encoding="utf-8") as f:
		f.write(f"# fs = {fs} , n =  {n} , type = uint16\n")
		f.write(f"# {desc}\n")
		for v in values:
			f.write(f"{int(v):04X}\n")


def record_audio(seconds: float, fs: int) -> np.ndarray:
	try:
		sd = importlib.import_module("sounddevice")
	except ModuleNotFoundError as exc:
		raise RuntimeError(
			"sounddevice is required for recording. Install it with: pip install sounddevice"
		) from exc
	samples = int(seconds * fs)
	print(f"Recording {seconds:.2f}s audio at {fs} Hz...")
	audio = sd.rec(samples, samplerate=fs, channels=1, dtype="float32")
	step = 0.1
	elapsed = 0.0
	while elapsed + 1e-9 < seconds:
		time.sleep(step)
		elapsed = min(seconds, elapsed + step)
		print(f"Recording progress: {elapsed:.1f}s / {seconds:.1f}s")
	sd.wait()
	print("Recording finished.")
	return audio[:, 0]


def get_plt():
	try:
		return importlib.import_module("matplotlib.pyplot")
	except ModuleNotFoundError as exc:
		raise RuntimeError("matplotlib is required. Install it with: pip install matplotlib") from exc


def show_waveform(signal: np.ndarray, fs: int, title: str) -> None:
	plt = get_plt()
	t = np.arange(signal.size, dtype=np.float64) / float(fs)
	plt.figure(figsize=(12, 4))
	plt.plot(t, signal, linewidth=1.0)
	plt.title(title)
	plt.xlabel("Time (s)")
	plt.ylabel("Amplitude")
	plt.grid(True, alpha=0.3)
	plt.tight_layout()
	plt.show()


def main() -> None:
	waveform = record_audio(RECORD_SECONDS, SAMPLE_RATE_HZ)
	u16 = float_to_uint16(waveform)
	serial = find_next_available_serial(data_dir())

	out_name = f"B_fs{SAMPLE_RATE_HZ}_n{u16.size}_{serial}.txt"
	out_path = data_dir() / out_name
	desc = f"baseband , speech, content={SPEECH_CONTENT}"
	write_data_file(out_path, SAMPLE_RATE_HZ, u16, desc)

	print(f"Saved baseband speech to: {out_path}")
	show_waveform(waveform, SAMPLE_RATE_HZ, f"Recorded Speech Waveform | {out_name}")


if __name__ == "__main__":
	main()

