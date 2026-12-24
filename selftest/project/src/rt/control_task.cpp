#include "rt/control_task.hpp"

#include <algorithm>
#include <cmath>

namespace rt {

namespace {

/// Age of a time stamp, right across one wrap of the counter (TM-01). Negative: the stamp is newer.
std::int32_t elapsed_us(const std::uint32_t now, const std::uint32_t stamp) noexcept [[clang::nonblocking]] {
    // GCC and Clang wrap this conversion; C++20 requires it.
    return static_cast<std::int32_t>(now - stamp);
}

}  // namespace

ControlTask::ControlTask(const Parameters& parameters) noexcept
    : parameters_{parameters}, controller_{parameters.controller, 0.0F} {}

void ControlTask::receive(const std::uint8_t byte) noexcept [[clang::nonblocking]] {
    if (!decoder_.push(byte, telegram_)) {
        return;
    }
    const Sequence sequence = sequence_.check(telegram_.counter);
    if ((sequence == Sequence::kRepeated) || (sequence == Sequence::kWrong)) {
        return;
    }
    const std::optional<Measurement> measurement = speed_in(telegram_);
    if (measurement.has_value()) {
        measurement_.write(*measurement);
    }
}

bool ControlTask::usable(const Measurement& sample, const std::uint32_t now_us) const noexcept [[clang::nonblocking]] {
    const std::int32_t age_us = elapsed_us(now_us, sample.time_us);
    return (age_us >= 0) && (age_us <= parameters_.max_age_us) && (std::fabs(sample.speed) <= parameters_.max_speed);
}

float ControlTask::control(const Measurement& sample, const float reference, const bool is_usable) noexcept
    [[clang::nonblocking]] {
    constexpr float kSecondsPerUs{1.0e-6F};
    float dt{0.0F};  // no usable measurement: the controller holds its last output
    if (is_usable) {
        dt = static_cast<float>(elapsed_us(sample.time_us, last_time_us_)) * kSecondsPerUs;
        last_time_us_ = sample.time_us;
    }
    const PiOutput output = controller_.output(reference, sample.speed, dt);
    controller_.commit(output.u);
    return output.u;
}

float ControlTask::step(const std::uint32_t now_us, const float reference) noexcept [[clang::nonblocking]] {
    Measurement sample{};
    const bool is_fresh = measurement_.read(sample);
    const bool is_usable = is_fresh && usable(sample, now_us);
    // Stops one above the limit, so that it can never wrap to 0.
    missing_ = is_usable ? 0U : std::min(missing_ + 1U, parameters_.max_missing + 1U);

    float command{0.0F};
    if (mode_ == Mode::kRunning) {
        if (missing_ > parameters_.max_missing) {
            mode_ = Mode::kSafe;
        } else {
            command = control(sample, reference, is_usable);
        }
    } else if ((mode_ == Mode::kWaiting) && is_usable) {
        controller_.reset(0.0F, reference, sample.speed);
        last_time_us_ = sample.time_us;
        mode_ = Mode::kRunning;
    }

    if (!records_.push({now_us, missing_, lost_records_, sample.speed, command, mode_})) {
        ++lost_records_;
    }
    return command;
}

void ControlTask::restart() noexcept [[clang::nonblocking]] {
    mode_ = Mode::kWaiting;
    missing_ = 0U;
}

std::optional<CycleRecord> ControlTask::next_record() noexcept [[clang::nonblocking]] {
    return records_.pop();
}

}  // namespace rt
