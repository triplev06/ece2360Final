#pragma once
#include "lcd_size.h"
// Wraps reply text into lines at word boundaries. One column short of the LCD, so the last one is free
// for the ^ / v "more" arrows. Words longer than a line are split.
const int PAGER_COLS = LCD_COLS - 1;
const int PAGER_MAX_LINES = 20;

int wrapLines(const char* text, char lines[][PAGER_COLS + 1], int maxLines);
