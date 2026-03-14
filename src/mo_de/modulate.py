import re
from pathlib import Path
import importlib

import numpy as np


# ====== Built-in parameters ======
INPUT_BASEBAND_FILE = "B_fs48000_n192000_1.txt"
CARRIER_FREQ_HZ = 5000.0
KF = 20.0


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


def fm_quadrature_modulate(m: np.ndarray, fs: int, fc: float, kf: float) -> np.ndarray:
	t = np.arange(m.size, dtype=np.float64) / float(fs)
	# Integrate baseband to build instantaneous phase for FM.
	phase = 2.0 * np.pi * fc * t + 2.0 * np.pi * kf * np.cumsum(m) / float(fs)
	return np.cos(phase)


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
	in_path = resolve_input_file(data_dir, INPUT_BASEBAND_FILE)
	input_serial = extract_serial_from_filename(in_path)

	fs, _, _, _, baseband_u16 = read_u16_data(in_path)
	baseband = u16_to_float(baseband_u16)

	modulated = fm_quadrature_modulate(baseband, fs, CARRIER_FREQ_HZ, KF)
	plot_waveform(modulated, fs, "FM Modulated Signal")

	mod_u16 = float_to_u16(modulated)
	out_name = f"M_fs{fs}_n{mod_u16.size}_{input_serial}.txt"
	out_path = data_dir / out_name
	desc = f"modulated , fc={CARRIER_FREQ_HZ}, kf={KF}, name={INPUT_BASEBAND_FILE}"
	write_data_file(out_path, fs, mod_u16, desc)

	print(f"Saved modulated data to: {out_path}")


if __name__ == "__main__":
	main()

