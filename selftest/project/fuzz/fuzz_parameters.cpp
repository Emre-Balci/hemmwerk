/// @file fuzz_parameters.cpp
/// @brief Feeds arbitrary text to the parameter loader. The files in config/ are the starting points.

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <string>

#include "rt/parameters.hpp"

namespace {

void require(const bool holds) noexcept {
    if (!holds) {
        __builtin_trap();
    }
}

}  // namespace

extern "C" int LLVMFuzzerTestOneInput(const std::uint8_t* const data, const std::size_t size) {
    // A copy of exactly this size, so that AddressSanitizer sees a read past the end.
    const std::string text(data, data + size);
    rt::Parameters p{};
    const rt::LoadResult result = rt::load_parameters(text, p);
    require(!rt::to_string(result.error).empty());
    if (result.error == rt::LoadError::kNone) {
        const rt::PiConfig& c = p.controller;
        require(std::isfinite(c.kp) && std::isfinite(c.ki) && std::isfinite(c.du_max));
        require((c.u_min < c.u_max) && (c.dt_min > 0.0F) && (c.dt_min <= c.dt_max));
        require((c.kt > 0.0F) && ((c.kt * c.dt_max) <= 1.0F));
        require((p.max_missing >= 1U) && (p.max_age_us >= 100) && (p.max_speed > 0.0F));
    }
    return 0;
}
