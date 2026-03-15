import re
from pathlib import Path

import numpy as np


# ====== Built-in parameters ======
INPUT_BASEBAND_FILE = "B_fs10240_n10240_3.txt"
TARGET_SAMPLE_RATE_HZ = 48000


def project_root() -> Path:
	return Path(__file__).resolve().parents[1]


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
	m = re.search(r"_(\d+)\.txt(?:\.txt)?$", path.name)
	if not m:
		raise ValueError(f"Cannot parse serial from filename: {path.name}")
	return int(m.group(1))


def u16_to_float(values: np.ndarray) -> np.ndarray:
	return (values.astype(np.float64) / 65535.0) * 2.0 - 1.0


def float_to_u16(values: np.ndarray) -> np.ndarray:
	clipped = np.clip(values, -1.0, 1.0)
	scaled = np.round((clipped + 1.0) * 65535.0 / 2.0)
	return scaled.astype(np.uint16)


def linear_resample(signal: np.ndarray, out_n: int) -> np.ndarray:
	if signal.size == 0:
		return signal
	if signal.size == 1:
		return np.full(out_n, signal[0], dtype=np.float64)

	x_old = np.arange(signal.size, dtype=np.float64)
	x_new = np.linspace(0.0, float(signal.size - 1), out_n)
	return np.interp(x_new, x_old, signal)


def write_data_file(path: Path, fs: int, values: np.ndarray, desc: str) -> None:
	n = int(values.size)
	with path.open("w", encoding="utf-8") as f:
		f.write(f"# fs = {fs} , n =  {n} , type = uint16\n")
		f.write(f"# {desc}\n")
		for v in values:
			f.write(f"{int(v):04X}\n")


def main() -> None:
	root = project_root()
	data_dir = root / "data"

	in_path = resolve_input_file(data_dir, INPUT_BASEBAND_FILE)
	input_serial = extract_serial_from_filename(in_path)

	fs_in, n_in, _, desc, u16_in = read_u16_data(in_path)
	if fs_in <= 0:
		raise ValueError("Input sample rate must be positive")

	float_in = u16_to_float(u16_in)
	n_out = max(1, int(round(n_in * TARGET_SAMPLE_RATE_HZ / fs_in)))
	float_out = linear_resample(float_in, n_out)
	u16_out = float_to_u16(float_out)

	out_name = f"B_fs{TARGET_SAMPLE_RATE_HZ}_n{u16_out.size}_{input_serial}.txt"
	out_path = data_dir / out_name

	if desc.startswith("baseband"):
		out_desc = f"{desc}, upsampled_from={in_path.name}, method=linear"
	else:
		out_desc = f"baseband , upsampled_from={in_path.name}, method=linear"

	write_data_file(out_path, TARGET_SAMPLE_RATE_HZ, u16_out, out_desc)

	print(f"Input : {in_path.name} (fs={fs_in}, n={n_in})")
	print(f"Output: {out_path.name} (fs={TARGET_SAMPLE_RATE_HZ}, n={u16_out.size})")


if __name__ == "__main__":
	main()

