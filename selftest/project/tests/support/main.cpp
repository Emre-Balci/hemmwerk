#include <array>
#include <atomic>
#include <cstddef>
#include <cstdio>
#include <cstdlib>

#include "support/check.hpp"

namespace {

struct Case final {
    const char* name{nullptr};
    test::Function function{nullptr};
};

struct Registry final {
    std::array<Case, 128U> cases{};
    std::size_t count{0U};
};

Registry& registry() noexcept {
    static Registry instance;
    return instance;
}

std::atomic<unsigned> failures{0U};

}  // namespace

test::Registrar::Registrar(const char* const name, const Function function) noexcept {
    Registry& all = registry();
    if (all.count == all.cases.size()) {
        std::fputs("too many test cases\n", stderr);
        std::abort();
    }
    all.cases[all.count] = {name, function};
    ++all.count;
}

void test::check(const bool passed, const char* const expression, const char* const file, const int line) noexcept {
    if (!passed) {
        failures.fetch_add(1U, std::memory_order_relaxed);
        std::fprintf(stderr, "%s:%d: failed: %s\n", file, line, expression);
    }
}

int main() {
    const Registry& all = registry();
    for (std::size_t i = 0U; i < all.count; ++i) {
        const unsigned before = failures.load();
        all.cases[i].function();
        std::printf("%s %s\n", (failures.load() == before) ? "passed" : "FAILED", all.cases[i].name);
        std::fflush(stdout);
    }
    std::printf("%zu test cases, %u failed checks\n", all.count, failures.load());
    // A program without test cases proves nothing, so it fails too.
    return ((all.count > 0U) && (failures.load() == 0U)) ? EXIT_SUCCESS : EXIT_FAILURE;
}
