/// @file latest_value.hpp
/// @brief Hands the newest value from one writer thread to one reader thread. Both sides are wait-free.

#ifndef RT_LATEST_VALUE_HPP
#define RT_LATEST_VALUE_HPP

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <type_traits>

namespace rt {

template <class T>
class LatestValue final {
    static_assert(std::is_trivially_copyable_v<T>);
    static_assert(std::atomic<std::uint8_t>::is_always_lock_free);  // C-06

public:
    /// Writer only.
    void write(const T& value) noexcept [[clang::nonblocking]] {
        slots_[back_].value = value;
        const auto mine = static_cast<std::uint8_t>(back_ | kFresh);
        back_ = static_cast<std::uint8_t>(middle_.exchange(mine, std::memory_order_acq_rel) & kIndex);
    }

    /// Reader only. True if the value is new; if not, `out` gets the previous one again.
    [[nodiscard]] bool read(T& out) noexcept [[clang::nonblocking]] {
        const bool fresh = (middle_.load(std::memory_order_relaxed) & kFresh) != 0U;
        if (fresh) {
            front_ = static_cast<std::uint8_t>(middle_.exchange(front_, std::memory_order_acq_rel) & kIndex);
        }
        out = slots_[front_].value;
        return fresh;
    }

private:
    static constexpr std::size_t kCacheLine{64U};
    static constexpr std::uint8_t kIndex{3U};
    static constexpr std::uint8_t kFresh{4U};  // the middle slot holds a value that nobody has read

    struct alignas(kCacheLine) Slot final {
        T value{};
    };

    std::array<Slot, 3U> slots_{};
    alignas(kCacheLine) std::atomic<std::uint8_t> middle_{1U};
    alignas(kCacheLine) std::uint8_t back_{0U};   // writer only
    alignas(kCacheLine) std::uint8_t front_{2U};  // reader only
};

}  // namespace rt

#endif  // RT_LATEST_VALUE_HPP
