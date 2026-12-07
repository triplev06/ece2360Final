#pragma once
#include "input_events.h"
#include "lcd_size.h"

// Message buffer + cursor + multi-tap + scrolling window + prefix suggestions.
// Plain C++ (no Arduino calls) so it can be tested on a laptop.
class Editor {
 public:
  static const int MAX_LEN = 128;
  static const int WIDTH = LCD_COLS;
  static const unsigned long TAP_MS = 700;

  Editor() { clear(); }
  void clear();

  // Returns true exactly once per nonempty submit. Empty submit does nothing.
  bool handle(const InputEvent& ev, unsigned long nowMs);
  void tick(unsigned long nowMs);   // call every loop: commits a letter after the timeout

  const char* text() const { return buf_; }
  int length() const { return len_; }
  int cursor() const { return cur_; }     // insertion point, 0..length
  int scroll() const { return scroll_; }  // first visible character
  bool pending() const { return pendKey_ >= 0; }

  const char* suggestion() const;         // nullptr if none for the word at the cursor

 private:
  char buf_[MAX_LEN + 1];
  int len_, cur_, scroll_;
  int pendKey_, pendIdx_;
  unsigned long lastTap_;
  int sugIdx_;                            // which match UP has cycled to

  void commit() { pendKey_ = -1; }
  bool insert(char c);
  void removeBefore();
  void followCursor();
  int prefixStart() const;                // start of the word ending at the cursor
  bool acceptSuggestion();
};
