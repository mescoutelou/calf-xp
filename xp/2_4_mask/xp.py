###
 # File: xp.py                                                                 #
 # License: See LICENSE file                                                   #
 # Copyright (c) 2026 HerdWare                                                 #
 # -----                                                                       #
 # Created On: 2026-11-26 11:00:00 pm                                          #
 # Initial Author: Mathieu Escouteloup                                         #
 # Initial Email: mathieu.escouteloup@enseirb-matmeca.fr                       #
 # -----                                                                       #
 # Last Updated On: 2026-11-26 11:00:00 pm                                     #
 # Update Author: Mathieu Escouteloup                                          #
 # Update Email: mathieu.escouteloup@enseirb-matmeca.fr                        #
 # -----                                                                       #
 # Description: TP 2_4_mask: the first-order t-test on the masked gadgets you    #
 # write in sw/main/mask.c (XOR, AND, OR) must pass, while the broken AND (no   #
 # fresh mask) leaks. The parts to complete are in mask.c. See README.md.      #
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

# Gadgets: command of the program (main.h), unmasked operation, and name
GADGET = {
  "xor":    (b"X", lambda a, b: a ^ b, "masked XOR"),
  "and":    (b"A", lambda a, b: a & b, "masked AND (ISW)"),
  "or":     (b"O", lambda a, b: a | b, "masked OR"),
  "broken": (b"a", lambda a, b: a & b, "broken AND (no fresh mask)"),
}

# Secret operands of the fixed class (pi digits)
A_FIX = 0x3243f6a8
B_FIX = 0x885a308d

# Window, traces per class, and the TVLA threshold
SAMPLES = 500
N = 2000
THRESHOLD = 4.5

# ******************************************************************************
# * BOARD
# ******************************************************************************
def share(rng, value):
  """Split a value in two boolean shares value0, value1 with value0 ^ value1 = value, value0 fresh random."""

  value0 = int(rng.integers(0, 2 ** 32))
  return value0, value0 ^ value

def gadget_trace(uart, cmd, op, a, b, rng):
  """Capture one trace of a masked gadget on fresh shares of a and b, and check the result shares recombine to the
  unmasked operation.

  IN: uart (cw312_a7_35t.Uart): program running, window set
  IN: cmd (bytes): command of the gadget
  IN: op (callable): unmasked operation, to check the result
  IN: a, b (int): secret operands
  IN: rng (np.random.Generator)
  OUT: trace (np.ndarray): SAMPLES
  OUT: ok (bool): the result shares recombine to op(a, b)
  """

  a0, a1 = share(rng, a)
  b0, b1 = share(rng, b)
  r = int(rng.integers(0, 2 ** 32))
  data = cmd + b"".join(int(w).to_bytes(4, "little") for w in (a0, a1, b0, b1, r))
  trace, answer = sca.capture(uart, data, 8)
  c0 = int.from_bytes(answer[:4], "little")
  c1 = int.from_bytes(answer[4:], "little")
  return trace, (c0 ^ c1) == (op(a, b) & 0xffffffff)

def acquire(uart, cmd, op, n):
  """Capture n traces of a fixed secret and n of a random secret, interleaved, each with fresh shares (so the shares
  are random in both classes). Also tell whether every gadget result was correct.

  IN: uart (cw312_a7_35t.Uart)
  IN: cmd (bytes), op (callable): the gadget
  IN: n (int): traces per class
  OUT: group0, group1 (np.ndarray): (n, SAMPLES), fixed and random secret
  OUT: ok (bool): the gadget is correct on every trace
  """

  rng = np.random.default_rng()
  group0 = np.zeros((n, SAMPLES))
  group1 = np.zeros((n, SAMPLES))
  ok = True
  i0 = i1 = 0
  for k in rng.permutation(np.repeat([0, 1], n)):
    if k == 0:
      group0[i0], good = gadget_trace(uart, cmd, op, A_FIX, B_FIX, rng)
      i0 += 1
    else:
      a = int(rng.integers(0, 2 ** 32))
      b = int(rng.integers(0, 2 ** 32))
      group1[i1], good = gadget_trace(uart, cmd, op, a, b, rng)
      i1 += 1
    ok = ok and good
  return group0, group1, ok

def t_test(group0, group1):
  """Welch's t-test between two sets of traces, at each sample (as in 2_3)."""

  m0, m1 = group0.mean(axis=0), group1.mean(axis=0)
  v0, v1 = group0.var(axis=0, ddof=1), group1.var(axis=0, ddof=1)
  return (m0 - m1) / np.sqrt(v0 / len(group0) + v1 / len(group1))

# ******************************************************************************
# * STEP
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

def step_gadget(uart, which):
  """Run the first-order t-test on one gadget: it passes (|t| < THRESHOLD) for a correct masking, and detects a leak
  for the broken AND.

  IN: uart (cw312_a7_35t.Uart)
  IN: which (str): key of GADGET
  """

  cmd, op, name = GADGET[which]
  group0, group1, ok = acquire(uart, cmd, op, N)
  if not ok:
    print(f"{name}: the gadget is wrong or not implemented yet (result shares do not recombine)")
    return

  t = t_test(group0, group1)
  peak = np.abs(t).max()
  print(f"{name}: {N} traces per class, max |t| = {peak:.1f} "
        f"({'LEAK detected' if peak > THRESHOLD else 'no leak, masking holds'}, threshold {THRESHOLD})")
  plot_t(t, f"First-order t-test, {name}, {N} traces per class", f"{which}.png")

# ******************************************************************************
# * MAIN
# ******************************************************************************
def run(ARGS):
  """Open a session, load the program, set the window, and run the gadget(s) asked."""

  try:
    image = build.image(build.build(PROG_DIR, "sw"))
  except RuntimeError as e:
    sys.exit(f"error: {e}")

  which = [k for k in ("xor", "and", "or", "broken") if getattr(ARGS, k)] or ["xor", "and", "or"]
  with cw312_a7_35t.session(XP_DIR, ARGS, cw312_a7_35t.BOOT_BAUD_DIV, sca.ADC_MUL) as uart:
    try:
      print(f"Loading {len(image)} bytes at {uart.baud} baud...", flush=True)
      sca.load(uart, image)
      sca.capture_setup(uart, SAMPLES)
      for w in which:
        step_gadget(uart, w)
    except RuntimeError as e:
      sys.exit(f"error: {e}")

def main():
  """Run the first-order t-test on the masked gadgets (all, or --xor/--and/--or), or the broken AND (--broken), or
  print the progress."""

  parser = argparse.ArgumentParser(description="TP 2_4_mask")
  cw312_a7_35t.add_args(parser)
  parser.add_argument("--xor", action="store_true", help="Step 1: masked XOR")
  parser.add_argument("--and", dest="and", action="store_true", help="Step 2: masked AND (ISW)")
  parser.add_argument("--or", dest="or", action="store_true", help="Step 3: masked OR")
  parser.add_argument("--broken", action="store_true", help="The broken AND without a fresh mask (it leaks)")
  parser.add_argument("--progress", action="store_true", help="Print the progress (TODO and DONE markers) and exit")

  ARGS = parser.parse_args()

  if ARGS.progress:
    progress.show(PROG_DIR)
    return

  try:
    run(ARGS)
  finally:
    progress.summary(PROG_DIR)

if __name__ == "__main__":
  main()
