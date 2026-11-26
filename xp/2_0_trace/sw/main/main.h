/*
 * File: main.h                                                                *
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
 * Description: TP 2_0_trace: target of the first power traces, loaded         *
 * through the UART bootloader. For each 32-bit word x received                *
 * (little-endian), runs the blocks of blocks.S with the trigger (IO4) high,   *
 * then sends back the word read from the memory in block C (x).               *
 */


#ifndef __MAIN_H__
#define __MAIN_H__

#include <stdint.h>

#include "hw.h"
#include "gpio.h"
#include "uart.h"

// blocks.S: the blocks, trigger high, return x
uint32_t blocks(uint32_t x);

uint32_t main(void);

#endif /* __MAIN_H__ */
