/*
 * File: main.c                                                                *
 * License: See LICENSE file                                                   *
 * Copyright (c) 2026 HerdWare                                                 *
 * -----                                                                       *
 * Created On: 2026-11-26 10:00:00 pm                                          *
 * Initial Author: Mathieu Escouteloup                                         *
 * Initial Email: mathieu.escouteloup@enseirb-matmeca.fr                       *
 * -----                                                                       *
 * Last Updated On: 2026-11-27 09:00:00 am                                     *
 * Update Author: Mathieu Escouteloup                                          *
 * Update Email: mathieu.escouteloup@enseirb-matmeca.fr                        *
 * -----                                                                       *
 * Description: TP 2_3_ttest: read a and b, run the gadget of the command with *
 * the trigger (IO4) high, send back the result. See main.h.                   *
 */


#include "main.h"

uint32_t main(void) {
  uart_init(UART_BAUD);
  GPIO_A_OUT = 0;
  GPIO_A_ENO = GPIO_LED_MASK | GPIO_TRIGGER;

  while (1) {
    uint8_t cmd = uart_read();
    gadget_fn gadget;
    switch (cmd) {
      case CMD_XOR: gadget = xor_plain; break;
      case CMD_AND: gadget = and_plain; break;
      case CMD_OR:  gadget = or_plain;  break;
      default: continue;
    }

    uint32_t a = uart_read_word();
    uint32_t b = uart_read_word();

    GPIO_A_OUT |= GPIO_TRIGGER;
    uint32_t c = gadget(a, b);
    GPIO_A_OUT &= ~GPIO_TRIGGER;

    uart_write_word(c);
    GPIO_A_OUT ^= 0x1;
  }

  return 0;
}
