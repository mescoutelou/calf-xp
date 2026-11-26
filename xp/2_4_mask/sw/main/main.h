/*
 * File: main.h                                                                *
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
 * Description: TP 2_4_mask: masked gadgets, loaded through the UART           *
 * bootloader. Commands, each with the 5 words a0 a1 b0 b1 r, answer c0 c1:    *
 *   'X' masked XOR, 'A' masked AND (ISW), 'O' masked OR,                      *
 *   'a' broken AND (no fresh mask, leaks)                                     *
 * The host sends fresh shares each call and runs the t-test.                  *
 */


#ifndef __MAIN_H__
#define __MAIN_H__

#include <stdint.h>

#include "hw.h"
#include "gpio.h"
#include "uart.h"

// Commands of the host
#define CMD_XOR    'X'
#define CMD_AND    'A'
#define CMD_OR     'O'
#define CMD_BROKEN 'a'

// mask.c: masked gadgets on shares a = a0^a1, b = b0^b1, result c = c0^c1
typedef void (*gadget_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t *, uint32_t *);
void xor_masked(uint32_t a0, uint32_t a1, uint32_t b0, uint32_t b1, uint32_t r, uint32_t *c0, uint32_t *c1);
void and_masked(uint32_t a0, uint32_t a1, uint32_t b0, uint32_t b1, uint32_t r, uint32_t *c0, uint32_t *c1);
void or_masked(uint32_t a0, uint32_t a1, uint32_t b0, uint32_t b1, uint32_t r, uint32_t *c0, uint32_t *c1);
void and_broken(uint32_t a0, uint32_t a1, uint32_t b0, uint32_t b1, uint32_t r, uint32_t *c0, uint32_t *c1);

uint32_t main(void);

#endif /* __MAIN_H__ */
