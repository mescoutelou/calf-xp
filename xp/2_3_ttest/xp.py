###
 # File: xp.py                                                                 #
 # License: See LICENSE file                                                   #
 # Copyright (c) 2026 HerdWare                                                 #
 # -----                                                                       #
 # Created On: 2026-11-26 10:00:00 pm                                          #
 # Initial Author: Mathieu Escouteloup                                         #
 # Initial Email: mathieu.escouteloup@enseirb-matmeca.fr                       #
 # -----                                                                       #
 # Last Updated On: 2026-11-27 09:00:00 am                                     #
 # Update Author: Mathieu Escouteloup                                          #
 # Update Email: mathieu.escouteloup@enseirb-matmeca.fr                        #
 # -----                                                                       #
 # Description: TP 2_3_ttest: the fixed-vs-random t-test (TVLA) on the three    #
 # unprotected gadgets (XOR, AND, OR) detects a leak; a random-vs-random       #
 # control validates it; a specific t-test targets one bit of an intermediate. #
 # Parts to complete: <TODO N> (see README.md).                                #
###
#!/usr/bin/env python3


import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# Student directory: bitstream
XP_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(XP_DIR.parents[1] / "implem" / "xilinx" / "src"))
sys.path.insert(0, str(XP_DIR.parents[1] / "sw" / "common"))
sys.path.insert(0, str(XP_DIR.parent))
import build
import cw312_a7_35t
import progress
import sca

# Directory of the files to complete, and of the plots
PROG_DIR = Path(__file__).resolve().parent
TRACE_DIR = PROG_DIR / "trace"

# Gadgets: command of the program (main.h), operation, and name
GADGET = {
  "xor": (b"X", lambda a, b: a ^ b, "XOR"),
  "and": (b"A", lambda a, b: a & b, "AND"),
  "or":  (b"O", lambda a, b: a | b, "OR"),
}

# Operands of the fixed class (the first digits of pi, as in the TVLA papers)
A_FIX = 0x3243f6a8
B_FIX = 0x885a308d

# Window of the captures, and traces per class (the t-test uses single traces, not averages)
SAMPLES = 200
N = 2000
# Above this |t|, the two classes differ: a leak is detected (TVLA threshold)
THRESHOLD = 4.5

# ******************************************************************************
# * BOARD
# ******************************************************************************
def gadget_trace(uart, cmd, op, a, b):
  """Capture one power trace of a gadget on (a, b), and check the result.

  IN: uart (cw312_a7_35t.Uart): program running, window set
  IN: cmd (bytes): command of the gadget
  IN: op (callable): operation, to check the result
  IN: a, b (int): operands
  OUT: trace (np.ndarray): SAMPLES
  OUT: ok (bool): the result is op(a, b)
  """

  data = cmd + int(a).to_bytes(4, "little") + int(b).to_bytes(4, "little")
  trace, answer = sca.capture(uart, data, 4)
  return trace, int.from_bytes(answer, "little") == (op(a, b) & 0xffffffff)

def random_pair(rng):
  """A random pair of 32-bit operands."""

  return int(rng.integers(0, 2 ** 32)), int(rng.integers(0, 2 ** 32))

def acquire(uart, cmd, op, n, control=False):
  """Capture n traces of two classes, in a random (interleaved) order. Class 1 is always a fresh random pair; class
  0 is the fixed pair (A_FIX, B_FIX), or a random pair when control. Interleaving the two classes, instead of all of
  one then all of the other, keeps a slow drift of the bench from looking like a difference between the classes.

  IN: uart (cw312_a7_35t.Uart)
  IN: cmd (bytes), op (callable): the gadget
  IN: n (int): traces per class
  IN: control (bool): class 0 random too (random-vs-random, no real difference)
  OUT: group0 (np.ndarray): (n, SAMPLES)
  OUT: group1 (np.ndarray): (n, SAMPLES)
  OUT: ok (bool): the gadget result was correct on every trace
  """

  rng = np.random.default_rng()
  group0 = np.zeros((n, SAMPLES))
  group1 = np.zeros((n, SAMPLES))
  ok = True
  i0 = i1 = 0

  # <TODO 1> capture the two classes in a random (interleaved) order and fill group0, group1 (and keep ok, the
  # result check of every trace): for a random order of n zeros and n ones, class 0 is (A_FIX, B_FIX) (or a random
  # pair when control), class 1 a random pair. Use gadget_trace(uart, cmd, op, a, b). Return None, None, False here.
  _ = (i0, i1, ok)
  return None, None, False

