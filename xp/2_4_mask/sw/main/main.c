/*
 * File: main.c                                                                *
 * License: See LICENSE file                                                   *
 * Copyright (c) 2026 HerdWare                                                 *
 * -----                                                                       *
 * Created On: 2026-11-26 11:00:00 pm                                          *
 * Initial Author: Mathieu Escouteloup                                         *
 * Initial Email: mathieu.escouteloup@enseirb-matmeca.fr                       *
 * -----                                                                       *
 * Last Updated On: 2026-11-26 11:00:00 pm                                     *
 * Update Author: Mathieu Escouteloup                                          *
 * Update Email: mathieu.escouteloup@enseirb-matmeca.fr                        *
 * -----                                                                       *
 * Description: TP 2_4_mask: read the shares a0 a1 b0 b1 r, run the masked     *
 * gadget of the command with the trigger (IO4) high, send back c0 c1.         *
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
      case CMD_XOR:    gadget = xor_masked; break;
      case CMD_AND:    gadget = and_masked; break;
      case CMD_OR:     gadget = or_masked;  break;
      case CMD_BROKEN: gadget = and_broken; break;
      default: continue;
    }

    uint32_t a0 = uart_read_word();
    uint32_t a1 = uart_read_word();
    uint32_t b0 = uart_read_word();
    uint32_t b1 = uart_read_word();
    uint32_t r  = uart_read_word();
    uint32_t c0, c1;

    GPIO_A_OUT |= GPIO_TRIGGER;
    gadget(a0, a1, b0, b1, r, &c0, &c1);
    GPIO_A_OUT &= ~GPIO_TRIGGER;

    uart_write_word(c0);
    uart_write_word(c1);
    GPIO_A_OUT ^= 0x1;
  }

  return 0;
}
