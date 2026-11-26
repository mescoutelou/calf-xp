###
 # File: xp.py                                                                 #
 # License: See LICENSE file                                                   #
 # Copyright (c) 2026 HerdWare                                                 #
 # -----                                                                       #
 # Created On: 2026-11-26 09:00:00 pm                                          #
 # Initial Author: Mathieu Escouteloup                                         #
 # Initial Email: mathieu.escouteloup@enseirb-matmeca.fr                       #
 # -----                                                                       #
 # Last Updated On: 2026-11-26 09:00:00 pm                                     #
 # Update Author: Mathieu Escouteloup                                          #
 # Update Email: mathieu.escouteloup@enseirb-matmeca.fr                        #
 # -----                                                                       #
 # Description: TP 2_2_spa: recover the secret exponent of a modular           #
 # exponentiation, bit by bit, by the power trace that follows the secret's    #
 # reference longer; then see that always-multiply does not stop this          #
 # comparative attack. Parts to complete: <TODO N> (see README.md).            #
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

# Commands of the program (sw/main/main.h): reference (secret exponent) and guess (host exponent)
CMD_REF = {False: b"K", True: b"k"}     # modexp, modexp_always
CMD_GUESS = {False: b"E", True: b"e"}

# Modulus (prime) of sw/main/modexp.c, bits of the exponent, and base sent (fixed, x < P)
P = 65521
EXP_BITS = 32
X = 12345

# Two samples per core cycle: an exponentiation lasts up to about 35000 cycles (always-multiply), the Husky stores
# at most 131070 samples per trace
ADC_MUL = 2
SAMPLES = 52000
# Traces averaged per capture: the divergence is well above the noise with a few
AVG_N = 8

# Divergence: first sample, past SKIP (the exponent is loaded there), where the distance to the reference averaged
# over the next WINDOW samples passes THRESHOLD. A forward average ignores the narrow spikes where the two exponent
# values differ in a register, and keeps only the sustained divergence of the computation. All in samples
SKIP = 400
WINDOW = 500
THRESHOLD = 0.006
# Smoothing of the distance curves on the plots only
SMOOTH = 20

# ******************************************************************************
# * BOARD
# ******************************************************************************
def exp_trace(uart, cmd, e, n=AVG_N):
  """Average n power traces of an exponentiation, and return the trace and the result y.

  IN: uart (cw312_a7_35t.Uart): program running, window set
  IN: cmd (bytes): command, b"K"/b"k" (secret exponent) or b"E"/b"e" (exponent e of the host)
  IN: e (int): exponent, ignored for b"K"/b"k"
  OUT: trace (np.ndarray): SAMPLES, averaged
  OUT: y (int): x^exponent mod P
  """

  secret = cmd in (b"K", b"k")
  data = cmd + X.to_bytes(4, "little") + (b"" if secret else e.to_bytes(4, "little"))
  acc = np.zeros(SAMPLES)
  answer = b"\0\0\0\0"
  for _ in range(n):
    trace, answer = sca.capture(uart, data, 4)
    acc += trace
  return acc / n, int.from_bytes(answer, "little")

# ******************************************************************************
# * STEP 1: THE DIVERGENCE
# ******************************************************************************
def divergence(trace, reference):
  """Sample where a trace departs from the reference: the first sample, past SKIP (the exponent is loaded there),
  where the distance to the reference, averaged over the next WINDOW samples, passes THRESHOLD. Two exponentiations with the
  same base and the same high bits run the same operations on the same values until the first bit that differs, so
  their traces coincide until that point.

  IN: trace (np.ndarray): SAMPLES
  IN: reference (np.ndarray): SAMPLES, the secret exponent
  OUT: sample (int | None): divergence sample, SAMPLES if never, None if not done
  """

  # <TODO 1> return the first sample past SKIP where the distance to the reference, averaged over the next WINDOW
  # samples, passes THRESHOLD (a forward average skips the narrow exponent-value spikes); SAMPLES if never, None here
  return None

