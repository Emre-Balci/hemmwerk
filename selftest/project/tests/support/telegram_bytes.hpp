/// @file telegram_bytes.hpp
/// @brief Builds telegrams as the sensor would send them, for tests, simulation and fuzzing.

#ifndef TESTS_SUPPORT_TELEGRAM_BYTES_HPP
#define TESTS_SUPPORT_TELEGRAM_BYTES_HPP

#include <array>
#include <cstddef>
#include <cstdint>

#include "rt/telegram.hpp"

namespace test {

/// The bytes of one telegram.
struct Frame final {
    static constexpr std::size_t kOverhead{6U};  // sync, id, length, counter and two CRC bytes
    std::array<std::uint8_t, rt::kMaxPayload + kOverhead> bytes{};
    std::size_t size{0U};

    void add(const std::uint8_t byte) noexcept {
        bytes[size] = byte;
        ++size;
    }
};

inline Frame encode(const rt::Telegram& telegram) noexcept {
    Frame frame{};
    frame.add(rt::kSyncByte);
    frame.add(telegram.id);
    frame.add(telegram.length);
    frame.add(telegram.counter);
    for (std::size_t i = 0U; i < telegram.length; ++i) {
        frame.add(telegram.payload[i]);
    }
    std::uint16_t crc{rt::kCrcStart};
    for (std::size_t i = 1U; i < frame.size; ++i) {
        crc = rt::crc16(crc, frame.bytes[i]);
    }
    frame.add(static_cast<std::uint8_t>(crc >> 8U));
    frame.add(static_cast<std::uint8_t>(crc & 0xFFU));
    return frame;
}

inline Frame encode_speed(const std::uint8_t counter, const std::uint32_t time_us, const std::int32_t mrad) noexcept {
    rt::Telegram telegram{rt::kSpeedId, rt::kSpeedLength, counter, {}};
    const auto speed = static_cast<std::uint32_t>(mrad);
    for (std::size_t i = 0U; i < 4U; ++i) {
        const std::size_t shift = 24U - (8U * i);
        telegram.payload[i] = static_cast<std::uint8_t>((time_us >> shift) & 0xFFU);
        telegram.payload[i + 4U] = static_cast<std::uint8_t>((speed >> shift) & 0xFFU);
    }
    return encode(telegram);
}

}  // namespace test

#endif  // TESTS_SUPPORT_TELEGRAM_BYTES_HPP
