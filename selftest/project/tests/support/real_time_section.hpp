/// @file real_time_section.hpp
/// @brief Counts what a real-time thread allocates and frees (M-12).

#ifndef TESTS_SUPPORT_REAL_TIME_SECTION_HPP
#define TESTS_SUPPORT_REAL_TIME_SECTION_HPP

#include <cstdint>

namespace test {

/// False in builds with AddressSanitizer, ThreadSanitizer or MemorySanitizer: they need their own allocator.
[[nodiscard]] bool counts_allocations() noexcept;

/// While it lives, every new and delete on this thread is counted. malloc() is covered by the rtsan preset.
class RealTimeSection final {
public:
    RealTimeSection() noexcept;
    ~RealTimeSection();
    RealTimeSection(const RealTimeSection&) = delete;
    RealTimeSection& operator=(const RealTimeSection&) = delete;

    [[nodiscard]] static std::uint64_t allocations() noexcept;
};

}  // namespace test

#endif  // TESTS_SUPPORT_REAL_TIME_SECTION_HPP
