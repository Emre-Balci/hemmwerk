add_executable(closed_loop closed_loop.cpp)
target_include_directories(closed_loop PRIVATE ${PROJECT_SOURCE_DIR}/tests)
target_link_libraries(closed_loop PRIVATE rt_core test_flags)

add_test(NAME simulation COMMAND closed_loop --short)
