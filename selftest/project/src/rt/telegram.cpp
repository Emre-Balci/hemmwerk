#include "rt/telegram.hpp"

namespace rt {

namespace {

/// Four bytes, high byte first.
std::uint32_t read_u32(const Telegram& telegram, const std::size_t offset) noexcept [[clang::nonblocking]] {
    std::uint32_t value{0U};
    for (std::size_t i = 0U; i < 4U; ++i) {
        value = (value << 8U) | telegram.payload[offset + i];
    }
    return value;
}

}  // namespace

std::uint16_t crc16(const std::uint16_t crc, const std::uint8_t byte) noexcept [[clang::nonblocking]] {
    constexpr std::uint32_t kPolynomial{0x1021U};
    std::uint32_t value = crc ^ (static_cast<std::uint32_t>(byte) << 8U);
    for (std::uint32_t bit = 0U; bit < 8U; ++bit) {
        const bool high = (value & 0x8000U) != 0U;
        value <<= 1U;
        if (high) {
            value ^= kPolynomial;
        }
    }
    return static_cast<std::uint16_t>(value & 0xFFFFU);
}

bool TelegramDecoder::push(const std::uint8_t byte, Telegram& out) noexcept [[clang::nonblocking]] {
    bool complete{false};
    switch (state_) {
        case State::kSync:
            if (byte == kSyncByte) {
                crc_ = kCrcStart;
                received_ = 0U;
                state_ = State::kId;
            }
            break;
        case State::kId:
            telegram_.id = byte;
            crc_ = crc16(crc_, byte);
            state_ = State::kLength;
            break;
        case State::kLength:
            telegram_.length = byte;
            crc_ = crc16(crc_, byte);
            state_ = (byte <= kMaxPayload) ? State::kCounter : State::kSync;
            break;
        case State::kCounter:
            telegram_.counter = byte;
            crc_ = crc16(crc_, byte);
            state_ = (telegram_.length > 0U) ? State::kPayload : State::kCrcHigh;
            break;
        case State::kPayload:
            telegram_.payload[received_] = byte;
            crc_ = crc16(crc_, byte);
            ++received_;
            if (received_ == telegram_.length) {
                state_ = State::kCrcHigh;
            }
            break;
        case State::kCrcHigh:
            crc_high_ = byte;
            state_ = State::kCrcLow;
            break;
        case State::kCrcLow:
            complete = ((static_cast<std::uint32_t>(crc_high_) << 8U) | byte) == crc_;
            if (complete) {
                out = telegram_;
            }
            state_ = State::kSync;
            break;
    }
    return complete;
}

Sequence SequenceCheck::check(const std::uint8_t counter) noexcept [[clang::nonblocking]] {
    if (counter > kMaxCounter) {
        return Sequence::kWrong;
    }
    if (!started_) {
        started_ = true;
        last_ = counter;
        return Sequence::kInitial;
    }
    const std::int32_t difference = static_cast<std::int32_t>(counter) - static_cast<std::int32_t>(last_);
    const std::int32_t step = (difference >= 0) ? difference : (difference + kMaxCounter + 1);
    if (step == 0) {
        return Sequence::kRepeated;
    }
    last_ = counter;
    if (step > max_step_) {
        return Sequence::kWrong;
    }
    return (step == 1) ? Sequence::kOk : Sequence::kSomeLost;
}

std::optional<Measurement> speed_in(const Telegram& telegram) noexcept [[clang::nonblocking]] {
    if ((telegram.id != kSpeedId) || (telegram.length != kSpeedLength)) {
        return std::nullopt;
    }
    constexpr float kRadPerMrad{0.001F};
    const std::uint32_t time_us = read_u32(telegram, 0U);
    // Two's complement on the wire. GCC and Clang wrap this conversion; C++20 requires it.
    const auto speed_mrad = static_cast<std::int32_t>(read_u32(telegram, 4U));
    return Measurement{time_us, static_cast<float>(speed_mrad) * kRadPerMrad};
}

}  // namespace rt