def plot_bit(reference, guess0, guess1, bit, png_name):
  """Plot the distance of the two guesses (bit = 0, bit = 1) to the reference, and their divergence samples.

  IN: reference, guess0, guess1 (np.ndarray): SAMPLES
  IN: bit (int): bit attacked
  IN: png_name (str): file in trace/
  """

  fig, ax = plt.subplots(figsize=(14, 5))
  d0 = np.convolve(np.abs(guess0 - reference), np.ones(SMOOTH) / SMOOTH, mode="same")
  d1 = np.convolve(np.abs(guess1 - reference), np.ones(SMOOTH) / SMOOTH, mode="same")
  ax.plot(d0, color="C0", linewidth=0.5, label=f"bit {bit} = 0, diverges at {divergence(guess0, reference)}")
  ax.plot(d1, color="C3", linewidth=0.5, label=f"bit {bit} = 1, diverges at {divergence(guess1, reference)}")
  ax.axhline(THRESHOLD, color="gray", linestyle="--", linewidth=0.8, label="threshold")
  ax.set_xlabel("Samples after the rising edge of the trigger")
  ax.set_ylabel("Distance to the secret trace (ADC)")
  ax.set_title(f"Recovering bit {bit}: the guess that matches the secret longer is the right one")
  ax.legend(fontsize=9)
  ax.grid(alpha=0.3)
  fig.tight_layout()
  TRACE_DIR.mkdir(exist_ok=True)
  fig.savefig(TRACE_DIR / png_name, dpi=150)
  plt.close(fig)
  print(f"Plot: trace/{png_name}")

def step_divergence(uart, always):
  """Capture the secret reference and the two guesses of the most significant bit, find the divergence of each, and
  plot them.

  IN: uart (cw312_a7_35t.Uart)
  IN: always (bool): attack modexp_always (the 'k'/'e' commands) instead of modexp
  """

  reference, _ = exp_trace(uart, CMD_REF[always], 0)
  bit = EXP_BITS - 1
  guess0, _ = exp_trace(uart, CMD_GUESS[always], 0)
  guess1, _ = exp_trace(uart, CMD_GUESS[always], 1 << bit)
  d0 = divergence(guess0, reference)
  d1 = divergence(guess1, reference)
  if d0 is None:
    print("Step 1: complete divergence()")
    return
  value = 1 if d1 > d0 else 0
  print(f"Bit {bit}: guess 0 diverges at {d0}, guess 1 at {d1} -> bit {bit} = {value}")
  plot_bit(reference, guess0, guess1, bit, "bit_always.png" if always else "bit.png")
  if always:
    print("note: always-multiply did not remove the divergence: the value r still depends on the exponent bits, so "
          "the traces still part at the first wrong bit. Only blinding removes it (see README).")

# ******************************************************************************
# * STEP 2: RECOVER THE WHOLE EXPONENT
# ******************************************************************************
def recover_exponent(uart):
  """Recover the exponent bit by bit, from the most significant. The reference is the secret exponentiation. At each
  bit, two guesses share the bits already found and set the current bit to 0 or 1, the lower bits to 0; the guess
  that diverges from the reference later (matches longer) holds the right bit.

  IN: uart (cw312_a7_35t.Uart)
  OUT: exponent (int | None): the EXP_BITS bits found, None if not done
  """

  # <TODO 2> capture the reference (CMD_REF[False]), then for each bit from the most significant: two guesses that
  # share the bits found, with this bit at 0 and at 1 (CMD_GUESS[False]); set the bit when guess 1 diverges later.
  # Return the EXP_BITS bits (None here).
  return None

def step_recover(uart):
  """Recover the whole exponent, and check it against the result y of the secret exponentiation.

  IN: uart (cw312_a7_35t.Uart)
  """

  _, y = exp_trace(uart, CMD_REF[False], 0)
  exponent = recover_exponent(uart)
  if exponent is None:
    print("Step 2: complete recover_exponent()")
    return

  ok = pow(X, exponent, P) == y
  print(f"modexp: recovered exponent 0x{exponent:08x}, matches the secret result: {ok}")

# ******************************************************************************
# * MAIN
# ******************************************************************************
def run(ARGS):
  """Open a session, load the program, set the window, and run the step asked by the options."""

  try:
    image = build.image(build.build(PROG_DIR, "sw"))
  except RuntimeError as e:
    sys.exit(f"error: {e}")

  with cw312_a7_35t.session(XP_DIR, ARGS, cw312_a7_35t.BOOT_BAUD_DIV, ADC_MUL) as uart:
    try:
      print(f"Loading {len(image)} bytes at {uart.baud} baud...", flush=True)
      sca.load(uart, image)
      sca.capture_setup(uart, SAMPLES)
      if ARGS.always:
        step_divergence(uart, always=True)
      elif ARGS.recover:
        step_recover(uart)
      else:
        step_divergence(uart, always=False)
    except RuntimeError as e:
      sys.exit(f"error: {e}")

def main():
  """Show the divergence at the most significant bit, recover the whole exponent (--recover), attack always-multiply
  (--always), or print the progress."""

  parser = argparse.ArgumentParser(description="TP 2_2_spa")
  cw312_a7_35t.add_args(parser)
  parser.add_argument("--recover", action="store_true", help="Step 2: recover the whole exponent")
  parser.add_argument("--always", action="store_true", help="Step 3: attack modexp_always (always-multiply)")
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
