/*
 * File: pass.c                                                                *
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
 * Description: TP 2_1_spa: check of an 8-character password against the       *
 * secret of the KEY 0 register (one character per byte, DATA_0 then DATA_1).  *
 * password_check() returns at the first wrong character, so its power trace   *
 * follows one more comparison when a character is right: the trace, not the   *
 * time, reveals the character. password_check_ct() always compares the eight  *
 * characters.                                                                 *
 */


#include "main.h"

/* Secret character i of the password: byte i of the KEY 0 register (little-endian, DATA_0 then DATA_1) */
static inline uint8_t pass_char(const uint32_t *secret, int i) {
  return (secret[i / 4] >> (8 * (i % 4))) & 0xff;
}

/* 1 if the eight guessed characters match the secret password, 0 otherwise. Returns at the first wrong character:
   a guess with a right prefix runs one more comparison, which shows on its power trace. */
int password_check(const uint8_t *guess) {
  uint32_t secret[2] = {KEY_0_DATA_0, KEY_0_DATA_1};

  for (int i = 0; i < PASS_LEN; i++) {
    if (guess[i] != pass_char(secret, i))
      return 0;
  }
  return 1;
}

/* 1 if the eight guessed characters match, 0 otherwise, comparing the eight characters every time: their differences
   are gathered in diff, with no branch and no early exit on the guess. */
int password_check_ct(const uint8_t *guess) {
  /* <TODO 3> compare the eight characters without a branch on the guess: gather the differences, no early exit */
  (void) guess;
  return 0;
}
