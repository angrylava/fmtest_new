import re
from pathlib import Path

import numpy as np


# ====== Built-in parameters ======
INPUT_SIGNAL_NAME = "B_fs48000_n47787_5.txt"
# Sampling rate used for FIR design and written to output header.
SAMPLE_RATE_HZ = 48000
# Two-side passband start points: (low_pass_start_hz, high_pass_start_hz)
PASSBAND_START_HZ = (4000.0, 6000.0)
# Two-side stopband start points: (low_stop_start_hz, high_stop_start_hz)
STOPBAND_START_HZ = (3000.0, 7000.0)
# Auto-search range for odd FIR taps.
MIN_TAPS = 31
MAX_TAPS = 801


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def resolve_input_file(base_dir: Path, name: str) -> Path:
    direct = base_dir / name
    if direct.exists():
        return direct

    if name.endswith(".txt"):
        alt = base_dir / f"{name}.txt"
        if alt.exists():
            return alt
    raise FileNotFoundError(f"Input data file not found: {name}")


def normalize_filename(path: Path) -> str:
    name = path.name
    if name.endswith(".txt.txt"):
        return f"{name[:-4]}"
    return name


def parse_header(line: str) -> tuple[int, int, str]:
    m = re.match(r"^#\s*fs\s*=\s*(\d+)\s*,\s*n\s*=\s*(\d+)\s*,\s*type\s*=\s*(\w+)\s*$", line.strip())
    if not m:
        raise ValueError("Invalid header line 1 format")
    return int(m.group(1)), int(m.group(2)), m.group(3)


def read_data_file(path: Path) -> tuple[int, int, str, str, np.ndarray]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if len(lines) < 3:
        raise ValueError("Data file must contain at least 3 lines")

    fs, n, dtype = parse_header(lines[0])
    desc = lines[1].lstrip("#").strip()
    values = np.asarray([int(line.strip(), 16) for line in lines[2:] if line.strip()], dtype=np.uint16)
    if values.size != n:
        print(f"Warning: header n={n}, actual data count={values.size}")
    return fs, n, dtype, desc, values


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
    return np.round((clipped + 1.0) * 65535.0 / 2.0).astype(np.uint16)


def validate_band(fs: int, passband: tuple[float, float], stopband: tuple[float, float]) -> None:
    p1, p2 = passband
    s1, s2 = stopband
    nyq = fs / 2.0

    if not (0.0 <= s1 < p1 < p2 < s2 < nyq):
        raise ValueError(
            "Band setting must satisfy 0 <= stop_low < pass_low < pass_high < stop_high < fs/2"
        )


def design_bandpass_windowed_sinc(
    fs: int,
    passband: tuple[float, float],
    num_taps: int,
) -> np.ndarray:
    p1, p2 = passband
    n = np.arange(num_taps, dtype=np.float64)
    m = (num_taps - 1) / 2.0

    # Ideal bandpass = ideal lowpass(p2) - ideal lowpass(p1)
    h2 = 2.0 * p2 / fs * np.sinc(2.0 * p2 / fs * (n - m))
    h1 = 2.0 * p1 / fs * np.sinc(2.0 * p1 / fs * (n - m))
    h = (h2 - h1) * np.hamming(num_taps)

    # Normalize gain at center frequency to ~1.
    f0 = (p1 + p2) / 2.0
    w0 = 2.0 * np.pi * f0 / fs
    resp_center = np.abs(np.sum(h * np.exp(-1j * w0 * n)))
    if resp_center > 1e-12:
        h = h / resp_center
    return h


def evaluate_taps(
    h: np.ndarray,
    fs: int,
    passband: tuple[float, float],
    stopband: tuple[float, float],
) -> float:
    nfft = 32768
    hspec = np.fft.rfft(h, n=nfft)
    freq = np.fft.rfftfreq(nfft, d=1.0 / fs)
    mag = np.abs(hspec)

    p1, p2 = passband
    s1, s2 = stopband

    stop_low = mag[freq <= s1]
    stop_high = mag[freq >= s2]
    pass_mag = mag[(freq >= p1) & (freq <= p2)]

    if pass_mag.size == 0:
        return float("inf")

    stop_peak = max(float(np.max(stop_low)) if stop_low.size else 0.0, float(np.max(stop_high)) if stop_high.size else 0.0)
    pass_ripple = float(np.max(np.abs(pass_mag - 1.0)))

    # Prefer strong stopband attenuation and small passband ripple.
    return 2.0 * stop_peak + pass_ripple


def auto_design_best_taps(
    fs: int,
    passband: tuple[float, float],
    stopband: tuple[float, float],
    min_taps: int,
    max_taps: int,
) -> tuple[np.ndarray, int, float]:
    if min_taps < 3:
        min_taps = 3
    if max_taps < min_taps:
        raise ValueError("MAX_TAPS must be >= MIN_TAPS")

    # Ensure odd tap counts for linear-phase type-I FIR.
    if min_taps % 2 == 0:
        min_taps += 1
    if max_taps % 2 == 0:
        max_taps -= 1

    best_h = None
    best_taps = -1
    best_cost = float("inf")

    for taps in range(min_taps, max_taps + 1, 2):
        h = design_bandpass_windowed_sinc(fs, passband, taps)
        cost = evaluate_taps(h, fs, passband, stopband)
        if cost < best_cost:
            best_h = h
            best_taps = taps
            best_cost = cost

    if best_h is None:
        raise RuntimeError("Failed to design FIR taps")
    return best_h, best_taps, best_cost


def apply_fir(signal: np.ndarray, taps: np.ndarray) -> np.ndarray:
    return np.convolve(signal, taps, mode="same")


def main() -> None:
    root = project_root()
    data_dir = root / "data"

    in_path = resolve_input_file(data_dir, INPUT_SIGNAL_NAME)
    input_fs, _, _, input_desc, raw_u16 = read_data_file(in_path)

    if input_fs != SAMPLE_RATE_HZ:
        print(
            f"Warning: header fs={input_fs} differs from SAMPLE_RATE_HZ={SAMPLE_RATE_HZ}. "
            f"Using SAMPLE_RATE_HZ for FIR design and output."
        )

    validate_band(SAMPLE_RATE_HZ, PASSBAND_START_HZ, STOPBAND_START_HZ)

    taps, tap_count, cost = auto_design_best_taps(
        SAMPLE_RATE_HZ,
        PASSBAND_START_HZ,
        STOPBAND_START_HZ,
        MIN_TAPS,
        MAX_TAPS,
    )

    x = u16_to_float(raw_u16)
    y = apply_fir(x, taps)
    y_u16 = float_to_u16(y)

    normalized_name = normalize_filename(in_path)
    out_name = f"fir_{normalized_name}"
    out_path = data_dir / out_name

    signal_kind = input_desc.split(",", 1)[0].strip() if input_desc else "baseband"
    desc = (
        f"{signal_kind} , fir_bandpass, input={normalized_name}, "
        f"pass_start=({PASSBAND_START_HZ[0]},{PASSBAND_START_HZ[1]}), "
        f"stop_start=({STOPBAND_START_HZ[0]},{STOPBAND_START_HZ[1]}), taps={tap_count}"
    )
    write_data_file(out_path, SAMPLE_RATE_HZ, y_u16, desc)

    print(f"Input : {in_path.name}")
    print(f"Output: {out_path.name}")
    print(f"Auto taps={tap_count}, objective={cost:.6f}")


if __name__ == "__main__":
    main()
