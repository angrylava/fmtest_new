import re
from pathlib import Path
import importlib

import numpy as np


# ====== Built-in parameters ======
INPUT_FILE = "D_fs48000_n192000_1.txt"
# Time-domain display range in seconds: set to None to show full range.
TIME_RANGE_SEC = (0.0, 4.0)
# FFT display range in Hz: set to None to show full range.
FFT_RANGE_HZ = (0.0, 200.0)


def project_root() -> Path:
	return Path(__file__).resolve().parents[2]


def parse_header(line: str) -> tuple[int, int, str]:
	m = re.match(r"^#\s*fs\s*=\s*(\d+)\s*,\s*n\s*=\s*(\d+)\s*,\s*type\s*=\s*(\w+)\s*$", line.strip())
	if not m:
		raise ValueError("Invalid header line 1 format")
	fs = int(m.group(1))
	n = int(m.group(2))
	dtype = m.group(3)
	return fs, n, dtype


def read_data_file(path: Path) -> tuple[int, int, str, str, np.ndarray]:
	lines = path.read_text(encoding="utf-8").splitlines()
	if len(lines) < 3:
		raise ValueError("Data file must contain at least 3 lines")

	fs, n, dtype = parse_header(lines[0])
	desc = lines[1].lstrip("#").strip()

	values = []
	for line in lines[2:]:
		t = line.strip()
		if not t:
			continue
		values.append(int(t, 16))

	arr = np.asarray(values, dtype=np.uint16)
	if arr.size != n:
		print(f"Warning: header n={n}, actual data count={arr.size}")
	return fs, n, dtype, desc, arr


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


def output_image_name_from_input(path: Path) -> str:
	name = path.name
	if name.endswith(".txt.txt"):
		name = name[:-8]
	elif name.endswith(".txt"):
		name = name[:-4]
	return f"{name}.png"


def uint16_to_float(values: np.ndarray) -> np.ndarray:
	return (values.astype(np.float64) / 65535.0) * 2.0 - 1.0


def get_plt():
	try:
		return importlib.import_module("matplotlib.pyplot")
	except ModuleNotFoundError as exc:
		raise RuntimeError("matplotlib is required. Install it with: pip install matplotlib") from exc


def build_mask(values: np.ndarray, value_range: tuple[float, float] | None) -> np.ndarray:
	if value_range is None:
		return np.ones(values.shape, dtype=bool)
	start, end = value_range
	if start > end:
		start, end = end, start
	return (values >= float(start)) & (values <= float(end))


def main() -> None:
	root = project_root()
	data_path = resolve_input_file(root / "data", INPUT_FILE)
	buffer_path = root / "buffer"
	buffer_path.mkdir(parents=True, exist_ok=True)
	out_path = buffer_path / output_image_name_from_input(data_path)

	fs, _, dtype, desc, raw_u16 = read_data_file(data_path)
	x = uint16_to_float(raw_u16)
	plt = get_plt()

	t = np.arange(x.size, dtype=np.float64) / float(fs)
	fft_vals = np.fft.rfft(x)
	freq = np.fft.rfftfreq(x.size, d=1.0 / float(fs))
	amp = np.abs(fft_vals)
	time_mask = build_mask(t, TIME_RANGE_SEC)
	fft_mask = build_mask(freq, FFT_RANGE_HZ)

	if not np.any(time_mask):
		raise ValueError("TIME_RANGE_SEC does not overlap with available signal time range")
	if not np.any(fft_mask):
		raise ValueError("FFT_RANGE_HZ does not overlap with available FFT frequency range")

	fig, axes = plt.subplots(2, 1, figsize=(12, 8), constrained_layout=True)

	axes[0].plot(t[time_mask], x[time_mask], linewidth=1.0)
	axes[0].set_title(f"Time Domain | {INPUT_FILE}")
	axes[0].set_xlabel("Time (s)")
	axes[0].set_ylabel("Amplitude")
	axes[0].grid(True, alpha=0.3)

	axes[1].plot(freq[fft_mask], amp[fft_mask], linewidth=1.0)
	axes[1].set_title("FFT Magnitude (Single-Sided)")
	axes[1].set_xlabel("Frequency (Hz)")
	axes[1].set_ylabel("Magnitude")
	axes[1].grid(True, alpha=0.3)

	fig.suptitle(f"fs={fs}, type={dtype}, desc={desc}")
	fig.savefig(out_path, dpi=160)
	plt.close(fig)

	print(f"Saved combined figure to: {out_path}")


if __name__ == "__main__":
	main()

