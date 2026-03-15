import re
import wave
from pathlib import Path
import importlib

import numpy as np


# ====== Built-in parameters ======
INPUT_FILE = "D_fs48000_n47787_7.txt"


def project_root() -> Path:
	return Path(__file__).resolve().parents[2]


def parse_header(line: str) -> tuple[int, int, str]:
	m = re.match(r"^#\s*fs\s*=\s*(\d+)\s*,\s*n\s*=\s*(\d+)\s*,\s*type\s*=\s*(\w+)\s*$", line.strip())
	if not m:
		raise ValueError("Invalid header line 1 format")
	return int(m.group(1)), int(m.group(2)), m.group(3)


def read_u16_data(path: Path) -> tuple[int, int, str, str, np.ndarray]:
	lines = path.read_text(encoding="utf-8").splitlines()
	if len(lines) < 3:
		raise ValueError("Data file must contain at least 3 lines")

	fs, n, dtype = parse_header(lines[0])
	desc = lines[1].lstrip("#").strip()
	data = np.asarray([int(line.strip(), 16) for line in lines[2:] if line.strip()], dtype=np.uint16)
	if data.size != n:
		print(f"Warning: header n={n}, actual data count={data.size}")
	return fs, n, dtype, desc, data


def resolve_input_file(base_dir: Path, name: str) -> Path:
	direct = base_dir / name
	if direct.exists():
		return direct

	# Support accidental double extension files like *.txt.txt.
	if name.endswith(".txt"):
		alt = base_dir / f"{name}.txt"
		if alt.exists():
			return alt
	raise FileNotFoundError(f"Input data file not found: {name}")


def output_wav_name_from_input(path: Path) -> str:
	name = path.name
	if name.endswith(".txt.txt"):
		name = name[:-8]
	elif name.endswith(".txt"):
		name = name[:-4]
	return f"{name}.wav"


def u16_to_float(values: np.ndarray) -> np.ndarray:
	return (values.astype(np.float32) / 65535.0) * 2.0 - 1.0


def float_to_pcm16(values: np.ndarray) -> np.ndarray:
	clipped = np.clip(values, -1.0, 1.0)
	return np.round(clipped * 32767.0).astype(np.int16)


def save_wav(path: Path, fs: int, pcm16: np.ndarray) -> None:
	with wave.open(str(path), "wb") as wf:
		wf.setnchannels(1)
		wf.setsampwidth(2)
		wf.setframerate(fs)
		wf.writeframes(pcm16.tobytes())


def get_plt():
	try:
		return importlib.import_module("matplotlib.pyplot")
	except ModuleNotFoundError as exc:
		raise RuntimeError("matplotlib is required. Install it with: pip install matplotlib") from exc


def play_once(signal: np.ndarray, fs: int) -> None:
	try:
		sd = importlib.import_module("sounddevice")
	except ModuleNotFoundError:
		sd = None

	if sd is not None:
		sd.play(signal.astype(np.float32), samplerate=fs)
		sd.wait()
		return

	try:
		sa = importlib.import_module("simpleaudio")
	except ModuleNotFoundError as exc:
		raise RuntimeError(
			"Playback requires sounddevice or simpleaudio. Install one with: pip install sounddevice"
		) from exc

	pcm16 = float_to_pcm16(signal)
	play_obj = sa.play_buffer(pcm16.tobytes(), 1, 2, fs)
	play_obj.wait_done()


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
	root = project_root()
	data_path = resolve_input_file(root / "data", INPUT_FILE)
	buffer_dir = root / "buffer"
	buffer_dir.mkdir(parents=True, exist_ok=True)
	wav_path = buffer_dir / output_wav_name_from_input(data_path)

	fs, _, _, desc, u16 = read_u16_data(data_path)
	signal = u16_to_float(u16)
	play_once(signal, fs)
	show_waveform(signal, fs, f"Speech Waveform | {INPUT_FILE}")
	pcm16 = float_to_pcm16(signal)
	save_wav(wav_path, fs, pcm16)

	print(f"Saved wav to: {wav_path}")
	print(f"Source description: {desc}")


if __name__ == "__main__":
	main()

