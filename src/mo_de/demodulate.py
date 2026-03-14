import re
from pathlib import Path
import importlib

import numpy as np


# ====== Built-in parameters ======
INPUT_MODULATED_FILE = "M_fs48000_n192000_1.txt"
DOWNCONVERT_FREQ_HZ = 5000
LOWPASS_CUTOFF_HZ = 4000
DEMOD_KF = 1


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


def extract_serial_from_filename(path: Path) -> int:
	name = path.name
	m = re.search(r"_(\d+)\.txt(?:\.txt)?$", name)
	if not m:
		raise ValueError(f"Cannot parse serial from filename: {name}")
	return int(m.group(1))


def write_data_file(path: Path, fs: int, values: np.ndarray, desc: str) -> None:
	n = int(values.size)
	with path.open("w", encoding="utf-8") as f:
		f.write(f"# fs = {fs} , n =  {n} , type = uint16\n")
		f.write(f"# {desc}\n")
		for v in values:
			f.write(f"{int(v):04X}\n")


def u16_to_float(values: np.ndarray) -> np.ndarray:
	return (values.astype(np.float64) / 65535.0) * 2.0 - 1.0


def float_to_u16(values: np.ndarray) -> np.ndarray:
	clipped = np.clip(values, -1.0, 1.0)
	scaled = np.round((clipped + 1.0) * 65535.0 / 2.0)
	return scaled.astype(np.uint16)


def lowpass_fft(x: np.ndarray, fs: int, cutoff: float) -> np.ndarray:
	spec = np.fft.rfft(x)
	freq = np.fft.rfftfreq(x.size, d=1.0 / float(fs))
	spec[freq > cutoff] = 0.0
	return np.fft.irfft(spec, n=x.size)


def fm_quadrature_demodulate(x: np.ndarray, fs: int, fd: float, cutoff: float, kf: float) -> np.ndarray:
	t = np.arange(x.size, dtype=np.float64) / float(fs)
	lo_i = np.cos(2.0 * np.pi * fd * t)
	lo_q = -np.sin(2.0 * np.pi * fd * t)

	i = x * lo_i
	q = x * lo_q

	i_lp = lowpass_fft(i, fs, cutoff)
	q_lp = lowpass_fft(q, fs, cutoff)

	phase = np.unwrap(np.arctan2(q_lp, i_lp))
	dphi = np.diff(phase, prepend=phase[0])
	# Recover normalized baseband from phase increment.
	m = (dphi * float(fs)) / (2.0 * np.pi * kf)

	peak = np.max(np.abs(m))
	if peak > 0:
		m = m / peak
	return m


def get_plt():
	try:
		return importlib.import_module("matplotlib.pyplot")
	except ModuleNotFoundError as exc:
		raise RuntimeError("matplotlib is required. Install it with: pip install matplotlib") from exc


def plot_waveform(x: np.ndarray, fs: int, title: str) -> None:
	plt = get_plt()
	t = np.arange(x.size, dtype=np.float64) / float(fs)
	plt.figure(figsize=(12, 4))
	plt.plot(t, x, linewidth=1.0)
	plt.title(title)
	plt.xlabel("Time (s)")
	plt.ylabel("Amplitude")
	plt.grid(True, alpha=0.3)
	plt.tight_layout()
	plt.show()


def main() -> None:
	root = project_root()
	data_dir = root / "data"
	in_path = resolve_input_file(data_dir, INPUT_MODULATED_FILE)
	input_serial = extract_serial_from_filename(in_path)

	fs, _, _, _, mod_u16 = read_u16_data(in_path)
	modulated = u16_to_float(mod_u16)

	demodulated = fm_quadrature_demodulate(
		modulated,
		fs,
		DOWNCONVERT_FREQ_HZ,
		LOWPASS_CUTOFF_HZ,
		DEMOD_KF,
	)
	plot_waveform(demodulated, fs, "FM Demodulated Signal")

	demod_u16 = float_to_u16(demodulated)
	out_name = f"D_fs{fs}_n{demod_u16.size}_{input_serial}.txt"
	out_path = data_dir / out_name
	desc = f"demodulated , fd={DOWNCONVERT_FREQ_HZ}, cutoff={LOWPASS_CUTOFF_HZ}"
	write_data_file(out_path, fs, demod_u16, desc)

	print(f"Saved demodulated data to: {out_path}")


if __name__ == "__main__":
	main()

