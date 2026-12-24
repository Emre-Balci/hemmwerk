#include "rt/parameters.hpp"

#include <array>
#include <charconv>
#include <cstddef>
#include <system_error>

namespace rt {

namespace {

// Positions in kEntries.
constexpr std::size_t kKp{0U};
constexpr std::size_t kKi{1U};
constexpr std::size_t kKt{2U};
constexpr std::size_t kUMin{3U};
constexpr std::size_t kUMax{4U};
constexpr std::size_t kDuMax{5U};
constexpr std::size_t kDtMin{6U};
constexpr std::size_t kDtMax{7U};
constexpr std::size_t kMaxSpeed{8U};
constexpr std::size_t kMaxAge{9U};
constexpr std::size_t kMaxMissing{10U};
constexpr std::size_t kCount{11U};

struct Entry final {
    std::string_view name;
    float min;
    float max;
};

// The ranges are the reviewed limits of the product, not of the data type.
constexpr std::array<Entry, kCount> kEntries{{
    {"kp", 0.0F, 10.0F},             // V per rad/s
    {"ki", 0.0F, 1000.0F},           // V per rad
    {"kt", 0.1F, 1000.0F},           // 1/s
    {"u_min", -48.0F, 0.0F},         // V
    {"u_max", 0.0F, 48.0F},          // V
    {"du_max", 1.0F, 100000.0F},     // V/s
    {"dt_min", 0.0001F, 0.1F},       // s
    {"dt_max", 0.0001F, 0.1F},       // s
    {"max_speed", 1.0F, 1000.0F},    // rad/s
    {"max_age_us", 100.0F, 1.0e6F},  // us
    {"max_missing", 1.0F, 1000.0F},  // cycles
}};

constexpr std::string_view kBlank{" \t\r"};

std::string_view trim(const std::string_view text) noexcept {
    const std::size_t first = text.find_first_not_of(kBlank);
    if (first == std::string_view::npos) {
        return {};
    }
    const std::size_t last = text.find_last_not_of(kBlank);
    return text.substr(first, (last - first) + 1U);
}

std::size_t index_of(const std::string_view name) noexcept {
    std::size_t index{0U};
    while ((index < kCount) && (kEntries[index].name != name)) {
        ++index;
    }
    return index;
}

struct Values final {
    std::array<float, kCount> value{};
    std::array<bool, kCount> present{};
};

LoadError read_line(const std::string_view line, Values& values) noexcept {
    const std::size_t equals = line.find('=');
    if (equals == std::string_view::npos) {
        return LoadError::kBadLine;
    }
    const std::size_t index = index_of(trim(line.substr(0U, equals)));
    if (index == kCount) {
        return LoadError::kUnknownName;
    }
    if (values.present[index]) {
        return LoadError::kDuplicate;
    }
    const std::string_view number = trim(line.substr(equals + 1U));
    const char* const begin = number.data();
    const char* const end = begin + number.size();
    float value{0.0F};
    const std::from_chars_result result = std::from_chars(begin, end, value);
    if ((result.ec != std::errc{}) || (result.ptr != end)) {
        return LoadError::kBadNumber;
    }
    // Written so that NaN, which from_chars accepts, is out of range as well (N-05).
    const bool in_range = (value >= kEntries[index].min) && (value <= kEntries[index].max);
    if (!in_range) {
        return LoadError::kOutOfRange;
    }
    values.value[index] = value;
    values.present[index] = true;
    return LoadError::kNone;
}

LoadError check_together(const std::array<float, kCount>& value) noexcept {
    const bool fits =
        (value[kUMin] < value[kUMax]) && (value[kDtMin] <= value[kDtMax]) && ((value[kKt] * value[kDtMax]) <= 1.0F);
    return fits ? LoadError::kNone : LoadError::kInconsistent;
}

}  // namespace

LoadResult load_parameters(std::string_view text, Parameters& out) noexcept {
    Values values{};
    std::uint32_t line_number{0U};
    while (!text.empty()) {
        ++line_number;
        const std::size_t end = text.find('\n');
        const std::string_view raw = text.substr(0U, end);
        text = (end == std::string_view::npos) ? std::string_view{} : text.substr(end + 1U);
        const std::string_view line = trim(raw.substr(0U, raw.find('#')));
        if (line.empty()) {
            continue;
        }
        const LoadError error = read_line(line, values);
        if (error != LoadError::kNone) {
            return {error, line_number};
        }
    }
    for (const bool present : values.present) {
        if (!present) {
            return {LoadError::kMissing, 0U};
        }
    }
    const std::array<float, kCount>& value = values.value;
    const LoadError together = check_together(value);
    if (together != LoadError::kNone) {
        return {together, 0U};
    }
    out.controller = PiConfig{value[kKp],   value[kKi],    value[kKt],    value[kUMin],
                              value[kUMax], value[kDuMax], value[kDtMin], value[kDtMax]};
    out.max_speed = value[kMaxSpeed];
    // Both values passed their range check, so they fit.
    out.max_age_us = static_cast<std::int32_t>(value[kMaxAge]);
    out.max_missing = static_cast<std::uint32_t>(value[kMaxMissing]);
    return {LoadError::kNone, 0U};
}

std::string_view to_string(const LoadError error) noexcept {
    switch (error) {
        case LoadError::kNone:
            return "no error";
        case LoadError::kBadLine:
            return "expected name = value";
        case LoadError::kUnknownName:
            return "unknown name";
        case LoadError::kDuplicate:
            return "name appears twice";
        case LoadError::kBadNumber:
            return "not a number";
        case LoadError::kOutOfRange:
            return "value outside its range";
        case LoadError::kMissing:
            return "a value is missing";
        case LoadError::kInconsistent:
            return "values do not fit together";
    }
    return "unknown error";
}

}  // namespace rt
