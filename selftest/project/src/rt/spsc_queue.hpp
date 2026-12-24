/// @file spsc_queue.hpp
/// @brief Wait-free queue from one producer thread to one consumer thread.

#ifndef RT_SPSC_QUEUE_HPP
#define RT_SPSC_QUEUE_HPP

#include <array>
#include <atomic>
#include <cstddef>
#include <optional>
#include <type_traits>

namespace rt {

template <class T, std::size_t N>
class SpscQueue final {
    static_assert((N > 0U) && ((N & (N - 1U)) == 0U), "N must be a power of two");
    static_assert(std::is_trivially_copyable_v<T>);
    static_assert(std::atomic<std::size_t>::is_always_lock_free);  // C-06

public:
    /// Producer only. False when the queue is full: the caller counts the loss.
    [[nodiscard]] bool push(const T& value) noexcept [[clang::nonblocking]] {
        const std::size_t head = head_.load(std::memory_order_relaxed);
        if ((head - tail_cache_) == N) {
            tail_cache_ = tail_.load(std::memory_order_acquire);
            if ((head - tail_cache_) == N) {
                return false;
            }
        }
        buffer_[head & (N - 1U)] = value;
        head_.store(head + 1U, std::memory_order_release);
        return true;
    }

    /// Consumer only. Without a value when the queue is empty.
    [[nodiscard]] std::optional<T> pop() noexcept [[clang::nonblocking]] {
        const std::size_t tail = tail_.load(std::memory_order_relaxed);
        if (tail == head_cache_) {
            head_cache_ = head_.load(std::memory_order_acquire);
            if (tail == head_cache_) {
                return std::nullopt;
            }
        }
        const T value = buffer_[tail & (N - 1U)];
        tail_.store(tail + 1U, std::memory_order_release);
        return value;
    }

private:
    static constexpr std::size_t kCacheLine{64U};

    alignas(kCacheLine) std::atomic<std::size_t> head_{0U};  // written by the producer
    std::size_t tail_cache_{0U};                             // the producer's copy of tail_
    alignas(kCacheLine) std::atomic<std::size_t> tail_{0U};  // written by the consumer
    std::size_t head_cache_{0U};                             // the consumer's copy of head_
    alignas(kCacheLine) std::array<T, N> buffer_{};
};

}  // namespace rt

#endif  // RT_SPSC_QUEUE_HPP
