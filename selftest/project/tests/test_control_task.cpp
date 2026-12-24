#include <atomic>
#include <cmath>
#include <cstdint>
#include <optional>
#include <thread>

#include "rt/control_task.hpp"
#include "support/check.hpp"
#include "support/demo_loop.hpp"

namespace {

constexpr float kReference{100.0F};
constexpr std::uint32_t kCycleUs{1000U};

bool near(const float a, const float b) noexcept {
    return std::fabs(a - b) < 1.0e-3F;
}

rt::CycleRecord newest_record(rt::ControlTask& task) noexcept {
    rt::CycleRecord newest{};
    for (std::optional<rt::CycleRecord> record = task.next_record(); record.has_value(); record = task.next_record()) {
        newest = *record;
    }
    return newest;
}

/// Runs until the loop is closed: two cycles with a measurement of 0 rad/s. Returns the second command.
float start(test::DemoLoop& loop, const std::uint32_t now_us) noexcept {
    loop.send(now_us - 100U, 0);
    CHECK(near(loop.task.step(now_us, kReference), 0.0F));  // the first measurement only starts the loop
    loop.send(now_us + kCycleUs - 100U, 0);
    return loop.task.step(now_us + kCycleUs, kReference);
}

}  // namespace

TEST_CASE(waits_for_the_first_measurement) {
    test::DemoLoop loop{};
    for (std::uint32_t i = 0U; i < 50U; ++i) {
        CHECK(near(loop.task.step(i * kCycleUs, kReference), 0.0F));
    }
    const rt::CycleRecord record = newest_record(loop.task);
    CHECK(record.mode == rt::Mode::kWaiting);
    CHECK(record.missing == 11U);  // stops one above the limit
}

TEST_CASE(closes_the_loop) {
    test::DemoLoop loop{};
    // The controller starts from 0 V and may change its output by 2 V per ms.
    CHECK(near(start(loop, 5000U), 0.0F));
    // The integral part of one cycle: 1 V per rad * 100 rad/s * 0.001 s.
    loop.send(6900U, 0);
    CHECK(near(loop.task.step(7000U, kReference), 0.1F));
    loop.send(7900U, 0);
    CHECK(near(loop.task.step(8000U, kReference), 0.2F));
    loop.send(8900U, 0);
    CHECK(near(loop.task.step(9000U, kReference), 0.3F));
    const rt::CycleRecord record = newest_record(loop.task);
    CHECK(record.mode == rt::Mode::kRunning);
    CHECK(record.time_us == 9000U);
    CHECK(record.missing == 0U);
    CHECK(record.lost == 0U);
    CHECK(near(record.command, 0.3F));
}

TEST_CASE(holds_the_command_during_a_short_gap) {
    test::DemoLoop loop{};
    (void)start(loop, 5000U);  // only the state matters here
    loop.send(6900U, 0);
    const float before = loop.task.step(7000U, kReference);
    for (std::uint32_t i = 1U; i <= 10U; ++i) {
        CHECK(near(loop.task.step(7000U + (i * kCycleUs), kReference), before));
        CHECK(newest_record(loop.task).missing == i);
    }
    loop.send(17900U, 0);
    CHECK(loop.task.step(18000U, kReference) > before);
    CHECK(newest_record(loop.task).mode == rt::Mode::kRunning);
}

TEST_CASE(goes_to_the_safe_state_after_a_long_gap) {
    test::DemoLoop loop{};
    (void)start(loop, 5000U);  // only the state matters here
    for (std::uint32_t i = 1U; i <= 10U; ++i) {
        (void)loop.task.step(6000U + (i * kCycleUs), kReference);  // only the state matters here
        CHECK(newest_record(loop.task).mode == rt::Mode::kRunning);
    }
    CHECK(near(loop.task.step(17000U, kReference), 0.0F));
    CHECK(newest_record(loop.task).mode == rt::Mode::kSafe);
    // Good measurements do not end the safe state. restart() does.
    loop.send(17900U, 0);
    CHECK(near(loop.task.step(18000U, kReference), 0.0F));
    CHECK(newest_record(loop.task).mode == rt::Mode::kSafe);
    CHECK(near(loop.task.step(19000U, kReference), 0.0F));
    CHECK(near(loop.task.step(20000U, kReference), 0.0F));
    CHECK(newest_record(loop.task).missing == 2U);
    loop.task.restart();
    CHECK(near(loop.task.step(21000U, kReference), 0.0F));
    CHECK(newest_record(loop.task).missing == 1U);  // counts from the restart
    loop.send(21900U, 0);
    CHECK(near(loop.task.step(22000U, kReference), 0.0F));
    CHECK(newest_record(loop.task).mode == rt::Mode::kRunning);
}

