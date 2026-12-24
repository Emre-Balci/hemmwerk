/// @file closed_loop.cpp
/// @brief Closed-loop simulation: the ControlTask of the product drives a motor model.
///
///   closed_loop --short   every scenario once; runs on every merge
///   closed_loop --full    many motors, start times and random faults; runs every night

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <optional>
#include <random>
#include <string_view>

#include "rt/control_task.hpp"
#include "support/demo_loop.hpp"
#include "support/telegram_bytes.hpp"

namespace {

constexpr double kReference{100.0};  // rad/s
constexpr double kCycleSeconds{0.001};
constexpr std::uint32_t kCycleUs{1000U};
constexpr std::uint32_t kDelayUs{100U};  // a measurement is this old when the control cycle starts
constexpr std::uint32_t kCycles{4000U};
constexpr std::uint32_t kGapStart{2000U};

struct Scenario final {
    const char* name{""};
    double gain{10.0};             // motor: rad/s per V
    double time_constant{0.1};     // motor: s
    double lost{0.0};              // share of telegrams that never arrive
    double corrupted{0.0};         // share of telegrams with one wrong bit
    std::uint32_t start_us{0U};    // time of the controller's clock at the start
    std::uint32_t gap_cycles{0U};  // cycles without any telegram, from kGapStart on
    std::uint32_t seed{1U};
};

/// What must hold in every scenario. Returns the first violation, or an empty text.
class Judge final {
public:
    explicit Judge(const Scenario& scenario) noexcept : scenario_{scenario} {}

    void cycle(const std::uint32_t i, const double speed, const rt::CycleRecord& record) noexcept {
        const auto command = static_cast<double>(record.command);
        expect(std::isfinite(command) && (std::fabs(command) <= 24.0), "command outside its range");
        expect(speed < (1.25 * kReference), "more than 25 % overshoot");
        const auto limit = std::uint64_t{test::demo_parameters().max_missing};
        const bool long_gap = scenario_.gap_cycles > limit;
        if (long_gap && (i >= kGapStart)) {
            const bool is_safe = (record.mode == rt::Mode::kSafe) && (std::fabs(command) < 1.0e-6);
            expect(is_safe || (i < (kGapStart + limit)), "no safe state in a long gap");
        } else if (i > 100U) {
            expect(record.mode == rt::Mode::kRunning, "the loop did not stay closed");
        }
        if (!long_gap && (i >= (kCycles - 500U))) {
            expect(std::fabs(speed - kReference) < (0.02 * kReference), "speed is not within 2 % at the end");
        }
    }

    [[nodiscard]] std::string_view violation() const noexcept {
        return violation_;
    }

private:
    void expect(const bool holds, const std::string_view text) noexcept {
        if (!holds && violation_.empty()) {
            violation_ = text;
        }
    }

    const Scenario& scenario_;
    std::string_view violation_{};
};

std::string_view simulate(const Scenario& scenario) {
    std::mt19937 random{scenario.seed};
    std::uniform_real_distribution<double> share{0.0, 1.0};
    test::DemoLoop loop{};
    Judge judge{scenario};
    double speed{0.0};
    std::uint8_t counter{0U};
    for (std::uint32_t i = 0U; i < kCycles; ++i) {
        const std::uint32_t now_us = scenario.start_us + (i * kCycleUs);
        const auto mrad = static_cast<std::int32_t>(std::lround(speed * 1000.0));
        test::Frame frame = test::encode_speed(counter, now_us - kDelayUs, mrad);
        counter = (counter == rt::kMaxCounter) ? std::uint8_t{0U} : static_cast<std::uint8_t>(counter + 1U);
        const bool in_gap = (i >= kGapStart) && ((i - kGapStart) < scenario.gap_cycles);
        const bool is_lost = share(random) < scenario.lost;
        if (share(random) < scenario.corrupted) {
            const std::uint32_t bit =
                static_cast<std::uint32_t>(random()) % static_cast<std::uint32_t>(frame.size * 8U);
            frame.bytes[bit / 8U] = static_cast<std::uint8_t>(frame.bytes[bit / 8U] ^ (1U << (bit % 8U)));
        }
        if (!in_gap && !is_lost) {
            loop.send_frame(frame);
        }
        const auto command = static_cast<double>(loop.task.step(now_us, static_cast<float>(kReference)));
        const std::optional<rt::CycleRecord> record = loop.task.next_record();
        if (!record.has_value()) {
            return "a cycle left no record";
        }
        judge.cycle(i, speed, *record);
        speed += (((scenario.gain * command) - speed) * kCycleSeconds) / scenario.time_constant;
    }
    return judge.violation();
}

bool run(const Scenario& scenario) {
    const std::string_view violation = simulate(scenario);
    if (violation.empty()) {
        return true;
    }
    std::printf("FAILED %s: %.*s (gain %g, time constant %g, lost %g, corrupted %g, start %u, seed %u)\n",
                scenario.name, static_cast<int>(violation.size()), violation.data(), scenario.gain,
                scenario.time_constant, scenario.lost, scenario.corrupted, scenario.start_us, scenario.seed);
    return false;
}

constexpr std::uint32_t kJustBeforeWrap{0U - (1500U * kCycleUs)};

struct Totals final {
    std::uint32_t runs{0U};
    std::uint32_t failed{0U};

    void add(const bool passed) noexcept {
        ++runs;
        failed += passed ? 0U : 1U;
    }
};

void run_short(Totals& totals) {
    totals.add(run({"nominal"}));
    totals.add(run({"strong motor", 13.0, 0.07}));
    totals.add(run({"weak motor", 7.0, 0.13}));
    totals.add(run({"one telegram in five lost", 10.0, 0.1, 0.2}));
    totals.add(run({"one telegram in ten corrupted", 10.0, 0.1, 0.0, 0.1}));
    totals.add(run({"clock wraps", 10.0, 0.1, 0.0, 0.0, kJustBeforeWrap}));
    totals.add(run({"short gap", 10.0, 0.1, 0.0, 0.0, 0U, 8U}));
    totals.add(run({"long gap", 10.0, 0.1, 0.0, 0.0, 0U, 200U}));
}

void run_full(Totals& totals) {
    for (std::uint32_t seed = 1U; seed <= 25U; ++seed) {
        for (const double gain : {7.0, 10.0, 13.0}) {
            for (const double time_constant : {0.07, 0.1, 0.13}) {
                for (const double lost : {0.0, 0.05, 0.2}) {
                    for (const double corrupted : {0.0, 0.05}) {
                        for (const std::uint32_t start_us : {0U, kJustBeforeWrap}) {
                            for (const std::uint32_t gap : {0U, 200U}) {
                                totals.add(run({"sweep", gain, time_constant, lost, corrupted, start_us, gap, seed}));
                            }
                        }
                    }
                }
            }
        }
    }
}

}  // namespace

int main(const int argc, char** const argv) {
    const std::string_view mode{(argc == 2) ? argv[1] : ""};
    Totals totals{};
    if (mode == "--short") {
        run_short(totals);
    } else if (mode == "--full") {
        run_short(totals);
        run_full(totals);
    } else {
        std::fputs("usage: closed_loop --short | --full\n", stderr);
        return EXIT_FAILURE;
    }
    std::printf("%u simulated runs, %u failed\n", totals.runs, totals.failed);
    return (totals.failed == 0U) ? EXIT_SUCCESS : EXIT_FAILURE;
}
