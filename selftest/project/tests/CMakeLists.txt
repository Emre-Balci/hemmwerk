# The tests link the objects of the product library, built with exactly the flags of the product.
add_library(test_support STATIC
    support/main.cpp
    support/real_time_section.cpp)
target_include_directories(test_support PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries(test_support PUBLIC rt_core PRIVATE test_flags)
if(RT_SANITIZER AND NOT RT_SANITIZER STREQUAL "realtime")
    target_compile_definitions(test_support PRIVATE RT_KEEP_ALLOCATOR)
endif()

# One program per file, so that no test depends on what another one left behind.
foreach(name IN ITEMS control_task exchange parameters pi_controller real_time telegram)
    add_executable(test_${name} test_${name}.cpp)
    target_link_libraries(test_${name} PRIVATE test_support test_flags Threads::Threads)
    add_test(NAME ${name} COMMAND test_${name})
endforeach()

# A test with the label no-<preset> does not run in that preset. MemorySanitizer needs this for tests that use std::map,
# std::set or std::list: it reports false errors, because Ubuntu's C++ library is built without it.
#   set_tests_properties(parameters PROPERTIES LABELS no-gate-msan)

add_test(NAME app_runs COMMAND rt_app ${PROJECT_SOURCE_DIR}/config/motor.cfg 50)
