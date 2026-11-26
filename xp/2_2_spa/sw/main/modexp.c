/*
 * File: modexp.c                                                              *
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
 * Description: TP 2_2_spa: modular exponentiation x^e mod P, P = 65521        *
 * (2^16 - 15), square-and-multiply over the 32 bits of e from the most        *
 * significant. mulmod() has no branch on its operands (the core has no        *
 * multiplier); only the conditional multiply depends on a bit of e, so the    *
 * sequence of operations follows the bits of the exponent.                    *
 */


#include "main.h"

/* Product of two residues modulo P, *a and *b < P, written in *r: operands in memory, as the words of a big number
   would be. 16 shifts and additions without branch on the operands (the empty asm keeps the mask). 2^16 = 15 mod P:
   the product is reduced twice by its high half, then once by P. noipa: compiled as written. */
static void __attribute__((noipa)) mulmod(uint32_t *r, const uint32_t *a, const uint32_t *b) {
  uint32_t u = *a;
  uint32_t v = *b;
  uint32_t s = 0;

  for (int i = 0; i < 16; i++) {
    uint32_t mask = -(v & 1);

    __asm__ ("" : "+r" (mask));
    s += u & mask;
    u <<= 1;
    v >>= 1;
  }
  s = (s & 0xffff) + (s >> 16 << 4) - (s >> 16);   // < 2^20
  s = (s & 0xffff) + (s >> 16 << 4) - (s >> 16);   // < 2^16 + 225 < 2 * P

  uint32_t mask = -(uint32_t) (s >= P);
  __asm__ ("" : "+r" (mask));
  *r = s - (P & mask);
}

/* x^e mod P, x < P: the 32 bits of e, from 31 to 0, each square r, and multiply it by x when the bit is 1. For a
   fixed x, two exponents that share their high bits run the same operations until the first bit that differs. */
uint32_t modexp(uint32_t x, uint32_t e) {
  uint32_t r = 1;

  for (int i = 31; i >= 0; i--) {
    mulmod(&r, &r, &r);
    if ((e >> i) & 1)
      mulmod(&r, &r, &x);
  }
  return r;
}

/* x^e mod P, x < P, always-multiply: each bit squares r and multiplies it by x, then a mask keeps the product if
   the bit is 1, the square otherwise, with no branch. The operations no longer depend on e. */
uint32_t modexp_always(uint32_t x, uint32_t e) {
  uint32_t r = 1;
  uint32_t m;

  for (int i = 31; i >= 0; i--) {
    mulmod(&r, &r, &r);
    mulmod(&m, &r, &x);
    uint32_t mask = -((e >> i) & 1);

    __asm__ ("" : "+r" (mask));
    r = (m & mask) | (r & ~mask);
  }
  return r;
}