def acquire_random(uart, cmd, op, n):
  """Capture n traces of random pairs on a gadget, and keep the operands (for the specific t-test).

  IN: uart (cw312_a7_35t.Uart)
  IN: cmd (bytes), op (callable): the gadget
  IN: n (int): traces
  OUT: traces (np.ndarray): (n, SAMPLES)
  OUT: a, b (np.ndarray): operands of each trace
  """

  rng = np.random.default_rng()
  traces = np.zeros((n, SAMPLES))
  a = np.zeros(n, dtype=np.uint32)
  b = np.zeros(n, dtype=np.uint32)
  for i in range(n):
    a[i], b[i] = random_pair(rng)
    traces[i], _ = gadget_trace(uart, cmd, op, int(a[i]), int(b[i]))
  return traces, a, b

# ******************************************************************************
# * T-TEST
# ******************************************************************************
def t_test(group0, group1):
  """Welch's t-test between two sets of traces, at each sample: the difference of the means over the pooled
  uncertainty. |t| above THRESHOLD means the two sets differ there, so the consumption depends on what changes
  between the classes.

  IN: group0 (np.ndarray): (n0, SAMPLES)
  IN: group1 (np.ndarray): (n1, SAMPLES)
  OUT: t (np.ndarray | None): t value at each sample, None if not done
  """

  # <TODO 2> Welch's t at each sample: difference of the two means divided by the pooled standard error
  # sqrt(var0/n0 + var1/n1) (ddof=1 for the variances). None while not done.
  return None

def partition(traces, a, b, bit):
  """Split traces by one bit of the intermediate value a XOR b: those where the bit is 0, those where it is 1. A
  t-test between the two says whether the consumption depends on that specific bit (a specific t-test), instead of
  on the whole input (the non-specific fixed-vs-random t-test).

  IN: traces (np.ndarray): (n, SAMPLES)
  IN: a, b (np.ndarray): operands of each trace
  IN: bit (int): bit of a XOR b
  OUT: group0 (np.ndarray): traces where the bit is 0
  OUT: group1 (np.ndarray): traces where the bit is 1
  """

  # <TODO 3> split traces by the chosen bit of the intermediate a ^ b (those with the bit 0, those with it 1)
  return None, None

# ******************************************************************************
# * PLOT
# ******************************************************************************
def plot_t(t, title, png_name):
  """Plot a t-test curve with the +/- THRESHOLD band."""

  fig, ax = plt.subplots(figsize=(14, 5))
  ax.axhspan(-THRESHOLD, THRESHOLD, color="gray", alpha=0.2, label=f"|t| < {THRESHOLD} (no leak detected)")
  ax.plot(sca.cycle_axis(len(t)), t, linewidth=0.7)
  ax.set_xlabel("Core cycles after the rising edge of the trigger")
  ax.set_ylabel("t value")
  ax.set_title(title)
  ax.legend(fontsize=9)
  ax.grid(alpha=0.3)
  fig.tight_layout()
  TRACE_DIR.mkdir(exist_ok=True)
  fig.savefig(TRACE_DIR / png_name, dpi=150)
  plt.close(fig)
  print(f"Plot: trace/{png_name}")

