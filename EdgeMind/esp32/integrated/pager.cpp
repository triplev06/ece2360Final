#include "pager.h"

int wrapLines(const char* text, char lines[][PAGER_COLS + 1], int maxLines) {
  int n = 0, col = 0;
  const char* p = text;
  if (maxLines <= 0) return 0;
  lines[0][0] = '\0';

  while (*p) {
    while (*p == ' ') p++;
    if (!*p) break;
    int wlen = 0;
    while (p[wlen] && p[wlen] != ' ') wlen++;

    if (col > 0 && col + 1 + wlen > PAGER_COLS) {   // word doesn't fit: next line
      if (++n >= maxLines) return n;
      lines[n][0] = '\0';
      col = 0;
    }
    if (col > 0) lines[n][col++] = ' ';
    for (; wlen > 0; wlen--) {                       // copy, splitting long words
      if (col == PAGER_COLS) {
        lines[n][col] = '\0';
        if (++n >= maxLines) return n;
        col = 0;
      }
      lines[n][col++] = *p++;
    }
    lines[n][col] = '\0';
  }
  return col > 0 ? n + 1 : n;
}