TEST_CASE(refuses_measurements_that_cannot_be_right) {
    struct Sample final {
        std::uint32_t time_us;
        std::int32_t mrad;
        bool usable;
    };
    constexpr std::uint32_t kNow{100000U};
    constexpr Sample kSamples[] = {
        {kNow, 0, true},       {kNow - 3000U, 0, true}, {kNow - 3001U, 0, false},  // too old
        {kNow + 1U, 0, false},                                                     // from the future
        {kNow, 256000, true},  {kNow, 256001, false},                              // too fast
        {kNow, -256000, true}, {kNow, -256001, false},
    };
    for (const Sample& sample : kSamples) {
        test::DemoLoop loop{};
        loop.send(sample.time_us, sample.mrad);
        (void)loop.task.step(kNow, kReference);  // the record shows more than the command
        const rt::CycleRecord record = newest_record(loop.task);
        CHECK(record.mode == (sample.usable ? rt::Mode::kRunning : rt::Mode::kWaiting));
        CHECK(record.missing == (sample.usable ? 0U : 1U));
    }
}

TEST_CASE(ignores_repeated_and_foreign_telegrams) {
    test::DemoLoop loop{};
    loop.send_frame(test::encode_speed(3U, 900U, 0));
    CHECK(near(loop.task.step(1000U, kReference), 0.0F));
    CHECK(newest_record(loop.task).missing == 0U);
    loop.send_frame(test::encode_speed(3U, 1900U, 0));  // the same counter again
    CHECK(near(loop.task.step(2000U, kReference), 0.0F));
    CHECK(newest_record(loop.task).missing == 1U);
    loop.send_frame(test::encode_speed(8U, 2900U, 0));  // four telegrams are missing
    CHECK(near(loop.task.step(3000U, kReference), 0.0F));
    CHECK(newest_record(loop.task).missing == 2U);
    loop.send_frame(test::encode({rt::kSpeedId + 1U, 2U, 9U, {}}));  // not a speed telegram
    CHECK(near(loop.task.step(4000U, kReference), 0.0F));
    CHECK(newest_record(loop.task).missing == 3U);
    loop.send_frame(test::encode_speed(13U, 4900U, 0));  // three telegrams are missing: accepted
    CHECK(near(loop.task.step(5000U, kReference), 0.0F));
    CHECK(newest_record(loop.task).missing == 0U);
}

TEST_CASE(works_across_the_wrap_of_the_clock) {
    test::DemoLoop loop{};
    const std::uint32_t begin = 0U - (20U * kCycleUs);
    for (std::uint32_t i = 0U; i < 40U; ++i) {
        const std::uint32_t now_us = begin + (i * kCycleUs);
        loop.send(now_us - 100U, 0);
        const float command = loop.task.step(now_us, kReference);
        CHECK((i < 2U) || (command > 0.0F));
        CHECK(newest_record(loop.task).missing == 0U);
    }
}

TEST_CASE(counts_records_that_nobody_fetched) {
    test::DemoLoop loop{};
    for (std::uint32_t i = 0U; i < 67U; ++i) {
        (void)loop.task.step(i * kCycleUs, kReference);  // only the records matter here
    }
    CHECK(newest_record(loop.task).time_us == 63U * kCycleUs);
    (void)loop.task.step(0U, kReference);  // only the record matters here
    CHECK(newest_record(loop.task).lost == 3U);
}

TEST_CASE(runs_with_a_thread_on_each_side) {
    constexpr std::uint32_t kCycles{20'000U};
    test::DemoLoop loop{};
    std::atomic<std::uint32_t> clock_us{0U};
    std::atomic<bool> done{false};
    std::thread sensor{[&loop, &clock_us, &done]() noexcept {
        while (!done.load(std::memory_order_acquire)) {
            loop.send(clock_us.load(std::memory_order_relaxed), 50000);
        }
    }};
    std::uint32_t records{0U};
    std::thread telemetry{[&loop, &done, &records]() noexcept {
        bool finished{false};
        while (!finished) {
            finished = done.load(std::memory_order_acquire);
            while (loop.task.next_record().has_value()) {
                ++records;
            }
        }
    }};
    std::uint32_t wrong{0U};
    for (std::uint32_t i = 1U; i <= kCycles; ++i) {
        clock_us.store(i * kCycleUs, std::memory_order_relaxed);
        const float command = loop.task.step(i * kCycleUs, kReference);
        if (!(std::fabs(command) <= 24.0F)) {
            ++wrong;
        }
    }
    done.store(true, std::memory_order_release);
    sensor.join();
    telemetry.join();
    CHECK(wrong == 0U);
    CHECK(records > 0U);
    CHECK(records <= kCycles);
}
