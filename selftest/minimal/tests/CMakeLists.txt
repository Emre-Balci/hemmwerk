add_executable(test_control test_control.cpp)
target_link_libraries(test_control PRIVATE control test_flags)
add_test(NAME control COMMAND test_control)
