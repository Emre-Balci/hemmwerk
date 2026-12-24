cmake_minimum_required(VERSION 3.25)
project(minimal DESCRIPTION "The smallest project that uses the gate, with the files of templates/" LANGUAGES CXX)

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
include(hemmwerk/cmake/FrozenBuild.cmake)
find_package(Threads REQUIRED)

add_library(control STATIC src/control.cpp)
target_include_directories(control PUBLIC src)
target_link_libraries(control PRIVATE product_flags)   # code that ships
add_executable(app app/main.cpp)
target_link_libraries(app PRIVATE control product_flags Threads::Threads)
add_custom_target(product DEPENDS control app)         # the gate builds this target

enable_testing()
add_subdirectory(tests)
