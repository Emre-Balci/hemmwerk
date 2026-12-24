#include <cmath>
#include <string>
#include <string_view>

#include "rt/parameters.hpp"
#include "support/check.hpp"

namespace {

constexpr std::string_view kGood{
    "# comment\n"
    "kp = 0.1  # V per rad/s\n"
    "ki=1\n"
    "\tkt = 50\r\n"
    "\n"
    "u_min = -24\n"
    "u_max = 24\n"
    "du_max = 2000\n"
    "dt_min = 0.0005\n"
    "dt_max = 0.01\n"
    "max_speed = 400\n"
    "max_age_us = 3000\n"
    "max_missing = 10"};

/// The good text with one part replaced.
std::string changed(const std::string_view part, const std::string_view replacement) {
    std::string text{kGood};
    const std::size_t position = text.find(part);
    CHECK(position != std::string::npos);
    return text.replace(position, part.size(), replacement);
}

void refuses(const std::string_view text, const rt::LoadError error, const std::uint32_t line) {
    rt::Parameters parameters{};
    parameters.max_speed = 7.0F;
    const rt::LoadResult result = rt::load_parameters(text, parameters);
    CHECK(result.error == error);
    CHECK(result.line == line);
    CHECK(std::fabs(parameters.max_speed - 7.0F) < 1.0e-6F);  // unchanged
    CHECK(rt::to_string(error) != "unknown error");
}

bool same(const float a, const float b) noexcept {
    return std::fabs(a - b) < 1.0e-6F;
}

}  // namespace

TEST_CASE(loads_every_value) {
    rt::Parameters parameters{};
    CHECK(rt::load_parameters(kGood, parameters).error == rt::LoadError::kNone);
    CHECK(same(parameters.controller.kp, 0.1F));
    CHECK(same(parameters.controller.ki, 1.0F));
    CHECK(same(parameters.controller.kt, 50.0F));
    CHECK(same(parameters.controller.u_min, -24.0F));
    CHECK(same(parameters.controller.u_max, 24.0F));
    CHECK(same(parameters.controller.du_max, 2000.0F));
    CHECK(same(parameters.controller.dt_min, 0.0005F));
    CHECK(same(parameters.controller.dt_max, 0.01F));
    CHECK(same(parameters.max_speed, 400.0F));
    CHECK(parameters.max_age_us == 3000);
    CHECK(parameters.max_missing == 10U);
}

TEST_CASE(names_the_line_of_an_error) {
    refuses(changed("ki=1", "ki 1"), rt::LoadError::kBadLine, 3U);
    refuses(changed("ki=1", "Ki=1"), rt::LoadError::kUnknownName, 3U);
    refuses(changed("ki=1", "kp=1"), rt::LoadError::kDuplicate, 3U);
    refuses(changed("ki=1", "ki=1,5"), rt::LoadError::kBadNumber, 3U);
    refuses(changed("ki=1", "ki="), rt::LoadError::kBadNumber, 3U);
    refuses(changed("ki=1", "ki=1e99"), rt::LoadError::kBadNumber, 3U);
    refuses(changed("max_missing = 10", "max_missing = 0"), rt::LoadError::kOutOfRange, 13U);
}

TEST_CASE(refuses_values_outside_the_range) {
    refuses(changed("ki=1", "ki=nan"), rt::LoadError::kOutOfRange, 3U);
    refuses(changed("ki=1", "ki=inf"), rt::LoadError::kOutOfRange, 3U);
    refuses(changed("ki=1", "ki=-0.1"), rt::LoadError::kOutOfRange, 3U);
    refuses(changed("ki=1", "ki=1000.1"), rt::LoadError::kOutOfRange, 3U);
}

TEST_CASE(accepts_values_that_just_fit_together) {
    rt::Parameters parameters{};
    CHECK(rt::load_parameters(changed("dt_min = 0.0005", "dt_min = 0.01"), parameters).error == rt::LoadError::kNone);
    CHECK(rt::load_parameters(changed("kt = 50", "kt = 100"), parameters).error == rt::LoadError::kNone);
}

TEST_CASE(refuses_an_incomplete_or_inconsistent_file) {
    refuses("", rt::LoadError::kMissing, 0U);
    refuses(changed("ki=1", ""), rt::LoadError::kMissing, 0U);
    refuses(changed("max_missing = 10", ""), rt::LoadError::kMissing, 0U);
    refuses(changed("dt_min = 0.0005", "dt_min = 0.02"), rt::LoadError::kInconsistent, 0U);
    refuses(changed("kt = 50", "kt = 101"), rt::LoadError::kInconsistent, 0U);
    refuses(changed("u_min = -24\nu_max = 24", "u_min = 0\nu_max = 0"), rt::LoadError::kInconsistent, 0U);
}