# ******************************************************************************
# * STEPS
# ******************************************************************************
def step_detect(uart, which, control):
  """Non-specific t-test on one gadget: fixed-vs-random (the leak is detected) or random-vs-random (the control).
  Also, for the leak, how |t| grows with the number of traces.

  IN: uart (cw312_a7_35t.Uart)
  IN: which (str): key of GADGET
  IN: control (bool): random-vs-random
  """

  cmd, op, name = GADGET[which]
  kind = f"{name} random-vs-random (control)" if control else f"{name} fixed-vs-random"
  group0, group1, ok = acquire(uart, cmd, op, N, control)
  if group0 is None:
    print("Step 1: complete acquire()")
    return
  if not ok:
    print(f"{name}: the gadget result is wrong (bitstream or command mismatch)")
    return

  # Step 1 result: the two classes already differ on average (as in 2_0), but is the gap bigger than the noise?
  diff = np.abs(group1.mean(axis=0) - group0.mean(axis=0)).max()
  print(f"{kind}: {N} traces per class, difference of means up to {diff:.4f} ADC")

  t = t_test(group0, group1)
  if t is None:
    print("Step 2: complete t_test()")
    return
  peak = np.abs(t).max()
  print(f"  max |t| = {peak:.1f} ({'leak detected' if peak > THRESHOLD else 'no leak detected'}, threshold {THRESHOLD})")
  if not control:
    for n in (100, 500, N):
      print(f"    {n:>5} traces per class: max |t| = {np.abs(t_test(group0[:n], group1[:n])).max():.1f}")
  plot_t(t, f"Non-specific t-test, {kind}, {N} traces per class",
         f"{which}_control.png" if control else f"{which}.png")

def step_specific(uart):
  """Specific t-test: on the XOR gadget, split random traces by one bit of a XOR b (its result), and t-test the two
  groups, to confirm the leak of that specific intermediate bit.

  IN: uart (cw312_a7_35t.Uart)
  """

  bit = 0
  cmd, op, name = GADGET["xor"]
  traces, a, b = acquire_random(uart, cmd, op, 2 * N)
  group0, group1 = partition(traces, a, b, bit)
  if group0 is None:
    print("Step 3: complete partition()")
    return
  t = t_test(group0, group1)
  if t is None:
    print("Step 2: complete t_test()")
    return

  peak = np.abs(t).max()
  print(f"specific t-test on bit {bit} of a^b ({name} gadget): {len(group0)} + {len(group1)} traces, "
        f"max |t| = {peak:.1f} ({'leak of this bit detected' if peak > THRESHOLD else 'not detected'})")
  plot_t(t, f"Specific t-test on bit {bit} of a^b, {len(traces)} random traces", "specific.png")

# ******************************************************************************
# * MAIN
# ******************************************************************************
def run(ARGS):
  """Open a session, load the program, set the window, and run the step asked by the options."""

  try:
    image = build.image(build.build(PROG_DIR, "sw"))
  except RuntimeError as e:
    sys.exit(f"error: {e}")

  which = [k for k in ("xor", "and", "or") if getattr(ARGS, k)] or ["xor", "and", "or"]
  with cw312_a7_35t.session(XP_DIR, ARGS, cw312_a7_35t.BOOT_BAUD_DIV, sca.ADC_MUL) as uart:
    try:
      print(f"Loading {len(image)} bytes at {uart.baud} baud...", flush=True)
      sca.load(uart, image)
      sca.capture_setup(uart, SAMPLES)
      if ARGS.specific:
        step_specific(uart)
      else:
        for w in which:
          step_detect(uart, w, ARGS.control)
    except RuntimeError as e:
      sys.exit(f"error: {e}")

def main():
  """Run the fixed-vs-random t-test on the gadgets (all, or --xor/--and/--or), the random-vs-random control
  (--control), or the specific t-test (--specific), or print the progress."""

  parser = argparse.ArgumentParser(description="TP 2_3_ttest")
  cw312_a7_35t.add_args(parser)
  parser.add_argument("--xor", action="store_true", help="only the XOR gadget")
  parser.add_argument("--and", dest="and", action="store_true", help="only the AND gadget")
  parser.add_argument("--or", dest="or", action="store_true", help="only the OR gadget")
  parser.add_argument("--control", action="store_true", help="Step 2: random-vs-random control (no leak expected)")
  parser.add_argument("--specific", action="store_true", help="Step 3: specific t-test on one bit of a^b (XOR gadget)")
  parser.add_argument("--progress", action="store_true", help="Print the progress (TODO and DONE markers) and exit")

  ARGS = parser.parse_args()
  if ARGS.specific and (getattr(ARGS, "and") or getattr(ARGS, "or") or ARGS.control):
    parser.error("--specific is on the XOR gadget only: --and, --or and --control do not apply")

  if ARGS.progress:
    progress.show(PROG_DIR)
    return

  try:
    run(ARGS)
  finally:
    progress.summary(PROG_DIR)

if __name__ == "__main__":
  main()
