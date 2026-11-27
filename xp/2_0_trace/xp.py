###
 # File: xp.py                                                                 #
 # License: See LICENSE file                                                   #
 # Copyright (c) 2026 HerdWare                                                 #
 # -----                                                                       #
 # Created On: 2026-11-26 02:00:00 pm                                          #
 # Initial Author: Mathieu Escouteloup                                         #
 # Initial Email: mathieu.escouteloup@enseirb-matmeca.fr                       #
 # -----                                                                       #
 # Last Updated On: 2026-11-26 02:00:00 pm                                     #
 # Update Author: Mathieu Escouteloup                                          #
 # Update Email: mathieu.escouteloup@enseirb-matmeca.fr                        #
 # -----                                                                       #
 # Description: TP 2_0_trace, script to complete (see README.md). Builds the   #
 # program of sw/, loads it through the bootloader, then captures the power    #
 # traces of its blocks while the trigger (IO4) is high: one trace and their   #
 # average (steps 1 to 3), the noise of an average (step 4, --noise) and the   #
 # difference of the averages for two values of x (step 5, --diff). The plots  #
 # are in trace/.                                                              #
###
#!/usr/bin/env python3


import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

XP_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(XP_DIR.parents[1] / "implem" / "xilinx" / "src"))
sys.path.insert(0, str(XP_DIR.parents[1] / "sw" / "common"))
sys.path.insert(0, str(XP_DIR.parent))
import build
import cw312_a7_35t
import progress
import sca

# Directory of the files to complete, and of the traces
PROG_DIR = Path(__file__).resolve().parent
TRACE_DIR = PROG_DIR / "trace"

# Word sent to the program (default run and step 4)
X = 0x12345678
# Traces averaged (default run), captured for the noise (step 4) and per value of x (step 5)
MEAN_N = 50
NOISE_N = 1000
DIFF_N = 500
# Number of traces per average, for the noise (step 4)
NOISE_AVG = [1, 2, 5, 10, 20, 50, 100]
# Values of x compared (step 5): Hamming weight 0 and 32
DIFF_X = (0x00000000, 0xffffffff)

# Window of the captures, in samples from the rising edge of the trigger (sca.ADC_MUL per core cycle)
SAMPLES = None      # <TODO 1> cycles of the trigger high, times sca.ADC_MUL, with a margin
# Cycle of the start of each block, from the rising edge of the trigger (mean.png)
BLOCK_START = {     # <TODO 2> cycles read on trace/mean.png
  "A": None,
  "B": None,
  "C": None,
  "D": None,
  "end": None,
}

# ******************************************************************************
# * CAPTURE
# ******************************************************************************
def capture_n(uart, x_list):
  """Capture one trace per word sent to the program, and check that it sends the word back.

  IN: uart (cw312_a7_35t.Uart): program running, window set
  IN: x_list (list[int]): words sent, one trace each
  OUT: trace (np.ndarray): (len(x_list), SAMPLES)
  OUT: trig_n (int): samples of the trigger high, during the last capture
  """

  trace = np.zeros((len(x_list), SAMPLES))
  for t, x in enumerate(x_list):
    trace[t], answer = sca.capture(uart, x.to_bytes(4, "little"), 4)
    if int.from_bytes(answer, "little") != x:
      raise RuntimeError(f"x = 0x{x:08x}: the program sent back 0x{int.from_bytes(answer, 'little'):08x}")
    if (t + 1) % 100 == 0:
      print(f"  {t + 1}/{len(x_list)} traces", flush=True)
  return trace, sca.trigger_samples(uart)

def acquire(ARGS, name, x_list):
  """Capture the traces of a run, or read them back from trace/<name>.npz with --reuse. The program is built, then
  loaded through the bootloader at each capture.

  IN: ARGS (argparse.Namespace): options of main
  IN: name (str): name of the traces, in trace/
  IN: x_list (list[int]): words sent, one trace each
  OUT: trace (np.ndarray): (len(x_list), SAMPLES)
  OUT: x (np.ndarray): words sent
  """

  npz_file = TRACE_DIR / f"{name}.npz"
  if ARGS.reuse:
    if not npz_file.exists():
      sys.exit(f"error: {npz_file} not found, capture first (without --reuse)")
    data = np.load(npz_file)
    print(f"Traces read back from {npz_file.relative_to(PROG_DIR)}: {data['trace'].shape[0]}")
    return data["trace"], data["x"]

  if SAMPLES is None:
    sys.exit("Step 1: set SAMPLES, the window of the captures")
  try:
    image = build.image(build.build(PROG_DIR, "sw"))
  except RuntimeError as e:
    sys.exit(f"error: {e}")

  with cw312_a7_35t.session(XP_DIR, ARGS, cw312_a7_35t.BOOT_BAUD_DIV, sca.ADC_MUL) as uart:
    try:
      print(f"Loading {len(image)} bytes at {uart.baud} baud...", flush=True)
      sca.load(uart, image)
      sca.capture_setup(uart, SAMPLES)
      print(f"Capturing {len(x_list)} traces of {SAMPLES} samples...", flush=True)
      trace, trig_n = capture_n(uart, x_list)
    except RuntimeError as e:
      sys.exit(f"error: {e}")

  # The window must cover the trigger high
  print(f"Trigger high: {trig_n} samples, {trig_n / sca.ADC_MUL:.0f} cycles; window: {SAMPLES} samples, "
        f"{SAMPLES / sca.ADC_MUL:.0f} cycles" + (" (too short)" if SAMPLES < trig_n else ""))
  if sca.clipped(trace):
    print("warning: the traces reach the limits of the ADC (clipped)")

  TRACE_DIR.mkdir(exist_ok=True)
  np.savez(npz_file, trace=trace, x=np.array(x_list, dtype=np.uint32), trig_n=trig_n)
  return trace, np.array(x_list, dtype=np.uint32)

