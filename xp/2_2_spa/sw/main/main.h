/*
 * File: main.h                                                                *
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
 * Description: TP 2_2_spa: SPA on a modular exponentiation whose control flow *
 * (square-and-multiply) leaks the secret exponent. Commands of the host:      *
 *   'E' x e: y = modexp(x, e), exponent e sent by the host (known)            *
 *   'K' x: y = modexp(x, KEY_0), the secret exponent                          *
 *   'e' x e, 'k' x: the same with modexp_always (constant flow)               *
 * The trigger (IO4) is high during the exponentiation, then y is sent back.   *
 */


#ifndef __MAIN_H__
#define __MAIN_H__

#include <stdint.h>

#include "hw.h"
#include "gpio.h"
#include "uart.h"

// Commands of the host
#define CMD_EXP         'E'
#define CMD_KEY         'K'
#define CMD_EXP_ALWAYS  'e'
#define CMD_KEY_ALWAYS  'k'

// modexp.c: modulus (prime), square-and-multiply and always-multiply
#define P 65521u
uint32_t modexp(uint32_t x, uint32_t e);
uint32_t modexp_always(uint32_t x, uint32_t e);

uint32_t main(void);

#endif /* __MAIN_H__ */
