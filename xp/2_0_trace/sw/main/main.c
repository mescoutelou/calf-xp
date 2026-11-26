/*
 * File: main.c                                                                *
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
 * Description: TP 2_0_trace: receives x, runs the blocks of blocks.S with the *
 * trigger high, sends back their result. The LED 0 toggles at each word: the  *
 * blocks only change the trigger bit of GPIO_A_OUT.                           *
 */


#include "main.h"

uint32_t main(void) {
  uart_init(UART_BAUD);
  GPIO_A_OUT = 0;
  GPIO_A_ENO = GPIO_LED_MASK | GPIO_TRIGGER;

  while (1) {
    uint32_t x = uart_read_word();
    uint32_t y = blocks(x);

    uart_write_word(y);
    GPIO_A_OUT ^= 0x1;
  }

  return 0;
}
