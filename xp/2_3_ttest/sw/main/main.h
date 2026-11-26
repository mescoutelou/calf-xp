/*
 * File: main.h                                                                *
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
 * Description: TP 2_3_ttest: three unprotected gadgets (AND, OR, XOR), target *
 * of the t-test (TVLA), loaded through the UART bootloader. Commands, each    *
 * with the two operands a and b, answer the 32-bit result:                    *
 *   'X' xor_plain, 'A' and_plain, 'O' or_plain                                *
 * The host sends a fixed or a random pair (a, b) to build the two classes.    *
 */


#ifndef __MAIN_H__
#define __MAIN_H__

#include <stdint.h>

#include "hw.h"
#include "gpio.h"
#include "uart.h"

// Commands of the host
#define CMD_XOR 'X'
#define CMD_AND 'A'
#define CMD_OR  'O'

// ops.c: the three unprotected gadgets on a and b
typedef uint32_t (*gadget_fn)(uint32_t, uint32_t);
uint32_t xor_plain(uint32_t a, uint32_t b);
uint32_t and_plain(uint32_t a, uint32_t b);
uint32_t or_plain(uint32_t a, uint32_t b);

uint32_t main(void);

#endif /* __MAIN_H__ */
