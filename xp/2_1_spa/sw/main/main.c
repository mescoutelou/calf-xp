/*
 * File: main.c                                                                *
 * License: See LICENSE file                                                   *
 * Copyright (c) 2026 HerdWare                                                 *
 * -----                                                                       *
 * Created On: 2026-11-26 06:00:00 pm                                          *
 * Initial Author: Mathieu Escouteloup                                         *
 * Initial Email: mathieu.escouteloup@enseirb-matmeca.fr                       *
 * -----                                                                       *
 * Last Updated On: 2026-11-26 08:00:00 pm                                     *
 * Update Author: Mathieu Escouteloup                                          *
 * Update Email: mathieu.escouteloup@enseirb-matmeca.fr                        *
 * -----                                                                       *
 * Description: TP 2_1_spa: read a 4-character guess, check it with the trigger*
 * (IO4) high, send back 1 (right) or 0 (wrong). See main.h.                   *
 */


#include "main.h"

uint32_t main(void) {
  uart_init(UART_BAUD);
  GPIO_A_OUT = 0;
  GPIO_A_ENO = GPIO_LED_MASK | GPIO_TRIGGER;

  while (1) {
    uint8_t cmd = uart_read();
    if ((cmd != CMD_PASS) && (cmd != CMD_PASS_CT))
      continue;

    uint8_t guess[PASS_LEN];
    for (int i = 0; i < PASS_LEN; i++)
      guess[i] = uart_read();

    GPIO_A_OUT |= GPIO_TRIGGER;
    int ok = (cmd == CMD_PASS_CT) ? password_check_ct(guess) : password_check(guess);
    GPIO_A_OUT &= ~GPIO_TRIGGER;

    uart_write(ok);
    GPIO_A_OUT ^= 0x1;
  }

  return 0;
}
