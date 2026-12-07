#include "ui.h"
#include <stdio.h>
#include <string.h>

// Placeholder until inference exists.
static const char* placeholderReply(const char* q) {
  static char out[64];
  snprintf(out, sizeof out, "Placeholder reply. You sent %d characters.", (int)strlen(q));
  return out;
}

// Copy up to LCD_COLS chars of s into dst and pad with spaces.
static void setRow(char* dst, const char* s, int maxLen = LCD_COLS) {
  int i = 0;
  for (; i < LCD_COLS && i < maxLen && s[i]; i++) dst[i] = s[i];
  for (; i < LCD_COLS; i++) dst[i] = ' ';
  dst[LCD_COLS] = '\0';
}

Ui::Ui() : mode_(EDITING), responder_(placeholderReply), nLines_(0), page_(0),
           lastCursor_(-2), changed_(true) {
  question_[0] = '\0';
  memset(rows_, 0, sizeof rows_);
  render();
}

void Ui::submit() {
  strcpy(question_, ed_.text());
  nLines_ = wrapLines(responder_(question_), lines_, PAGER_MAX_LINES);
  page_ = 0;
  mode_ = REPLY;
}

void Ui::handle(const InputEvent& ev, unsigned long now) {
  if (mode_ == EDITING) {
    if (ed_.handle(ev, now)) submit();
  } else {
    int pages = (nLines_ + 1) / 2;
    if (ev.type == EV_DOWN || ev.type == EV_RIGHT) {
      if (page_ < pages - 1) page_++;
    } else if (ev.type == EV_UP || ev.type == EV_LEFT) {
      if (page_ > 0) page_--;
    } else {
      // Any other key: back to a fresh editor. Typing keys start the new message.
      mode_ = EDITING;
      ed_.clear();
      if (ev.type == EV_DIGIT || ev.type == EV_SPACE) ed_.handle(ev, now);
    }
  }
  render();
}

void Ui::tick(unsigned long now) {
  if (mode_ == EDITING && ed_.pending()) {
    ed_.tick(now);
    if (!ed_.pending()) render();   // letter committed: suggestion line may change
  }
}

void Ui::render() {
  char old[LCD_ROWS][LCD_COLS + 1];
  memcpy(old, rows_, sizeof old);

  if (mode_ == EDITING) {
    setRow(rows_[0], ed_.text() + ed_.scroll(), ed_.length() - ed_.scroll());
    char status[24];
    const char* s = ed_.suggestion();
    if (s) snprintf(status, sizeof status, ">%s", s);
    else if (ed_.length() == 0) snprintf(status, sizeof status, "Type a message");
    else snprintf(status, sizeof status, "%d/%d", ed_.length(), Editor::MAX_LEN);
    setRow(rows_[1], status);
  } else {
    int first = page_ * 2;
    setRow(rows_[0], first < nLines_ ? lines_[first] : "");
    setRow(rows_[1], first + 1 < nLines_ ? lines_[first + 1] : "");
    if (page_ > 0) rows_[0][LCD_COLS - 1] = '^';
    if (first + 2 < nLines_) rows_[1][LCD_COLS - 1] = 'v';
  }
  if (memcmp(old, rows_, sizeof old) != 0 || cursorCol() != lastCursor_) changed_ = true;
  lastCursor_ = cursorCol();   // cursor moves without scrolling still need a redraw
}

int Ui::cursorCol() const {
  return mode_ == EDITING ? ed_.cursor() - ed_.scroll() : -1;
}

bool Ui::takeChanged() {
  bool c = changed_;
  changed_ = false;
  return c;
}