# ******************************************************************************
# * PLOT
# ******************************************************************************
def plot_blocks(ax):
  """Draw the start of each block (BLOCK_START) on a plot whose x axis is in core cycles.

  IN: ax (matplotlib Axes)
  """

  for name, cycle in BLOCK_START.items():
    if cycle is not None:
      ax.axvline(cycle, color="gray", linestyle="--", linewidth=0.8)
      ax.text(cycle, 1.0, f" {name}", transform=ax.get_xaxis_transform(), va="top", fontsize=8)

def plot(png_name, curve_list, title, ylabel, band=None):
  """Plot curves against the core cycles from the rising edge of the trigger, with the blocks, in trace/.

  IN: png_name (str): file name in trace/
  IN: curve_list (list[tuple[np.ndarray, str]]): curves and their labels
  IN: title (str)
  IN: ylabel (str)
  IN: band (np.ndarray | None): +/- band drawn around 0, e.g. the noise level
  """

  fig, ax = plt.subplots(figsize=(14, 5))
  x = sca.cycle_axis(len(curve_list[0][0]))
  if band is not None:
    ax.fill_between(x, -band, band, color="gray", alpha=0.3, label="noise threshold")
  for curve, label in curve_list:
    ax.plot(x, curve, linewidth=0.8, label=label)
  plot_blocks(ax)
  ax.set_xlabel("Core cycles after the rising edge of the trigger")
  ax.set_ylabel(ylabel)
  ax.set_title(title)
  ax.legend(fontsize=8, loc="lower right")
  ax.grid(alpha=0.3)
  fig.tight_layout()
  TRACE_DIR.mkdir(exist_ok=True)
  fig.savefig(TRACE_DIR / png_name, dpi=150)
  plt.close(fig)
  print(f"Plot: trace/{png_name}")

# ******************************************************************************
# * STEPS 1 TO 3: BLOCKS
# ******************************************************************************
def blocks(ARGS):
  """Capture traces of the same word, then plot one of them and their average, with the blocks.

  IN: ARGS (argparse.Namespace): options of main
  """

  trace, _ = acquire(ARGS, "mean", [ARGS.x] * ARGS.n)
  plot("single.png", [(trace[0], "one trace")], f"One trace, x = 0x{ARGS.x:08x}", "Power (ADC)")
  plot("mean.png", [(trace.mean(axis=0), f"average of {len(trace)} traces")],
       f"Average of {len(trace)} traces, x = 0x{ARGS.x:08x}", "Power (ADC)")
  if all(cycle is None for cycle in BLOCK_START.values()):
    print("Step 2: set BLOCK_START, the cycles of the blocks read on trace/mean.png")

# ******************************************************************************
# * STEP 4: NOISE
# ******************************************************************************
def noise_of_mean(trace, n):
  """Measure the noise of an average of n traces of the same operation: the traces are split in groups of n, each
  group is averaged, then the standard deviation between the averages is computed at each sample, and averaged
  over the samples.

  IN: trace (np.ndarray): (N, samples), same operation, N >= 2 * n
  IN: n (int): traces per average
  OUT: noise (float | None): None if not done
  """

  # <TODO 4> groups of n traces, standard deviation of their averages
  return None

def noise(ARGS):
  """Capture traces of the same word, then compare the noise of an average of n traces with sigma / sqrt(n).

  IN: ARGS (argparse.Namespace): options of main
  """

  trace, _ = acquire(ARGS, "noise", [ARGS.x] * ARGS.n)
  n_list = [n for n in NOISE_AVG if 2 * n <= len(trace)]
  measured = [noise_of_mean(trace, n) for n in n_list]
  if measured[0] is None:
    print("Step 4: complete noise_of_mean()")
    return

  sigma = measured[0]
  print(f"{'n':>5}  {'noise':>10}  {'sigma/sqrt(n)':>13}")
  for n, m in zip(n_list, measured):
    print(f"{n:>5}  {m:>10.6f}  {sigma / np.sqrt(n):>13.6f}")

  fig, ax = plt.subplots(figsize=(7, 5))
  ax.loglog(n_list, measured, "o-", label="measured")
  ax.loglog(n_list, [sigma / np.sqrt(n) for n in n_list], "--", label="sigma / sqrt(n)")
  ax.set_xlabel("Traces per average (n)")
  ax.set_ylabel("Noise of the average (ADC, standard deviation)")
  ax.set_title(f"Noise of an average, {len(trace)} traces of x = 0x{ARGS.x:08x}")
  ax.legend()
  ax.grid(alpha=0.3, which="both")
  fig.tight_layout()
  TRACE_DIR.mkdir(exist_ok=True)
  fig.savefig(TRACE_DIR / "noise.png", dpi=150)
  plt.close(fig)
  print("Plot: trace/noise.png")

