/// @file parameters.hpp
/// @brief Loads and checks the parameter file. Runs once at start-up, never in the control loop.

#ifndef RT_PARAMETERS_HPP
#define RT_PARAMETERS_HPP

#include <cstdint>
#include <string_view>

#include "rt/pi_controller.hpp"

namespace rt {

struct Parameters final {
    PiConfig controller{};
    float max_speed{0.0F};          // rad/s: a faster measurement is not plausible
    std::int32_t max_age_us{0};     // oldest measurement that the controller may use
    std::uint32_t max_missing{0U};  // cycles without a usable measurement until the safe state
};

enum class LoadError : std::uint8_t {
    kNone,
    kBadLine,       // not "name = value"
    kUnknownName,   // probably a typing error, so never ignored
    kDuplicate,     // two values for one name
    kBadNumber,     //
    kOutOfRange,    // outside the range in parameters.cpp, or not a number
    kMissing,       // a name has no value: there are no hidden defaults
    kInconsistent,  // each value is fine, but they do not fit together
};

struct [[nodiscard]] LoadResult final {
    LoadError error{LoadError::kNone};
    std::uint32_t line{0U};  // 1 is the first line; 0 if the error has no single line
};

/// Changes `out` only if the whole text is valid. Text after # is a comment.
LoadResult load_parameters(std::string_view text, Parameters& out) noexcept;

[[nodiscard]] std::string_view to_string(LoadError error) noexcept;

}  // namespace rt

#endif  // RT_PARAMETERS_HPP
