/// @file check.hpp
/// @brief Minimal test harness without dependencies. Every test file is a program of its own.

#ifndef TESTS_SUPPORT_CHECK_HPP
#define TESTS_SUPPORT_CHECK_HPP

namespace test {

using Function = void (*)();

/// Adds a test case to the program. Called before main().
class Registrar final {
public:
    Registrar(const char* name, Function function) noexcept;
};

/// Thread-safe. Reports a failed check and lets the test go on.
void check(bool passed, const char* expression, const char* file, int line) noexcept;

}  // namespace test

#define TEST_CASE(name)                                            \
    static void name();                                            \
    static const ::test::Registrar name##_registrar{#name, &name}; \
    static void name()

#define CHECK(expression) ::test::check(static_cast<bool>(expression), #expression, __FILE__, __LINE__)

#endif  // TESTS_SUPPORT_CHECK_HPP
