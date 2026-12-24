#include "support/real_time_section.hpp"

#include <cstddef>
#include <cstdlib>
#include <new>

namespace {

thread_local bool inside{false};
thread_local std::uint64_t count{0U};

}  // namespace

test::RealTimeSection::RealTimeSection() noexcept {
    count = 0U;
    inside = true;
}

test::RealTimeSection::~RealTimeSection() {
    inside = false;
}

std::uint64_t test::RealTimeSection::allocations() noexcept {
    return count;
}

#if defined(RT_KEEP_ALLOCATOR)

bool test::counts_allocations() noexcept {
    return false;
}

#else

bool test::counts_allocations() noexcept {
    return true;
}

namespace {

void note() noexcept {
    if (inside) {
        ++count;
    }
}

void* checked(void* const memory) noexcept {
    if (memory == nullptr) {
        std::abort();
    }
    return memory;
}

}  // namespace

// By default, the array and nothrow forms call these.
void* operator new(const std::size_t size) {
    note();
    return checked(std::malloc((size > 0U) ? size : 1U));
}

void* operator new(const std::size_t size, const std::align_val_t alignment) {
    note();
    const auto step = static_cast<std::size_t>(alignment);
    return checked(std::aligned_alloc(step, ((size + step) - 1U) & ~(step - 1U)));
}

void operator delete(void* const memory) noexcept {
    note();
    std::free(memory);
}

void operator delete(void* const memory, const std::align_val_t /*alignment*/) noexcept {
    note();
    std::free(memory);
}

void operator delete(void* const memory, const std::size_t /*size*/) noexcept {
    ::operator delete(memory);
}

void operator delete(void* const memory, const std::size_t /*size*/, const std::align_val_t alignment) noexcept {
    ::operator delete(memory, alignment);
}

#endif
