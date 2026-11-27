/*
 * File: mask.c                                                                *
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
 * Description: TP 2_4_mask: boolean-masked gadgets on two shared operands a = *
 * a0^a1, b = b0^b1, result c = c0^c1. The equations of the gadgets are        *
 * established on paper first (README.md, exercices 0 to 3). and_broken is     *
 * an AND without fresh mask, given for comparison. The asm barriers keep the  *
 * intermediates and their order as written.                                   *
 */


#include "main.h"

/* Masked XOR: shares c0, c1 with c0 ^ c1 = a ^ b, without fresh mask (r unused). Equations: exercice 0. */
void xor_masked(uint32_t a0, uint32_t a1, uint32_t b0, uint32_t b1, uint32_t r,
                                          uint32_t *c0, uint32_t *c1) {
  (void) r;
  /* <TODO 1> masked XOR of exercice 0: compute c0, then c1. Each share is written to memory right after it is
     computed (the asm barrier below), so the two shares do not follow each other in the core result register
     (transition leak, exercice 4). */
  *c0 = 0;
  __asm__ volatile ("" ::: "memory");
  *c1 = 0;
}

/* Masked AND, ISW gadget: shares c0, c1 with c0 ^ c1 = a & b, using the fresh mask r, drawn at random for each
   call. Equations and order of the intermediates: exercices 1 and 2. noipa: compiled as written, not inlined in
   or_masked(). */
void __attribute__((noipa)) and_masked(uint32_t a0, uint32_t a1, uint32_t b0, uint32_t b1, uint32_t r,
                                                               uint32_t *c0, uint32_t *c1) {
  uint32_t t;

  /* <TODO 2> masked AND of exercice 2: compute the intermediates one by one in t, in the order found; a barrier
     __asm__ ("" : "+r" (t)); after each one stops the compiler from reordering them or simplifying r away. Write
     one share before computing the other (the memory barrier below), so the two result shares stay apart in the
     core register. */
  (void) r;
  (void) t;
  *c0 = 0;
  __asm__ volatile ("" ::: "memory");
  *c1 = 0;
}

/* Masked OR: shares c0, c1 with c0 ^ c1 = a | b, built on the masked AND. Equations: exercice 3. */
void or_masked(uint32_t a0, uint32_t a1, uint32_t b0, uint32_t b1, uint32_t r,
                                         uint32_t *c0, uint32_t *c1) {
  uint32_t d0, d1;

  /* <TODO 3> masked OR of exercice 3: call and_masked() (same fresh mask r) on the shares it needs, result in
     d0, d1, then finish the two result shares, writing one share before computing the other (the memory barrier
     below). */
  (void) d0;
  (void) d1;
  *c0 = 0;
  __asm__ volatile ("" ::: "memory");
  *c1 = 0;
}

/* Broken AND, without fresh mask: the four cross terms of a & b are grouped by the share of a. Given for comparison
   (step 2): which intermediate value depends on a secret? */
void and_broken(uint32_t a0, uint32_t a1, uint32_t b0, uint32_t b1, uint32_t r,
                                          uint32_t *c0, uint32_t *c1) {
  (void) r;
  *c0 = (a0 & b0) ^ (a0 & b1);
  *c1 = (a1 & b0) ^ (a1 & b1);
}
