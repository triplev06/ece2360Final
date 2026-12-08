#pragma once
// Suggestion dictionary, most likely words first (UP cycles in this order).
// Add project vocabulary here. Lowercase only.
static const char* const WORDS[] = {
  "what", "the", "is", "how", "temperature", "humidity", "hello", "hi", "are", "you",
  "turn", "on", "off", "led", "light", "room", "today", "it", "hot", "cold",
  "weather", "please", "thanks", "thank", "help", "who", "why", "when", "where", "can",
  "tell", "me", "about", "resistor", "capacitor", "inductor", "sensor", "red", "green", "blue",
  "set", "color", "time", "do", "does", "your", "name", "good", "morning", "night", "brightness"
};
static const int NUM_WORDS = sizeof(WORDS) / sizeof(WORDS[0]);
