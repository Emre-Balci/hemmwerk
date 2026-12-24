#include "control.hpp"

#include <algorithm>

namespace control {

float Loop::step(const float reference, const float measured) noexcept [[clang::nonblocking]] {
    constexpr float kGain{0.5F};
    constexpr float kMostPerStep{1.0F};
    const float wanted = kGain * (reference - measured);
    output_ = std::clamp(wanted, output_ - kMostPerStep, output_ + kMostPerStep);
    return output_;
}

}  // namespace control
