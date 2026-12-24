#include <cstdlib>

#include "control.hpp"

int main() {
    control::Loop loop{};
    const float first = loop.step(100.0F, 0.0F);
    const float second = loop.step(100.0F, 0.0F);
    return ((first > 0.9F) && (first < 1.1F) && (second > 1.9F) && (second < 2.1F)) ? EXIT_SUCCESS : EXIT_FAILURE;
}
