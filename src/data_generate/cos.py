from pathlib import Path
import re

import numpy as np


# ====== Built-in parameters ======
FREQUENCY_HZ = 400
SAMPLE_RATE_HZ = 48000
SAMPLE_COUNT = 48000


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


def main() -> None:
	t = np.arange(SAMPLE_COUNT, dtype=np.float64) / float(SAMPLE_RATE_HZ)
	# Cosine source: phase defaults to 0 and amplitude uses full [-1, 1] range.
	cosine = np.cos(2.0 * np.pi * FREQUENCY_HZ * t)
	u16 = float_to_uint16(cosine)
	serial = find_next_available_serial(data_dir())

	out_name = f"B_fs{SAMPLE_RATE_HZ}_n{SAMPLE_COUNT}_{serial}.txt"
	out_path = data_dir() / out_name
	desc = f"baseband , cos, f={FREQUENCY_HZ}"
	write_data_file(out_path, SAMPLE_RATE_HZ, u16, desc)

	print(f"Saved baseband cosine to: {out_path}")


if __name__ == "__main__":
	main()