# ******************************************************************************
# * STEP 5: DEPENDENCE ON THE DATA
# ******************************************************************************
def diff(trace_0, trace_1):
  """Compare the averages of two sets of traces: their difference at each sample, and the threshold above which it
  is not explained by the noise, 3 standard deviations of the difference of two averages.

  IN: trace_0 (np.ndarray): (N0, samples)
  IN: trace_1 (np.ndarray): (N1, samples)
  OUT: d (np.ndarray | None): average of trace_1 minus average of trace_0, None if not done
  OUT: threshold (np.ndarray | None): at each sample
  """

  # <TODO 5> difference of the averages, and 3 standard deviations of this difference
  return None, None

def block_of(cycle):
  """Return the block a cycle is in, from BLOCK_START.

  IN: cycle (float)
  OUT: name (str): "before" if before the first block
  """

  name = "before"
  for n, c in sorted(((n, c) for n, c in BLOCK_START.items() if c is not None), key=lambda b: b[1]):
    if cycle >= c:
      name = n
  return name

def dependence(ARGS):
  """Capture traces of two words of Hamming weight 0 and 32, in a random order, then show where their averages
  differ more than the noise.

  IN: ARGS (argparse.Namespace): options of main
  """

  order = np.random.default_rng().permutation(np.repeat([0, 1], ARGS.n))
  trace, x = acquire(ARGS, "diff", [DIFF_X[o] for o in order])
  trace_0 = trace[x == DIFF_X[0]]
  trace_1 = trace[x == DIFF_X[1]]
  d, threshold = diff(trace_0, trace_1)
  if d is None:
    print("Step 5: complete diff()")
    return

  above = np.abs(d) > threshold
  cycle = sca.cycle_axis(len(d))
  print(f"Samples above the threshold: {above.sum()}/{len(d)}")
  for name in dict.fromkeys(["before"] + list(BLOCK_START)):
    in_block = np.array([block_of(c) == name for c in cycle])
    if in_block.any():
      print(f"  {name:>6}: {(above & in_block).sum():>4}/{in_block.sum()} samples, "
            f"max |difference| = {np.abs(d[in_block]).max():.5f}")
  sigma = np.sqrt((trace_0.var(axis=0, ddof=1) + trace_1.var(axis=0, ddof=1)) / 2).mean()
  print(f"Noise of one trace: {sigma:.5f}, max |difference| / noise = {np.abs(d).max() / sigma:.1f}")

  plot("diff.png", [(d, f"x = 0x{DIFF_X[1]:08x} minus x = 0x{DIFF_X[0]:08x}")],
       f"Difference of the averages, {len(trace_0)} + {len(trace_1)} traces", "Power difference (ADC)", threshold)

# ******************************************************************************
# * MAIN
# ******************************************************************************
def main():
  """Capture and plot the traces of the blocks, the noise of an average or the dependence on the data, or print the
  progress, given the options of the command line.
  """

  parser = argparse.ArgumentParser(description="TP 2_0_trace")
  cw312_a7_35t.add_args(parser)
  parser.add_argument("-x", type=lambda v: int(v, 0) & 0xffffffff, default=X,
                      help=f"Word sent to the program (default: 0x{X:08x})")
  parser.add_argument("-n", type=int, help=f"Traces captured (default: {MEAN_N}, --noise: {NOISE_N}, "
                      f"--diff: {DIFF_N} per value)")
  parser.add_argument("--noise", action="store_true", help="Step 4: noise of an average of n traces")
  parser.add_argument("--diff", action="store_true", help="Step 5: difference of the averages for two values of x")
  parser.add_argument("--reuse", action="store_true", help="Read the traces of the last capture back (trace/*.npz)")
  parser.add_argument("--progress", action="store_true", help="Print the progress (TODO and DONE markers) and exit")

  ARGS = parser.parse_args()
  if (ARGS.noise or ARGS.diff) and ARGS.n is not None and ARGS.n < 2:
    parser.error("--noise and --diff need -n 2 or more: a standard deviation takes at least 2 traces")

  if ARGS.progress:
    progress.show(PROG_DIR)
    return

  try:
    if ARGS.noise:
      ARGS.n = ARGS.n or NOISE_N
      noise(ARGS)
    elif ARGS.diff:
      ARGS.n = ARGS.n or DIFF_N
      dependence(ARGS)
    else:
      ARGS.n = ARGS.n or MEAN_N
      blocks(ARGS)
  finally:
    progress.summary(PROG_DIR)

if __name__ == "__main__":
  main()
