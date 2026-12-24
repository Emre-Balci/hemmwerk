#include <cstdint>
#include <memory>
#include <new>

#include "support/check.hpp"
#include "support/demo_loop.hpp"
#include "support/real_time_section.hpp"

namespace {

// A pointer that goes here is used, so the compiler cannot remove its new and delete.
void* volatile escape{nullptr};

}  // namespace

// The rtsan preset also stops this program if one of the functions locks, sleeps or calls malloc().
TEST_CASE(control_loop_never_allocates) {
    test::DemoLoop loop{};
    const test::RealTimeSection section{};
    std::uint32_t records{0U};
    for (std::uint32_t i = 1U; i <= 5000U; ++i) {
        const std::uint32_t now_us = i * 1000U;
        const bool gap = (i % 1000U) > 950U;  // long enough for the safe state
        if (!gap) {
            loop.send(now_us - 100U, 90000);
        }
        if ((i % 1000U) == 0U) {
            loop.task.restart();
        }
        (void)loop.task.step(now_us, 100.0F);  // only the allocations matter here
        if (loop.task.next_record().has_value()) {
            ++records;
        }
    }
    CHECK(test::RealTimeSection::allocations() == 0U);
    CHECK(records == 5000U);
}

// The counter itself must work, otherwise the test above proves nothing.
TEST_CASE(section_counts_every_form_of_new_and_delete) {
    if (!test::counts_allocations()) {
        return;
    }
    struct alignas(64) Wide final {
        char bytes[64];
    };
    const test::RealTimeSection section{};
    const auto counted = [](auto* const memory) noexcept {
        escape = memory;
        const std::uint64_t after_new = test::RealTimeSection::allocations();
        delete memory;
        CHECK(test::RealTimeSection::allocations() == after_new + 1U);
        return after_new;
    };
    CHECK(counted(::new int{1}) == 1U);
    CHECK(counted(::new Wide{}) == 3U);
    CHECK(counted(::new (std::nothrow) int{1}) == 5U);
    const std::unique_ptr<int[]> array{::new int[8]};
    escape = array.get();
    CHECK(test::RealTimeSection::allocations() == 7U);
}
