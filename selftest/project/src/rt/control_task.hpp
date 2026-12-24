/// @file control_task.hpp
/// @brief One control cycle: newest measurement in, actuator command out.

#ifndef RT_CONTROL_TASK_HPP
#define RT_CONTROL_TASK_HPP

#include <cstddef>
#include <cstdint>
#include <optional>

#include "rt/latest_value.hpp"
#include "rt/parameters.hpp"
#include "rt/pi_controller.hpp"
#include "rt/spsc_queue.hpp"
#include "rt/telegram.hpp"

namespace rt {

enum class Mode : std::uint8_t {
    kWaiting,  // no usable measurement yet: the command is 0
    kRunning,  // closed loop
    kSafe      // too many measurements were missing: the command is 0 until restart()
};

struct CycleRecord final {
    std::uint32_t time_us{0U};
    std::uint32_t missing{0U};  // cycles without a usable measurement
    std::uint32_t lost{0U};     // records that did not fit into the queue so far
    float speed{0.0F};
    float command{0.0F};
    Mode mode{Mode::kWaiting};
};

class ControlTask final {
public:
    explicit ControlTask(const Parameters& parameters) noexcept;

    /// Receiver thread only: one byte from the sensor.
    void receive(std::uint8_t byte) noexcept [[clang::nonblocking]];

    /// Real-time thread only: one control cycle. Returns the command for the actuator in volts.
    [[nodiscard]] float step(std::uint32_t now_us, float reference) noexcept [[clang::nonblocking]];

    /// Real-time thread only: leaves the safe state and waits for a usable measurement.
    void restart() noexcept [[clang::nonblocking]];

    /// Telemetry thread only.
    [[nodiscard]] std::optional<CycleRecord> next_record() noexcept [[clang::nonblocking]];

private:
    static constexpr std::size_t kRecords{64U};
    static constexpr std::uint8_t kMaxStep{4U};  // up to three telegrams in a row may be lost

    [[nodiscard]] bool usable(const Measurement& sample, std::uint32_t now_us) const noexcept [[clang::nonblocking]];
    [[nodiscard]] float control(const Measurement& sample, float reference, bool is_usable) noexcept
        [[clang::nonblocking]];

    Parameters parameters_;

    // Receiver thread.
    TelegramDecoder decoder_{};
    SequenceCheck sequence_{kMaxStep};
    Telegram telegram_{};

    // Between the threads.
    LatestValue<Measurement> measurement_{};
    SpscQueue<CycleRecord, kRecords> records_{};

    // Real-time thread.
    PiController controller_;
    Mode mode_{Mode::kWaiting};
    std::uint32_t missing_{0U};
    std::uint32_t lost_records_{0U};
    std::uint32_t last_time_us_{0U};
};

}  // namespace rt

#endif  // RT_CONTROL_TASK_HPP
