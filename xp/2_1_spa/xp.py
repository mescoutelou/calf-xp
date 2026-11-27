###
 # File: xp.py                                                                 #
 # License: See LICENSE file                                                   #
 # Copyright (c) 2026 HerdWare                                                 #
 # -----                                                                       #
 # Created On: 2026-11-26 06:00:00 pm                                          #
 # Initial Author: Mathieu Escouteloup                                         #
 # Initial Email: mathieu.escouteloup@enseirb-matmeca.fr                       #
 # -----                                                                       #
 # Last Updated On: 2026-11-26 08:00:00 pm                                     #
 # Update Author: Mathieu Escouteloup                                          #
 # Update Email: mathieu.escouteloup@enseirb-matmeca.fr                        #
 # -----                                                                       #
 # Description: TP 2_1_spa: recover a password from the power traces of        #
 # password_check (early exit). At each position, the character whose trace    #
 # stands out is the right one; the constant-flow password_check_ct removes    #
 # the leak. Parts to complete: <TODO N> (see README.md).                      #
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

# Commands of the program (sw/main/main.h)
CMD_PASS = {False: b"P", True: b"p"}    # password_check, password_check_ct

# The password has PASS_LEN characters, each one of CHARSET (what the attacker tries per position)
PASS_LEN = 8
CHARSET = "abcdefghijklmnopqrstuvwxyz0123456789"
# Filler of the positions not found yet (any character of the set)
FILLER = ord(CHARSET[0])

# Window of the captures: about a thousand samples cover the whole check (sca.ADC_MUL samples per cycle)
SAMPLES = 1100
# Traces averaged per candidate: the trace of the right character stands out well above the noise
AVG_N = 10

# Set by main: attack password_check_ct (constant flow) instead of password_check
CONSTANT_TIME = False

# ******************************************************************************
# * BOARD
# ******************************************************************************
def pass_trace(uart, guess, n=AVG_N):
  """Average n power traces of the password check for a guess, and return the trace and the answer of the program.

  IN: uart (cw312_a7_35t.Uart): program running, window set
  IN: guess (sequence[int]): PASS_LEN character codes
  IN: n (int): traces averaged
  OUT: trace (np.ndarray): SAMPLES, averaged
  OUT: ok (int): 1 if the guess is the password, 0 otherwise
  """

  acc = np.zeros(SAMPLES)
  ok = 0
  for _ in range(n):
    trace, answer = sca.capture(uart, CMD_PASS[CONSTANT_TIME] + bytes(guess), 1)
    acc += trace
    ok = answer[0]
  return acc / n, ok

def candidate_traces(uart, prefix):
  """Capture one averaged trace per character of CHARSET at the next position, after a known prefix, the rest filled
  with FILLER. Also return the character that makes the program accept the guess, if any.

  IN: uart (cw312_a7_35t.Uart)
  IN: prefix (list[int]): character codes already found
  OUT: traces (np.ndarray): (len(CHARSET), SAMPLES)
  OUT: accepted (int | None): index in CHARSET of the character accepted as the whole password, or None
  """

  i = len(prefix)
  traces = np.zeros((len(CHARSET), SAMPLES))
  accepted = None
  for c, ch in enumerate(CHARSET):
    guess = prefix + [ord(ch)] + [FILLER] * (PASS_LEN - i - 1)
    traces[c], ok = pass_trace(uart, guess)
    if ok:
      accepted = c
  return traces, accepted

# ******************************************************************************
# * STEP 1: THE DISTINGUISHER
# ******************************************************************************
def outlier(traces):
  """Index of the trace that stands out from the others. The wrong characters all stop the check at the same
  comparison, so their traces are alike; the right character runs one comparison more and its trace departs from
  them. The one farthest from the median trace (summed over the samples) is the right character.

  IN: traces (np.ndarray): (n, SAMPLES), one averaged trace per candidate
  OUT: index (int | None): row of the standing-out trace, None if not done
  """

  # <TODO 1> return the row of the trace farthest from the median trace (summed over the samples); None here
  return None

