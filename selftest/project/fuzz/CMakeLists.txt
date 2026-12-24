# One program per parser. check_fuzz.py runs them; gate/gate.toml says which files belong to which one.
if(NOT CMAKE_CXX_COMPILER_ID STREQUAL "Clang")
    message(FATAL_ERROR "The fuzz targets need Clang (libFuzzer)")
endif()
target_compile_options(rt_core PRIVATE -fsanitize=fuzzer-no-link)  # tells libFuzzer which code an input reaches

foreach(name IN ITEMS telegram parameters)
    add_executable(fuzz_${name} fuzz_${name}.cpp)
    target_include_directories(fuzz_${name} PRIVATE ${PROJECT_SOURCE_DIR}/tests)
    target_link_libraries(fuzz_${name} PRIVATE rt_core test_flags)
    target_compile_options(fuzz_${name} PRIVATE -fsanitize=fuzzer)
    target_link_options(fuzz_${name} PRIVATE -fsanitize=fuzzer)
endforeach()
