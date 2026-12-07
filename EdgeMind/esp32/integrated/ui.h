#pragma once
#include "editor.h"
#include "pager.h"

// Screen logic for the LCD: editing vs. reading a reply.
// Output is two LCD_COLS-char rows + a cursor column; Person 1's LCD driver just prints them.
//
// Contract: editor -> inference = complete question text,
//           inference -> editor = response text.
typedef const char* (*Responder)(const char* question);

class Ui {
 public:
  enum Mode { EDITING, REPLY };

  Ui();
  void setResponder(Responder r) { responder_ = r; }   // swap in the real one later

  void handle(const InputEvent& ev, unsigned long nowMs);
  void tick(unsigned long nowMs);

  Mode mode() const { return mode_; }
  const char* row(int r) const { return rows_[r]; }    // always LCD_COLS chars + '\0'
  int cursorCol() const;                               // -1 = hide cursor
  bool takeChanged();                                  // true once after any change
  const char* lastQuestion() const { return question_; }
  const Editor& editor() const { return ed_; }

 private:
  Editor ed_;
  Mode mode_;
  Responder responder_;
  char question_[Editor::MAX_LEN + 1];
  char lines_[PAGER_MAX_LINES][PAGER_COLS + 1];
  int nLines_, page_;
  char rows_[LCD_ROWS][LCD_COLS + 1];
  int lastCursor_;
  bool changed_;

  void submit();
  void render();
};