def plot_candidates(traces, winner, position, png_name):
  """Plot the candidate traces of a position, the standing-out one in front, with the others behind.

  IN: traces (np.ndarray): (len(CHARSET), SAMPLES)
  IN: winner (int): index of the standing-out candidate
  IN: position (int): position attacked
  IN: png_name (str): file in trace/
  """

  fig, ax = plt.subplots(figsize=(14, 5))
  x = sca.cycle_axis(SAMPLES)
  for c in range(len(CHARSET)):
    if c != winner:
      ax.plot(x, traces[c], color="0.75", linewidth=0.4)
  ax.plot(x, traces[winner], color="C3", linewidth=1.0, label=f"'{CHARSET[winner]}' (stands out)")
  ax.plot([], [], color="0.75", linewidth=0.8, label="other characters")
  ax.set_xlabel("Core cycles after the rising edge of the trigger")
  ax.set_ylabel("Power (ADC, average)")
  ax.set_title(f"password_check at position {position}: trace of each character tried")
  ax.legend(fontsize=9, loc="lower right")
  ax.grid(alpha=0.3)
  fig.tight_layout()
  TRACE_DIR.mkdir(exist_ok=True)
  fig.savefig(TRACE_DIR / png_name, dpi=150)
  plt.close(fig)
  print(f"Plot: trace/{png_name}")

def step_leak(uart):
  """Capture the candidate traces of the first character, find the one that stands out, and plot them."""

  traces, _ = candidate_traces(uart, [])
  winner = outlier(traces)
  if winner is None:
    print("Step 1: complete outlier()")
    return
  plot_candidates(traces, winner, 0, "position0.png")
  print(f"First character of the password: '{CHARSET[winner]}'")

# ******************************************************************************
# * STEP 2: RECOVER THE WHOLE PASSWORD
# ******************************************************************************
def recover_password(uart):
  """Recover the password character by character: at each position, the character whose trace stands out is the
  right one. The last character adds no comparison (there is no next one), so no trace stands out: it is the one
  the program accepts.

  IN: uart (cw312_a7_35t.Uart)
  OUT: password (str | None): the PASS_LEN characters found, None if not done
  """

  # <TODO 2> at each position, capture the candidate traces and keep the outlier (candidate_traces, outlier). The
  # last character adds no comparison: take the one the program accepts. Return the PASS_LEN characters (None here).
  return None

def step_recover(uart):
  """Recover the password through password_check or, with CONSTANT_TIME, password_check_ct, and tell whether the
  program accepts it."""

  password = recover_password(uart)
  if password is None:
    print("Step 2: complete recover_password()")
    return

  _, ok = pass_trace(uart, [ord(c) for c in password])
  target = "password_check_ct" if CONSTANT_TIME else "password_check"
  print(f"{target}: recovered password '{password}', accepted by the program: {bool(ok)}")
  if not CONSTANT_TIME and not ok:
    print("warning: the recovered password is wrong, try more averaging (AVG_N)")

# ******************************************************************************
# * MAIN
# ******************************************************************************
def run(ARGS):
  """Open a session, load the program, set the window, and run the step asked by the options."""

  try:
    image = build.image(build.build(PROG_DIR, "sw"))
  except RuntimeError as e:
    sys.exit(f"error: {e}")

  with cw312_a7_35t.session(XP_DIR, ARGS, cw312_a7_35t.BOOT_BAUD_DIV, sca.ADC_MUL) as uart:
    try:
      print(f"Loading {len(image)} bytes at {uart.baud} baud...", flush=True)
      sca.load(uart, image)
      sca.capture_setup(uart, SAMPLES)
      if ARGS.recover or ARGS.ct:
        step_recover(uart)
      else:
        step_leak(uart)
    except RuntimeError as e:
      sys.exit(f"error: {e}")

def main():
  """Show the leak at the first position, recover the whole password (--recover), attack the constant-flow version
  (--ct), or print the progress."""

  global CONSTANT_TIME

  parser = argparse.ArgumentParser(description="TP 2_1_spa")
  cw312_a7_35t.add_args(parser)
  parser.add_argument("--recover", action="store_true", help="Step 2: recover the whole password")
  parser.add_argument("--ct", action="store_true", help="Step 3: attack the constant-flow password_check_ct")
  parser.add_argument("--progress", action="store_true", help="Print the progress (TODO and DONE markers) and exit")

  ARGS = parser.parse_args()
  CONSTANT_TIME = ARGS.ct

  if ARGS.progress:
    progress.show(PROG_DIR)
    return

  try:
    run(ARGS)
  finally:
    progress.summary(PROG_DIR)

if __name__ == "__main__":
  main()
