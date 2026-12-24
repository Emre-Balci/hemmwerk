#ifndef CONTROL_HPP
#define CONTROL_HPP

namespace control {

/// Proportional controller whose output changes by at most one per step.
class Loop final {
public:
    [[nodiscard]] float step(float reference, float measured) noexcept [[clang::nonblocking]];

private:
    float output_{0.0F};
};

}  // namespace control

#endif  // CONTROL_HPP
