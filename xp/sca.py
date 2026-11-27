###
 # File: sca.py                                                                #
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
 # Description: Common host side of the power experiments (2_x): loads a       #
 # program through the UART bootloader, then captures the power traces of the  #
 # Husky while the trigger (GPIO bit 3, IO4) is high. The ADC samples          #
 # ADC_MUL times per core cycle, on the clock of the core (HS2): sample s is   #
 # in the core cycle s // ADC_MUL after the rising edge of the trigger.        #
 #   with cw312_a7_35t.session(xp_dir, args, cw312_a7_35t.BOOT_BAUD_DIV,       #
 #                             sca.ADC_MUL) as uart:                           #
 #     sca.load(uart, image)                                                   #
 #     sca.capture_setup(uart, samples)                                        #
 #     trace, answer = sca.capture(uart, data, answer_n)                       #
###


import time

import numpy as np

import cw312_a7_35t

# ******************************************************************************
# * CONFIGURATION
# ******************************************************************************
# ADC samples per core cycle: ADC clock = 4 x 25 MHz = 100 MHz
ADC_MUL = 4

# Protocol of the bootloader (calf_bootloader.sv)
CMD_BOOT = 0x00
CMD_INIT = 0x01
CMD_PING = 0x02
CMD_DUMP = 0x03
PING_DATA = 0xaa

# Output of the ADC: from -0.5 to 0.5, a trace that reaches this level is clipped
CLIP_LEVEL = 0.49

# ******************************************************************************
# * LOAD
# ******************************************************************************
def load(uart, image):
  """Load a program in the RAM through the bootloader, at address 0, check it with DUMP and PING, then release the
  core with BOOT and switch to the baud rate of the program (BAUD_DIV). Raises RuntimeError if the check fails.

  IN: uart (cw312_a7_35t.Uart): bootloader waiting for its commands, at BOOT_BAUD_DIV
  IN: image (bytes): memory image from address 0
  """

  field = (0).to_bytes(4, "little") + len(image).to_bytes(4, "little")
  uart.write(bytes([CMD_INIT]) + field + image + bytes([CMD_DUMP]) + field)
  # INIT and DUMP sent, then the answer of DUMP: twice the image, with a margin
  dump = uart.read(len(image), 2 * 10 * (len(image) + 20) / uart.baud + 1)
  if dump != image:
    raise RuntimeError(f"program not loaded: dump of {len(dump)} bytes, different from the image of {len(image)} bytes "
                       "(is the bitstream built with the bootloader?)")

  uart.write(bytes([CMD_PING]))
  if uart.read(1) != bytes([PING_DATA]):
    raise RuntimeError("program not loaded: no answer to PING")

  uart.write(bytes([CMD_BOOT]))
  # The ChipWhisperer sends in the background: BOOT must have left at the baud rate of the bootloader
  time.sleep(0.1)
  uart.baud_div = cw312_a7_35t.BAUD_DIV

# ******************************************************************************
# * CAPTURE
# ******************************************************************************
def capture_setup(uart, samples, offset=0):
  """Set the window of the captures: samples from the rising edge of the trigger (IO4), after an offset.

  IN: uart (cw312_a7_35t.Uart): from a session with adc_mul = ADC_MUL
  IN: samples (int): samples per trace, ADC_MUL per core cycle
  IN: offset (int): samples skipped after the rising edge of the trigger
  """

  scope = uart.scope
  scope.adc.basic_mode = "rising_edge"
  scope.trigger.triggers = "tio4"
  scope.adc.samples = samples
  scope.adc.offset = offset

def capture(uart, data, answer_n, timeout=1.0):
  """Capture one trace: drop the bytes left by a previous answer, arm the scope, send the data that start the
  operation of the program, wait for the trigger, then read the answer of the program. Raises RuntimeError if the
  trigger does not rise or if the answer is incomplete.

  IN: uart (cw312_a7_35t.Uart)
  IN: data (bytes): sent to the program
  IN: answer_n (int): bytes of the answer
  IN: timeout (float): seconds, for the answer
  OUT: trace (np.ndarray): samples, float from -0.5 to 0.5
  OUT: answer (bytes)
  """

  scope = uart.scope
  uart.flush()
  scope.arm()
  uart.write(data)
  if scope.capture():
    raise RuntimeError("capture timeout: the trigger (IO4) did not rise, does the program run?")
  answer = uart.read(answer_n, timeout)
  if len(answer) != answer_n:
    raise RuntimeError(f"answer of {len(answer)} bytes instead of {answer_n}")
  return np.asarray(scope.get_last_trace(), dtype=np.float64), answer

def trigger_samples(uart):
  """Return how long the trigger stayed high during the last capture, in samples (ADC_MUL per core cycle). Only
  meaningful once the trigger is low again, e.g. after the answer of capture.

  IN: uart (cw312_a7_35t.Uart)
  OUT: samples (int)
  """

  return int(uart.scope.adc.trig_count)

def clipped(trace):
  """Tell whether traces reach the limits of the ADC: the gain is then too high.

  IN: trace (np.ndarray): one trace or several
  OUT: clipped (bool)
  """

  return bool(np.max(np.abs(trace)) >= CLIP_LEVEL)

# ******************************************************************************
# * CYCLES
# ******************************************************************************
def cycle_axis(samples):
  """Return the core cycle of each sample, from the rising edge of the trigger: for the x axis of the plots.

  IN: samples (int)
  OUT: cycle (np.ndarray): float
  """

  return np.arange(samples) / ADC_MUL
