/*
 * File: blocks.S                                                              *
 * License: See LICENSE file                                                   *
 * Copyright (c) 2026 HerdWare                                                 *
 * -----                                                                       *
 * Created On: 2026-11-26 02:00:00 pm                                          *
 * Initial Author: Mathieu Escouteloup                                         *
 * Initial Email: mathieu.escouteloup@enseirb-matmeca.fr                       *
 * -----                                                                       *
 * Last Updated On: 2026-11-26 02:00:00 pm                                     *
 * Update Author: Mathieu Escouteloup                                          *
 * Update Email: mathieu.escouteloup@enseirb-matmeca.fr                        *
 * -----                                                                       *
 * Description: TP 2_0_trace: blocks of instructions run with the trigger      *
 * (IO4) high, in assembly so that the compiler keeps them as written:         *
 *   A: 8 nop, independent of x                                                *
 *   B: 8 add on x (ALU)                                                       *
 *   C: 4 sw then lw of x (memory)                                             *
 *   D: block of the student (step 3)                                          *
 * Costs of the core (multi-cycle, no cache): ALU instruction 5 cycles         *
 * (IF0 IF1 ID ALU WB), lw and sw 7 cycles (IF0 IF1 ID AG MA0 MA1 WB).         *
 *   uint32_t blocks(uint32_t x): returns x, read back from the memory         *
 */


/* GPIO_A_OUT (hw.h) and its trigger bit (gpio.h): the C headers can not be included in assembly */
#define GPIO_A_OUT_ADDR 0x10000008
#define GPIO_TRIGGER    0x8

.section .text
.globl blocks
blocks:
  addi  sp, sp, -16
  li    a1, 0
  li    a3, 0

  /* GPIO_A_OUT with the trigger high (t1), then low (t2): the other bits (LEDs) are kept */
  li    t0, GPIO_A_OUT_ADDR
  lw    t2, 0(t0)
  ori   t1, t2, GPIO_TRIGGER
  andi  t2, t2, ~GPIO_TRIGGER

  /* Trigger high */
  sw    t1, 0(t0)

  /* Block A: 8 nop (addi x0, x0, 0), independent of x */
block_a:
  nop
  nop
  nop
  nop
  nop
  nop
  nop
  nop

  /* Block B: 8 add on x, a1 = 8 * x */
block_b:
  add   a1, a1, a0
  add   a1, a1, a0
  add   a1, a1, a0
  add   a1, a1, a0
  add   a1, a1, a0
  add   a1, a1, a0
  add   a1, a1, a0
  add   a1, a1, a0

  /* Block C: x stored then loaded, 4 times */
block_c:
  sw    a0, 12(sp)
  lw    a2, 12(sp)
  sw    a0, 12(sp)
  lw    a2, 12(sp)
  sw    a0, 12(sp)
  lw    a2, 12(sp)
  sw    a0, 12(sp)
  lw    a2, 12(sp)

  /* Block D: block of the student, free registers a3 to a5 (x in a0, 8 * x in a1, x stored at 12(sp)) */
block_d:
  /* <TODO 3> block of the student */

  /* 4 nop: the end of the last block is not mixed with the store of the trigger */
block_end:
  nop
  nop
  nop
  nop

  /* Trigger low */
  sw    t2, 0(t0)

  mv    a0, a2
  addi  sp, sp, 16
  ret
