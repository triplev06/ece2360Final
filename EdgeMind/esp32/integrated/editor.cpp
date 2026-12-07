#include "editor.h"
#include "words.h"
#include <string.h>

// Phone letter groups. Each press of the same key cycles; the digit itself is last.
static const char* const GROUPS[10] = {
  " ", ".,?!'1", "abc2", "def3", "ghi4", "jkl5", "mno6", "pqrs7", "tuv8", "wxyz9"};

static bool isLetter(char c) { return c >= 'a' && c <= 'z'; }

void Editor::clear() {
  buf_[0] = '\0';
  len_ = cur_ = scroll_ = 0;
  pendKey_ = -1;
  pendIdx_ = 0;
  lastTap_ = 0;
  sugIdx_ = 0;
}

bool Editor::insert(char c) {
  if (len_ >= MAX_LEN) return false;
  memmove(buf_ + cur_ + 1, buf_ + cur_, len_ - cur_ + 1);  // shift right, incl. '\0'
  buf_[cur_++] = c;
  len_++;
  return true;
}

void Editor::removeBefore() {
  if (cur_ == 0) return;  // nothing before the cursor: safe no-op
  memmove(buf_ + cur_ - 1, buf_ + cur_, len_ - cur_ + 1);
  cur_--;
  len_--;
}

// Keep the cursor inside the visible columns.
void Editor::followCursor() {
  if (cur_ < scroll_) scroll_ = cur_;
  if (cur_ > scroll_ + WIDTH - 1) scroll_ = cur_ - (WIDTH - 1);
}

void Editor::tick(unsigned long now) {
  if (pending() && now - lastTap_ >= TAP_MS) commit();
}

// ---- suggestions ----------------------------------------------------------

int Editor::prefixStart() const {
  if (cur_ < len_ && isLetter(buf_[cur_])) return -1;  // cursor is mid-word
  int s = cur_;
  while (s > 0 && isLetter(buf_[s - 1])) s--;
  return (s == cur_) ? -1 : s;                          // no letters before cursor
}

const char* Editor::suggestion() const {
  int s = prefixStart();
  if (s < 0) return nullptr;
  int n = cur_ - s;
  const char* matches[NUM_WORDS];
  int count = 0;
  for (int i = 0; i < NUM_WORDS; i++)
    if ((int)strlen(WORDS[i]) > n && strncmp(WORDS[i], buf_ + s, n) == 0) matches[count++] = WORDS[i];
  return count ? matches[sugIdx_ % count] : nullptr;
}

bool Editor::acceptSuggestion() {
  const char* w = suggestion();
  if (!w) return false;
  int s = prefixStart();
  int typed = cur_ - s;
  int extra = (int)strlen(w) - typed;
  bool addSpace = !(cur_ < len_ && buf_[cur_] == ' ');
  if (len_ + extra + (addSpace ? 1 : 0) > MAX_LEN) return false;  // won't fit
  for (const char* p = w + typed; *p; p++) insert(*p);            // complete the word
  if (addSpace) insert(' ');
  else cur_++;                                                    // hop over existing space
  return true;
}

// ---- events ---------------------------------------------------------------

bool Editor::handle(const InputEvent& ev, unsigned long now) {
  tick(now);
  bool submitted = false;
  bool keepSugIdx = false;

  switch (ev.type) {
    case EV_SPACE:
      commit();
      insert(' ');
      break;

    case EV_DIGIT: {
      int d = ev.value;
      if (d == 0) { commit(); insert(' '); break; }
      if (d < 1 || d > 9) break;
      const char* g = GROUPS[d];
      if (pendKey_ == d) {
        // Same key inside the 700 ms window: replace the letter just typed.
        pendIdx_ = (pendIdx_ + 1) % (int)strlen(g);
        buf_[cur_ - 1] = g[pendIdx_];
      } else {
        // Different key (or timed out): lock in the old letter, start a new one.
        commit();
        if (insert(g[0])) { pendKey_ = d; pendIdx_ = 0; }
      }
      lastTap_ = now;
      break;
    }

    case EV_DELETE: commit(); removeBefore(); break;
    case EV_LEFT:   commit(); if (cur_ > 0) cur_--; break;
    case EV_RIGHT:  commit(); if (cur_ < len_) cur_++; break;

    case EV_UP:     // next suggestion
      commit();
      sugIdx_++;
      keepSugIdx = true;
      break;

    case EV_DOWN:   // accept suggestion
      commit();
      acceptSuggestion();
      break;

    case EV_SUBMIT:
      commit();
      submitted = len_ > 0;
      break;

    case EV_PRESS:  // reserved for word selection
    default:
      commit();
      break;
  }

  if (!keepSugIdx) sugIdx_ = 0;
  followCursor();
  return submitted;
}
