cmake_minimum_required(VERSION 3.25)

project(hemmwerk_selftest
    DESCRIPTION "A small motor controller that contains the gate as a submodule, to test the gate"
    LANGUAGES CXX)

option(RT_BUILD_FUZZERS "Build the libFuzzer targets (Clang only)" OFF)

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
include(hemmwerk/cmake/FrozenBuild.cmake)
find_package(Threads REQUIRED)

# The product.
add_library(rt_core STATIC
    src/rt/control_task.cpp
    src/rt/parameters.cpp
    src/rt/telegram.cpp)
target_include_directories(rt_core PUBLIC src)
target_link_libraries(rt_core PRIVATE product_flags)

add_executable(rt_app app/main.cpp)
target_link_libraries(rt_app PRIVATE rt_core product_flags Threads::Threads)

# The gate builds this target when it only needs the code that ships.
add_custom_target(product DEPENDS rt_core rt_app)

enable_testing()
add_subdirectory(tests)
add_subdirectory(sim)
if(RT_BUILD_FUZZERS)
    add_subdirectory(fuzz)
endif()
