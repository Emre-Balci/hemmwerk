#include <cmath>
#include <limits>

#include "rt/pi_controller.hpp"
#include "support/check.hpp"

namespace {

constexpr float kNan{std::numeric_limits<float>::quiet_NaN()};
constexpr float kInfinity{std::numeric_limits<float>::infinity()};

rt::PiConfig config() noexcept {
    rt::PiConfig c{};
    c.kp = 2.0F;
    c.ki = 10.0F;
    c.kt = 20.0F;
    c.u_min = -10.0F;
    c.u_max = 8.0F;
    c.du_max = 1000.0F;
    c.dt_min = 0.0005F;
    c.dt_max = 0.01F;
    return c;
}

bool near(const float a, const float b) noexcept {
    return std::fabs(a - b) < 1.0e-4F;
}

/// One cycle in which the actuator does what the controller asks for.
float cycle(rt::PiController& pi, const float reference, const float measured, const float dt) noexcept {
    const rt::PiOutput output = pi.output(reference, measured, dt);
    CHECK(output.valid);
    pi.commit(output.u);
    return output.u;
}

}  // namespace

TEST_CASE(proportional_and_integral_action) {
    rt::PiController pi{config(), 0.0F};
    CHECK(near(cycle(pi, 1.0F, 0.0F, 0.01F), 2.0F));
    CHECK(near(cycle(pi, 1.0F, 0.0F, 0.01F), 2.1F));
    CHECK(near(cycle(pi, 0.0F, 1.0F, 0.01F), -1.8F));
}

TEST_CASE(starts_without_a_jump) {
    rt::PiController pi{config(), 3.0F};
    CHECK(near(cycle(pi, 0.0F, 0.0F, 0.01F), 3.0F));
    pi.reset(5.0F, 3.0F, 1.0F);
    CHECK(near(cycle(pi, 3.0F, 1.0F, 0.01F), 5.0F));
}

TEST_CASE(limits_the_rate) {
    rt::PiController pi{config(), 0.0F};
    CHECK(near(cycle(pi, 100.0F, 0.0F, 0.001F), 1.0F));
    CHECK(near(cycle(pi, 100.0F, 0.0F, 0.002F), 3.0F));
    pi.reset(0.0F, 0.0F, 0.0F);
    CHECK(near(cycle(pi, -100.0F, 0.0F, 0.001F), -1.0F));
}

TEST_CASE(limits_the_range) {
    rt::PiController pi{config(), 0.0F};
    float highest{0.0F};
    float lowest{0.0F};
    for (int i = 0; i < 50; ++i) {
        highest = std::fmax(highest, cycle(pi, 100.0F, 0.0F, 0.001F));
    }
    for (int i = 0; i < 50; ++i) {
        lowest = std::fmin(lowest, cycle(pi, -100.0F, 0.0F, 0.001F));
    }
    CHECK(near(highest, 8.0F));
    CHECK(near(lowest, -10.0F));
}

TEST_CASE(leaves_the_limit_at_once) {
    rt::PiController pi{config(), 0.0F};
    for (int i = 0; i < 1000; ++i) {
        (void)cycle(pi, 100.0F, 0.0F, 0.001F);  // only the state matters here
    }
    CHECK(near(cycle(pi, 0.0F, 0.0F, 0.001F), 7.0F));
}

TEST_CASE(follows_an_override_of_the_output) {
    rt::PiController pi{config(), 0.0F};
    CHECK(near(pi.output(1.0F, 0.0F, 0.01F).u, 2.0F));
    pi.commit(0.0F);  // a later stage sent 0 instead of 2
    CHECK(near(pi.output(1.0F, 0.0F, 0.01F).u, 1.7F));
}

TEST_CASE(limits_the_sample_interval) {
    rt::PiController pi{config(), 0.0F};
    CHECK(near(cycle(pi, 1.0F, 0.0F, 5.0F), 2.0F));  // counts as 0.01 s
    CHECK(near(cycle(pi, 1.0F, 0.0F, 0.01F), 2.1F));
    pi.reset(0.0F, 0.0F, 0.0F);
    CHECK(near(cycle(pi, 100.0F, 0.0F, 1.0e-6F), 0.5F));  // counts as 0.0005 s
}

TEST_CASE(holds_the_output_when_an_input_is_invalid) {
    rt::PiController pi{config(), 0.0F};
    CHECK(near(cycle(pi, 1.0F, 0.0F, 0.01F), 2.0F));
    const float bad_inputs[][3] = {{1.0F, kNan, 0.01F},  {kInfinity, 0.0F, 0.01F}, {1.0F, 0.0F, 0.0F},
                                   {1.0F, 0.0F, -0.01F}, {1.0F, 0.0F, kNan},       {1.0F, 0.0F, kInfinity}};
    for (const auto& bad : bad_inputs) {
        const rt::PiOutput output = pi.output(bad[0], bad[1], bad[2]);
        CHECK(!output.valid);
        CHECK(near(output.u, 2.0F));
        pi.commit(output.u);
    }
    CHECK(near(cycle(pi, 1.0F, 0.0F, 0.01F), 2.1F));  // the integrator did not move
}

TEST_CASE(integrates_once_for_every_output) {
    rt::PiController pi{config(), 0.0F};
    CHECK(near(cycle(pi, 1.0F, 0.0F, 0.01F), 2.0F));
    pi.commit(1.0F);  // no output() before it: changes only where the next step starts
    CHECK(near(cycle(pi, 1.0F, 0.0F, 0.01F), 2.1F));
    CHECK(near(pi.output(1.0F, 0.0F, 0.01F).u, 2.2F));
    pi.reset(0.0F, 0.0F, 0.0F);
    pi.commit(0.0F);  // the output() belongs to the time before reset()
    CHECK(near(cycle(pi, 1.0F, 0.0F, 0.01F), 2.0F));
    CHECK(!rt::PiOutput{}.valid);
}

TEST_CASE(survives_an_invalid_feedback) {
    rt::PiController pi{config(), 0.0F};
    CHECK(near(pi.output(1.0F, 0.0F, 0.01F).u, 2.0F));
    pi.commit(kNan);
    CHECK(near(cycle(pi, 1.0F, 0.0F, 0.01F), 2.0F));
    pi.commit(1.0F);
    CHECK(near(cycle(pi, 1.0F, 0.0F, 0.0005F), 1.5F));
    pi.reset(kNan, 0.0F, 0.0F);
    CHECK(near(cycle(pi, 0.0F, 0.0F, 0.01F), 1.5F));
    pi.reset(4.0F, kNan, 0.0F);
    CHECK(near(cycle(pi, 0.0F, 0.0F, 0.01F), 4.0F));
    pi.reset(100.0F, 0.0F, 0.0F);
    CHECK(near(cycle(pi, 0.0F, 0.0F, 0.01F), 8.0F));
}
