#include <pthread.h>

#include "control.hpp"

namespace {

struct Context final {
    control::Loop loop{};
    float position{0.0F};
};

void* control_thread(void* const argument) noexcept {
    constexpr int kCycles{1000};
    auto* const context = static_cast<Context*>(argument);
    for (int cycle = 0; cycle < kCycles; ++cycle) {
        context->position += context->loop.step(1.0F, context->position);
    }
    return nullptr;
}

}  // namespace

int main() {
    Context context{};
    pthread_t thread{};
    if (pthread_create(&thread, nullptr, control_thread, &context) != 0) {
        return 1;
    }
    return (pthread_join(thread, nullptr) == 0) ? 0 : 1;
}
