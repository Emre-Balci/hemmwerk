/// @file telegram.hpp
/// @brief Telegrams of the speed sensor: framing, checksum and sequence check.
///
/// On the wire: 0xA5, id, payload length, counter, payload, CRC-16 (high byte first). The CRC covers
/// everything between the sync byte and the CRC itself.

#ifndef RT_TELEGRAM_HPP
#define RT_TELEGRAM_HPP

#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>

namespace rt {

inline constexpr std::uint8_t kSyncByte{0xA5U};
inline constexpr std::size_t kMaxPayload{16U};
inline constexpr std::uint8_t kMaxCounter{14U};  // counts 0 to 14, then starts again; 15 is invalid

inline constexpr std::uint8_t kSpeedId{0x21U};
inline constexpr std::uint8_t kSpeedLength{8U};  // time in us (4 bytes), speed in mrad/s (4 bytes, signed)

struct Telegram final {
    std::uint8_t id{0U};
    std::uint8_t length{0U};  // bytes used in payload
    std::uint8_t counter{0U};
    std::array<std::uint8_t, kMaxPayload> payload{};
};

struct Measurement final {
    std::uint32_t time_us{0U};  // clock of the controller, wraps after 71 minutes
    float speed{0.0F};          // rad/s
};

/// CRC-16/CCITT-FALSE, one byte at a time. The first call gets kCrcStart.
inline constexpr std::uint16_t kCrcStart{0xFFFFU};
[[nodiscard]] std::uint16_t crc16(std::uint16_t crc, std::uint8_t byte) noexcept [[clang::nonblocking]];

/// Finds telegrams in a stream of bytes.
class TelegramDecoder final {
public:
    /// True when this byte completes a telegram with the right CRC. The telegram is then in `out`.
    [[nodiscard]] bool push(std::uint8_t byte, Telegram& out) noexcept [[clang::nonblocking]];

private:
    enum class State : std::uint8_t { kSync, kId, kLength, kCounter, kPayload, kCrcHigh, kCrcLow };

    State state_{State::kSync};
    std::uint8_t received_{0U};  // payload bytes so far
    std::uint8_t crc_high_{0U};
    std::uint16_t crc_{kCrcStart};
    Telegram telegram_{};
};

enum class [[nodiscard]] Sequence : std::uint8_t {
    kInitial,   // first telegram: nothing to compare with
    kOk,        // the next one
    kSomeLost,  // a few are missing, which is still accepted
    kRepeated,  // the same one again
    kWrong      // invalid counter, or too many are missing
};

/// Judges the counter of telegrams that have the right CRC.
class SequenceCheck final {
public:
    /// `max_step`: largest accepted step of the counter; 1 means that no telegram may be lost.
    explicit SequenceCheck(const std::uint8_t max_step) noexcept : max_step_{max_step} {}

    Sequence check(std::uint8_t counter) noexcept [[clang::nonblocking]];

private:
    std::uint8_t max_step_;
    std::uint8_t last_{0U};
    bool started_{false};
};

/// The measurement in a speed telegram; nothing if the telegram is of another kind.
[[nodiscard]] std::optional<Measurement> speed_in(const Telegram& telegram) noexcept [[clang::nonblocking]];

}  // namespace rt

#endif  // RT_TELEGRAM_HPP
