#include <cmath>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <string_view>

#include "rt/telegram.hpp"
#include "support/check.hpp"
#include "support/telegram_bytes.hpp"

namespace {

/// Feeds the bytes and returns how many telegrams came out.
std::uint32_t feed(rt::TelegramDecoder& decoder, const test::Frame& frame, rt::Telegram& out) noexcept {
    std::uint32_t telegrams{0U};
    for (std::size_t i = 0U; i < frame.size; ++i) {
        if (decoder.push(frame.bytes[i], out)) {
            ++telegrams;
        }
    }
    return telegrams;
}

}  // namespace

TEST_CASE(crc_matches_the_published_check_value) {
    std::uint16_t crc{rt::kCrcStart};
    for (const char c : std::string_view{"123456789"}) {
        crc = rt::crc16(crc, static_cast<std::uint8_t>(c));
    }
    CHECK(crc == 0x29B1U);
}

TEST_CASE(decodes_telegrams_of_every_length) {
    rt::TelegramDecoder decoder{};
    for (std::uint8_t length = 0U; length <= rt::kMaxPayload; ++length) {
        rt::Telegram sent{};
        sent.id = static_cast<std::uint8_t>(length + 1U);
        sent.length = length;
        sent.counter = 7U;
        for (std::uint8_t i = 0U; i < length; ++i) {
            sent.payload[i] = static_cast<std::uint8_t>(rt::kSyncByte + i);
        }
        rt::Telegram received{};
        CHECK(feed(decoder, test::encode(sent), received) == 1U);
        CHECK(received.id == sent.id);
        CHECK(received.length == sent.length);
        CHECK(received.counter == sent.counter);
        for (std::size_t i = 0U; i < length; ++i) {
            CHECK(received.payload[i] == sent.payload[i]);
        }
    }
}

TEST_CASE(refuses_every_single_bit_error) {
    const test::Frame good = test::encode_speed(3U, 1000U, 5000);
    for (std::size_t byte = 0U; byte < good.size; ++byte) {
        for (std::uint32_t bit = 0U; bit < 8U; ++bit) {
            test::Frame bad = good;
            bad.bytes[byte] = static_cast<std::uint8_t>(bad.bytes[byte] ^ (1U << bit));
            rt::TelegramDecoder decoder{};
            rt::Telegram received{};
            CHECK(feed(decoder, bad, received) == 0U);
            CHECK(received.id == 0U);
        }
    }
}

TEST_CASE(refuses_a_payload_that_does_not_fit) {
    rt::TelegramDecoder decoder{};
    rt::Telegram received{};
    CHECK(!decoder.push(rt::kSyncByte, received));
    CHECK(!decoder.push(1U, received));
    CHECK(!decoder.push(rt::kMaxPayload + 1U, received));
    // Back to searching: the next telegram is found.
    CHECK(feed(decoder, test::encode_speed(0U, 1U, 1), received) == 1U);
}

TEST_CASE(finds_a_telegram_after_noise) {
    rt::TelegramDecoder decoder{};
    rt::Telegram received{};
    for (const std::uint8_t noise : {std::uint8_t{0x00U}, std::uint8_t{0xFFU}, std::uint8_t{0x5AU}}) {
        CHECK(!decoder.push(noise, received));
    }
    CHECK(feed(decoder, test::encode_speed(1U, 1U, 1), received) == 1U);
    CHECK(feed(decoder, test::encode_speed(2U, 2U, 2), received) == 1U);
    CHECK(received.counter == 2U);
}

TEST_CASE(judges_the_sequence) {
    rt::SequenceCheck sequence{3U};
    CHECK(sequence.check(15U) == rt::Sequence::kWrong);
    CHECK(sequence.check(12U) == rt::Sequence::kInitial);
    CHECK(sequence.check(13U) == rt::Sequence::kOk);
    CHECK(sequence.check(13U) == rt::Sequence::kRepeated);
    CHECK(sequence.check(0U) == rt::Sequence::kSomeLost);  // 14 is missing
    CHECK(sequence.check(3U) == rt::Sequence::kSomeLost);
    CHECK(sequence.check(7U) == rt::Sequence::kWrong);
    CHECK(sequence.check(8U) == rt::Sequence::kOk);  // continues from the last valid counter
    CHECK(sequence.check(14U) == rt::Sequence::kWrong);
    CHECK(sequence.check(0U) == rt::Sequence::kOk);
}

TEST_CASE(reads_the_measurement) {
    rt::TelegramDecoder decoder{};
    rt::Telegram telegram{};
    CHECK(feed(decoder, test::encode_speed(0U, 0x89ABCDEFU, -123456), telegram) == 1U);
    const std::optional<rt::Measurement> measurement = rt::speed_in(telegram);
    CHECK(measurement.has_value());
    if (measurement.has_value()) {
        CHECK(measurement->time_us == 0x89ABCDEFU);
        CHECK(std::fabs(measurement->speed + 123.456F) < 1.0e-3F);
    }
    rt::Telegram other = telegram;
    other.id = rt::kSpeedId + 1U;
    CHECK(!rt::speed_in(other).has_value());
    other = telegram;
    other.length = rt::kSpeedLength - 1U;
    CHECK(!rt::speed_in(other).has_value());
}
