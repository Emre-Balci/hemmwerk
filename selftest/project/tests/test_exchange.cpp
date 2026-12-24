#include <atomic>
#include <cstdint>
#include <optional>
#include <thread>

#include "rt/latest_value.hpp"
#include "rt/spsc_queue.hpp"
#include "support/check.hpp"

namespace {

/// Two halves that belong together: a torn copy shows.
struct Pair final {
    std::uint64_t value{0U};
    std::uint64_t inverse{~std::uint64_t{0U}};
};

Pair pair(const std::uint64_t value) noexcept {
    return {value, ~value};
}

constexpr std::uint64_t kMessages{200'000U};

}  // namespace

TEST_CASE(queue_keeps_the_order_and_reports_when_it_is_full) {
    rt::SpscQueue<int, 4U> queue{};
    CHECK(!queue.pop().has_value());
    for (int round = 0; round < 5; ++round) {
        for (int i = 0; i < 4; ++i) {
            CHECK(queue.push(i));
        }
        CHECK(!queue.push(99));
        for (int i = 0; i < 4; ++i) {
            const std::optional<int> value = queue.pop();
            CHECK(value.has_value() && (*value == i));
        }
        CHECK(!queue.pop().has_value());
    }
}

TEST_CASE(queue_works_between_two_threads) {
    rt::SpscQueue<Pair, 64U> queue{};
    std::thread producer{[&queue]() noexcept {
        for (std::uint64_t i = 1U; i <= kMessages; ++i) {
            while (!queue.push(pair(i))) {
                std::this_thread::yield();
            }
        }
    }};
    std::uint64_t errors{0U};
    for (std::uint64_t i = 1U; i <= kMessages; ++i) {
        std::optional<Pair> message = queue.pop();
        while (!message.has_value()) {
            std::this_thread::yield();
            message = queue.pop();
        }
        if ((message->value != i) || (message->inverse != ~i)) {
            ++errors;
        }
    }
    producer.join();
    CHECK(errors == 0U);
}

TEST_CASE(latest_value_gives_the_newest_value_once_as_new) {
    rt::LatestValue<int> latest{};
    int value{-1};
    CHECK(!latest.read(value));
    CHECK(value == 0);
    latest.write(1);
    latest.write(2);
    CHECK(latest.read(value));
    CHECK(value == 2);
    value = -1;
    CHECK(!latest.read(value));
    CHECK(value == 2);
    for (int i = 3; i < 10; ++i) {
        latest.write(i);
        CHECK(latest.read(value));
        CHECK(value == i);
    }
}

TEST_CASE(latest_value_works_between_two_threads) {
    rt::LatestValue<Pair> latest{};
    std::atomic<bool> done{false};
    std::thread writer{[&latest, &done]() noexcept {
        for (std::uint64_t i = 1U; i <= kMessages; ++i) {
            latest.write(pair(i));
        }
        done.store(true, std::memory_order_release);
    }};
    std::uint64_t errors{0U};
    std::uint64_t last{0U};
    bool finished{false};
    while (!finished) {
        finished = done.load(std::memory_order_acquire);
        Pair value{};
        const bool fresh = latest.read(value);
        if ((value.inverse != ~value.value) || (value.value < last) || (fresh && (value.value == last))) {
            ++errors;
        }
        last = value.value;
    }
    writer.join();
    CHECK(errors == 0U);
    CHECK(last == kMessages);  // the newest value is never lost
}
