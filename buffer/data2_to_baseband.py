import re
from pathlib import Path

import numpy as np


# ====== Built-in parameters ======
INPUT_RAW_FILE = "data2.txt"
DEFAULT_SAMPLE_RATE_HZ = 48000


def project_root() -> Path:
	return Path(__file__).resolve().parents[1]


def find_next_available_serial(data_folder: Path) -> int:
	used = set()
	pattern = re.compile(r"^[BMD]_fs\d+_n\d+_(\d+)\.txt(?:\.txt)?$")
	for path in data_folder.iterdir():
		if not path.is_file():
			continue
		m = pattern.match(path.name)
		if m:
			used.add(int(m.group(1)))

	serial = 0
	while serial in used:
		serial += 1
	return serial


def parse_raw_hex_lines(path: Path) -> np.ndarray:
	values = []
	hex_pattern = re.compile(r"^\s*([0-9A-Fa-f]+)")
	for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
		t = line.strip()
		if not t:
			continue
		m = hex_pattern.match(t)
		if not m:
			raise ValueError(f"Invalid hex data at line {idx}: {line}")
		v = int(m.group(1), 16)
		if not (0 <= v <= 0xFFFF):
			raise ValueError(f"Value out of uint16 range at line {idx}: {v}")
		values.append(v)

	if not values:
		raise ValueError("No valid samples found in input file")
	return np.asarray(values, dtype=np.uint16)


def write_data_file(path: Path, fs: int, values: np.ndarray, desc: str) -> None:
	n = int(values.size)
	with path.open("w", encoding="utf-8") as f:
		f.write(f"# fs = {fs} , n =  {n} , type = uint16\n")
		f.write(f"# {desc}\n")
		for v in values:
			f.write(f"{int(v):04X}\n")


def main() -> None:
	root = project_root()
	buffer_dir = root / "buffer"
	data_dir = root / "data"
	data_dir.mkdir(parents=True, exist_ok=True)

	in_path = buffer_dir / INPUT_RAW_FILE
	if not in_path.exists():
		raise FileNotFoundError(f"Input raw file not found: {in_path}")

	u16_values = parse_raw_hex_lines(in_path)
	serial = find_next_available_serial(data_dir)
	out_name = f"B_fs{DEFAULT_SAMPLE_RATE_HZ}_n{u16_values.size}_{serial}.txt"
	out_path = data_dir / out_name

	desc = f"baseband , unknown, source={INPUT_RAW_FILE}"
	write_data_file(out_path, DEFAULT_SAMPLE_RATE_HZ, u16_values, desc)

	print(f"Input : {in_path}")
	print(f"Output: {out_path}")
	print(f"fs={DEFAULT_SAMPLE_RATE_HZ}, n={u16_values.size}, serial={serial}")


if __name__ == "__main__":
	main()
