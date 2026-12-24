/// @file main.cpp
/// @brief Stand-in for the product: parameter loader and a 1 kHz control loop on Linux.
///
///   rt_app --check-config <file>...   loads each file, as the product does at start-up
///   rt_app <file> <cycles>            runs the control loop
///
/// No sensor is connected here, so the loop stays in Mode::kWaiting and commands 0 V. The closed loop runs
/// in sim/. A real product also locks its memory and sets the priority and the core of the thread.

#include <pthread.h>

#include <array>
#include <atomic>
#include <cerrno>
#include <charconv>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <memory>
#include <string_view>
#include <system_error>

#include "rt/control_task.hpp"
#include "rt/parameters.hpp"

namespace {

constexpr std::int64_t kNsPerSecond{1'000'000'000};
constexpr std::int64_t kNsPerUs{1'000};
constexpr std::int64_t kPeriodNs{1'000'000};  // 1 kHz
constexpr float kReference{100.0F};           // rad/s

// The deepest call chain of control_thread() has a much lower limit: [[stack.thread]] in gate/gate.toml.
constexpr std::size_t kThreadStack{std::size_t{64U} * 1024U};

static_assert(std::atomic<float>::is_always_lock_free);  // C-06
std::atomic<float> actuator_volts{0.0F};                 // stands in for the output register

struct LoopContext final {
    rt::ControlTask* task{nullptr};
    std::uint32_t cycles{0U};
    std::int64_t overruns{0};
    bool timer_failed{false};
};

std::int64_t now_ns() noexcept {
    timespec now{};
    // Cannot fail: the clock exists and the pointer is valid.
    (void)clock_gettime(CLOCK_MONOTONIC, &now);
    return (std::int64_t{now.tv_sec} * kNsPerSecond) + now.tv_nsec;
}

/// Thread function: calls step() once per period, always at the same phase.
void* control_thread(void* const argument) noexcept {
    LoopContext& context = *static_cast<LoopContext*>(argument);
    std::int64_t next = now_ns() + kPeriodNs;
    for (std::uint32_t cycle = 0U; cycle < context.cycles; ++cycle) {
        const timespec wake{next / kNsPerSecond, next % kNsPerSecond};
        int error{0};
        do {
            error = clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &wake, nullptr);
        } while (error == EINTR);
        if (error != 0) {
            actuator_volts.store(0.0F, std::memory_order_relaxed);
            context.timer_failed = true;
            return nullptr;  // never run without a clock
        }
        const auto now_us = static_cast<std::uint32_t>(static_cast<std::uint64_t>(now_ns() / kNsPerUs));
        actuator_volts.store(context.task->step(now_us, kReference), std::memory_order_relaxed);
        next += kPeriodNs;
        const std::int64_t late = now_ns() - next;
        if (late > 0) {  // skip whole periods, keep the phase (LP-03)
            const std::int64_t missed = (late / kPeriodNs) + 1;
            context.overruns += missed;
            next += missed * kPeriodNs;
        }
    }
    actuator_volts.store(0.0F, std::memory_order_relaxed);
    return nullptr;
}

/// Reads and checks one parameter file. Prints the reason if it is refused.
bool load_file(const char* const path, rt::Parameters& parameters) noexcept {
    struct Close final {
        void operator()(std::FILE* const file) const noexcept {
            // Opened for reading only, so closing cannot lose data.
            (void)std::fclose(file);
        }
    };
    static std::array<char, 16384U> text{};  // start-up only, one thread: too large for a stack frame
    const std::unique_ptr<std::FILE, Close> file{std::fopen(path, "rb")};
    if (file == nullptr) {
        std::fprintf(stderr, "%s: cannot open\n", path);
        return false;
    }
    const std::size_t size = std::fread(text.data(), 1U, text.size(), file.get());
    if ((std::ferror(file.get()) != 0) || (size == text.size())) {
        std::fprintf(stderr, "%s: cannot read, or larger than %zu bytes\n", path, text.size() - 1U);
        return false;
    }
    const rt::LoadResult result = rt::load_parameters({text.data(), size}, parameters);
    if (result.error != rt::LoadError::kNone) {
        const std::string_view reason = rt::to_string(result.error);
        std::fprintf(stderr, "%s:%u: %.*s\n", path, result.line, static_cast<int>(reason.size()), reason.data());
        return false;
    }
    return true;
}

bool run(const rt::Parameters& parameters, const std::uint32_t cycles) noexcept {
    rt::ControlTask task{parameters};
    LoopContext context{&task, cycles};
    pthread_attr_t attributes{};
    pthread_t thread{};
    if ((pthread_attr_init(&attributes) != 0) || (pthread_attr_setstacksize(&attributes, kThreadStack) != 0) ||
        (pthread_create(&thread, &attributes, &control_thread, &context) != 0) ||
        (pthread_join(thread, nullptr) != 0)) {
        std::fputs("cannot run the control thread\n", stderr);
        return false;
    }
    std::uint32_t records{0U};
    while (task.next_record().has_value()) {
        ++records;
    }
    std::printf("%u cycles, %lld overruns, %u records\n", cycles, static_cast<long long>(context.overruns), records);
    return !context.timer_failed;
}

}  // namespace

int main(const int argc, char** const argv) {
    rt::Parameters parameters{};
    if ((argc >= 3) && (std::string_view{argv[1]} == "--check-config")) {
        bool all_good{true};
        for (int i = 2; i < argc; ++i) {
            all_good = load_file(argv[i], parameters) && all_good;
        }
        return all_good ? EXIT_SUCCESS : EXIT_FAILURE;
    }
    if (argc == 3) {
        const std::string_view number{argv[2]};
        std::uint32_t cycles{0U};
        const std::from_chars_result result = std::from_chars(number.data(), number.data() + number.size(), cycles);
        if ((result.ec == std::errc{}) && load_file(argv[1], parameters)) {
            return run(parameters, cycles) ? EXIT_SUCCESS : EXIT_FAILURE;
        }
        return EXIT_FAILURE;
    }
    std::fputs("usage: rt_app --check-config <file>... | rt_app <file> <cycles>\n", stderr);
    return EXIT_FAILURE;
}
