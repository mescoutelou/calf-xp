/*
 * File: ops.c                                                                 *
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
 * Description: TP 2_3_ttest: the three standard operations on two operands,   *
 * one unprotected gadget each (parallel to the masked gadgets of 2_4). The    *
 * operands and the result flow through the core registers, so the             *
 * consumption depends on them: the target of the t-test (TVLA).               *
 */


#include "main.h"

/* Unprotected XOR: c = a ^ b. */
uint32_t xor_plain(uint32_t a, uint32_t b) {
  return a ^ b;
}

/* Unprotected AND: c = a & b. */
uint32_t and_plain(uint32_t a, uint32_t b) {
  return a & b;
}

/* Unprotected OR: c = a | b. */
uint32_t or_plain(uint32_t a, uint32_t b) {
  return a | b;
}
