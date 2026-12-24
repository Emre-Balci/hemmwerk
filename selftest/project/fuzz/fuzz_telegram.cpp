/// @file fuzz_telegram.cpp
/// @brief Feeds arbitrary bytes to the telegram decoder and the control task behind it.

#include <cmath>
#include <cstddef>
#include <cstdint>

#include "support/demo_loop.hpp"
#include "support/telegram_bytes.hpp"

namespace {

void require(const bool holds) noexcept {
    if (!holds) {
        __builtin_trap();
    }
}

/// Reads the input byte by byte, then zeros.
class Input final {
public:
    Input(const std::uint8_t* const data, const std::size_t size) noexcept : data_{data}, size_{size} {}

    [[nodiscard]] bool empty() const noexcept {
        return position_ == size_;
    }
    std::uint8_t next() noexcept {
        if (empty()) {
            return 0U;
        }
        ++position_;
        return data_[position_ - 1U];
    }

private:
    const std::uint8_t* data_;
    std::size_t size_;
    std::size_t position_{0U};
};

/// A fuzzer cannot guess a CRC, so half of the inputs become telegrams with the right one.
test::Frame valid_frame(Input& input) noexcept {
    rt::Telegram telegram{};
    telegram.id = ((input.next() & 1U) != 0U) ? rt::kSpeedId : input.next();
    telegram.length = static_cast<std::uint8_t>(input.next() % (rt::kMaxPayload + 1U));
    telegram.counter = input.next();
    for (std::size_t i = 0U; i < telegram.length; ++i) {
        telegram.payload[i] = input.next();
    }
    return test::encode(telegram);
}

}  // namespace

extern "C" int LLVMFuzzerTestOneInput(const std::uint8_t* const data, const std::size_t size) {
    Input input{data, size};
    test::DemoLoop loop{};
    rt::TelegramDecoder decoder{};
    const bool raw = (input.next() & 1U) != 0U;
    std::uint32_t now_us{0U};
    while (!input.empty()) {
        test::Frame frame{};
        if (raw) {
            frame.add(input.next());
        } else {
            frame = valid_frame(input);
        }
        rt::Telegram telegram{};
        for (std::size_t i = 0U; i < frame.size; ++i) {
            if (decoder.push(frame.bytes[i], telegram)) {
                require(telegram.length <= rt::kMaxPayload);
            }
        }
        loop.send_frame(frame);
        now_us += 1000U;
        const float command = loop.task.step(now_us, 100.0F);
        require(std::isfinite(command) && (std::fabs(command) <= 24.0F));
    }
    return 0;
}
