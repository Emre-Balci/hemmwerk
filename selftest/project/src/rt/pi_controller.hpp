/// @file pi_controller.hpp
/// @brief PI controller with output limits, rate limit, anti-windup and bumpless start.

#ifndef RT_PI_CONTROLLER_HPP
#define RT_PI_CONTROLLER_HPP

#include <algorithm>
#include <cmath>

namespace rt {

/// Checked once, by load_parameters().
struct PiConfig final {
    float kp{0.0F};      // output per unit of error
    float ki{0.0F};      // output per unit of error and second
    float kt{0.0F};      // anti-windup gain in 1/s: 0 < kt * dt_max <= 1
    float u_min{0.0F};   // range of the output
    float u_max{0.0F};   //
    float du_max{0.0F};  // largest change of the output per second
    float dt_min{0.0F};  // accepted sample interval in seconds
    float dt_max{0.0F};  //
};

struct PiOutput final {
    float u{0.0F};
    bool valid{false};
};

/// In every cycle: output(), write the actuator, then commit() what was really written.
class PiController final {
public:
    PiController(const PiConfig& config, const float u_now) noexcept : config_{config} {
        reset(u_now, 0.0F, 0.0F);
    }

    /// At start, at a mode change and after a long dropout: begin from the output now in force.
    void reset(const float u_now, const float reference, const float measured) noexcept [[clang::nonblocking]] {
        last_ = limit(u_now, last_);
        // Not limited: the integrator may have to lie outside the range of the output.
        const float integrator = last_ - (config_.kp * (reference - measured));
        integrator_ = std::isfinite(integrator) ? integrator : last_;
        ready_ = false;
    }

    /// Not valid: holds the last output. The caller limits how long.
    [[nodiscard]] PiOutput output(const float reference, const float measured, const float dt) noexcept
        [[clang::nonblocking]] {
        error_ = reference - measured;
        wanted_ = (config_.kp * error_) + integrator_;
        ready_ = std::isfinite(wanted_) && std::isfinite(dt) && (dt > 0.0F);
        if (!ready_) {
            return {last_, false};
        }
        dt_ = std::clamp(dt, config_.dt_min, config_.dt_max);
        const float step = config_.du_max * dt_;
        const float low = std::max(config_.u_min, last_ - step);
        const float high = std::min(config_.u_max, last_ + step);
        return {std::clamp(wanted_, low, high), true};
    }

    /// `applied` is what the output stage really sent, after all limits. Call it in every cycle.
    void commit(const float applied) noexcept [[clang::nonblocking]] {
        last_ = limit(applied, last_);
        const bool update = ready_ && std::isfinite(applied);
        ready_ = false;
        if (!update) {
            return;  // the integrator stays frozen
        }
        const float integrator = integrator_ + (dt_ * ((config_.ki * error_) + (config_.kt * (applied - wanted_))));
        if (std::isfinite(integrator)) {
            integrator_ = integrator;
        }
    }

private:
    /// std::clamp lets NaN through, so replace it first.
    [[nodiscard]] float limit(const float value, const float fallback) const noexcept [[clang::nonblocking]] {
        return std::clamp(std::isfinite(value) ? value : fallback, config_.u_min, config_.u_max);
    }

    PiConfig config_;
    float integrator_{0.0F};
    float last_{0.0F};
    float error_{0.0F};
    float wanted_{0.0F};
    float dt_{0.0F};
    bool ready_{false};
};

}  // namespace rt

#endif  // RT_PI_CONTROLLER_HPP
