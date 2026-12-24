/// @file demo_loop.hpp
/// @brief A ControlTask with valid parameters and a sensor that sends telegrams to it.

#ifndef TESTS_SUPPORT_DEMO_LOOP_HPP
#define TESTS_SUPPORT_DEMO_LOOP_HPP

#include <cstddef>
#include <cstdint>

#include "rt/control_task.hpp"
#include "support/telegram_bytes.hpp"

namespace test {

inline rt::Parameters demo_parameters() noexcept {
    rt::Parameters p{};
    p.controller = {0.1F, 1.0F, 50.0F, -24.0F, 24.0F, 2000.0F, 0.0005F, 0.01F};
    p.max_speed = 256.0F;  // 256000 mrad/s converts without rounding, so tests can hit the limit exactly
    p.max_age_us = 3000;
    p.max_missing = 10U;
    return p;
}

class DemoLoop final {
public:
    /// The sensor sends its next telegram.
    void send(const std::uint32_t time_us, const std::int32_t mrad) noexcept {
        send_frame(encode_speed(counter_, time_us, mrad));
        counter_ = (counter_ == rt::kMaxCounter) ? std::uint8_t{0U} : static_cast<std::uint8_t>(counter_ + 1U);
    }

    void send_frame(const Frame& frame) noexcept {
        for (std::size_t i = 0U; i < frame.size; ++i) {
            task.receive(frame.bytes[i]);
        }
    }

    rt::ControlTask task{demo_parameters()};

private:
    std::uint8_t counter_{0U};
};

}  // namespace test

#endif  // TESTS_SUPPORT_DEMO_LOOP_HPP
