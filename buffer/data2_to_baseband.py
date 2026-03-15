import re
from pathlib import Path

import numpy as np


# ====== Built-in parameters ======
INPUT_RAW_FILE = "data2.txt"
DEFAULT_SAMPLE_RATE_HZ = 48000
# 0: data2 values are unsigned; 1: data2 values are signed.
INPUT_SIGN_MODE = 1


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


def parse_token_to_int(token: str) -> int:
	t = token.strip()
	if not t:
		raise ValueError("Empty token")

	if t.lower().startswith(("+0x", "-0x", "0x")):
		return int(t, 16)

	if re.search(r"[A-Fa-f]", t):
		return int(t, 16)

	if t.startswith(("+", "-")):
		return int(t, 10)

	# Default to hex for tokens like 007f; if that fails, use decimal.
	try:
		return int(t, 16)
	except ValueError:
		return int(t, 10)


def is_skip_token(token: str) -> bool:
	# Some raw files use xxxx/XXXX as invalid placeholders.
	return re.fullmatch(r"[xX]+", token.strip()) is not None


def parse_signed_token_to_u16(token: str, line_idx: int) -> int:
	t = token.strip()
	if t.startswith(("+", "-")):
		# Explicit signed number (e.g. -1, +123, -0x20).
		v = int(t, 0)
		if not (-32768 <= v <= 32767):
			raise ValueError(f"Signed value out of int16 range at line {line_idx}: {v}")
		return v & 0xFFFF

	# No sign prefix: treat token as raw 16-bit word.
	v = parse_token_to_int(t)
	if not (0 <= v <= 0xFFFF):
		raise ValueError(f"Signed raw word out of 16-bit range at line {line_idx}: {v}")
	return v


def parse_raw_lines(path: Path, sign_mode: int) -> np.ndarray:
	if sign_mode not in (0, 1):
		raise ValueError("INPUT_SIGN_MODE must be 0 (unsigned) or 1 (signed)")

	values = []
	for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
		t = line.strip()
		if not t:
			continue

		# Use the first comma-separated field, compatible with lines like "007f,".
		token = t.split(",", 1)[0].strip()
		if not token:
			continue
		if is_skip_token(token):
			continue

		if sign_mode == 0:
			v = parse_token_to_int(token)
			if not (0 <= v <= 0xFFFF):
				raise ValueError(f"Unsigned value out of uint16 range at line {idx}: {v}")
			values.append(v)
		else:
			values.append(parse_signed_token_to_u16(token, idx))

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

	u16_values = parse_raw_lines(in_path, INPUT_SIGN_MODE)
	serial = find_next_available_serial(data_dir)
	out_name = f"B_fs{DEFAULT_SAMPLE_RATE_HZ}_n{u16_values.size}_{serial}.txt"
	out_path = data_dir / out_name

	mode_desc = "unsigned" if INPUT_SIGN_MODE == 0 else "signed"
	desc = f"baseband , unknown, source={INPUT_RAW_FILE}, input_mode={mode_desc}"
	write_data_file(out_path, DEFAULT_SAMPLE_RATE_HZ, u16_values, desc)

	print(f"Input : {in_path}")
	print(f"Output: {out_path}")
	print(f"fs={DEFAULT_SAMPLE_RATE_HZ}, n={u16_values.size}, serial={serial}")


if __name__ == "__main__":
	main()
