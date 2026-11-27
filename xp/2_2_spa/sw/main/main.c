/*
 * File: main.c                                                                *
 * License: See LICENSE file                                                   *
 * Copyright (c) 2026 HerdWare                                                 *
 * -----                                                                       *
 * Created On: 2026-11-26 09:00:00 pm                                          *
 * Initial Author: Mathieu Escouteloup                                         *
 * Initial Email: mathieu.escouteloup@enseirb-matmeca.fr                       *
 * -----                                                                       *
 * Last Updated On: 2026-11-26 09:00:00 pm                                     *
 * Update Author: Mathieu Escouteloup                                          *
 * Update Email: mathieu.escouteloup@enseirb-matmeca.fr                        *
 * -----                                                                       *
 * Description: TP 2_2_spa: read x and the exponent (of the host, or the secret*
 * KEY 0), run the exponentiation with the trigger (IO4) high, send y back.    *
 */


#include "main.h"

uint32_t main(void) {
  uart_init(UART_BAUD);
  GPIO_A_OUT = 0;
  GPIO_A_ENO = GPIO_LED_MASK | GPIO_TRIGGER;

  while (1) {
    uint8_t cmd = uart_read();
    int always = (cmd == CMD_EXP_ALWAYS) || (cmd == CMD_KEY_ALWAYS);
    if (!always && (cmd != CMD_EXP) && (cmd != CMD_KEY))
      continue;

    uint32_t x = uart_read_word();
    uint32_t e = ((cmd == CMD_EXP) || (cmd == CMD_EXP_ALWAYS)) ? uart_read_word() : KEY_0_DATA_0;

    GPIO_A_OUT |= GPIO_TRIGGER;
    uint32_t y = always ? modexp_always(x, e) : modexp(x, e);
    GPIO_A_OUT &= ~GPIO_TRIGGER;

    uart_write_word(y);
    GPIO_A_OUT ^= 0x1;
  }

  return 0;
}
