/*
 * File: main.h                                                                *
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
 * Description: TP 2_1_spa: a 4-character password check whose control flow    *
 * leaks the secret through the power trace, loaded through the UART           *
 * bootloader. Commands of the host:                                           *
 *   'P' c0 c1 c2 c3: check the password (password_check, early exit)          *
 *   'p' c0 c1 c2 c3: the same with password_check_ct (constant flow)          *
 * The trigger (IO4) is high during the check, then 1 byte is sent back        *
 * (1 = right password, 0 = wrong).                                            *
 */


#ifndef __MAIN_H__
#define __MAIN_H__

#include <stdint.h>

#include "hw.h"
#include "gpio.h"
#include "uart.h"

// Commands of the host
#define CMD_PASS     'P'
#define CMD_PASS_CT  'p'

// pass.c: 4-character password (one character per byte of KEY 0), early exit and constant flow
#define PASS_LEN 4
int password_check(const uint8_t *guess);
int password_check_ct(const uint8_t *guess);

uint32_t main(void);

#endif /* __MAIN_H__ */
