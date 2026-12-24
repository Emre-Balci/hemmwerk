# Turns the frozen build into two interface targets. The flags are those of gate/frozen_build.txt in the project, or of
# defaults/frozen_build.txt here if the project has no such file. Include it in the CMakeLists.txt at the top.
#   product_flags   exactly the frozen flags, for code that ships
#   test_flags      the same code generation, without the warnings that test code cannot follow
#
# RT_SANITIZER turns both into a test build with that sanitizer. Such a build never ships.

set(RT_FROZEN_BUILD "${CMAKE_CURRENT_SOURCE_DIR}/gate/frozen_build.txt")
if(NOT EXISTS "${RT_FROZEN_BUILD}")
    cmake_path(SET RT_FROZEN_BUILD NORMALIZE "${CMAKE_CURRENT_LIST_DIR}/../defaults/frozen_build.txt")
endif()
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${RT_FROZEN_BUILD}")

if(CMAKE_BUILD_TYPE)
    message(FATAL_ERROR "Leave CMAKE_BUILD_TYPE empty: it would add flags that are not in ${RT_FROZEN_BUILD}")
endif()

function(rt_read_frozen_flags section output)
    file(STRINGS "${RT_FROZEN_BUILD}" lines)
    set(flags "")
    set(inside FALSE)
    foreach(line IN LISTS lines)
        string(REGEX REPLACE "#.*$" "" line "${line}")
        string(STRIP "${line}" line)
        if(line MATCHES "^\\[(.*)\\]$")
            string(COMPARE EQUAL "${CMAKE_MATCH_1}" "${section}" inside)
        elseif(inside AND NOT line STREQUAL "")
            separate_arguments(words UNIX_COMMAND "${line}")
            list(APPEND flags ${words})
        endif()
    endforeach()
    if(NOT flags)
        message(FATAL_ERROR "${RT_FROZEN_BUILD} has no flags in [${section}]")
    endif()
    set(${output} "${flags}" PARENT_SCOPE)
endfunction()

rt_read_frozen_flags("both compilers" RT_COMPILE_FLAGS)
if(CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
    rt_read_frozen_flags("gcc" RT_COMPILER_FLAGS)
elseif(CMAKE_CXX_COMPILER_ID STREQUAL "Clang")
    rt_read_frozen_flags("clang" RT_COMPILER_FLAGS)
else()
    message(FATAL_ERROR "${RT_FROZEN_BUILD} has no flags for ${CMAKE_CXX_COMPILER_ID}")
endif()
list(APPEND RT_COMPILE_FLAGS ${RT_COMPILER_FLAGS})
rt_read_frozen_flags("link" RT_LINK_FLAGS)

set(RT_SANITIZER "" CACHE STRING "For test builds: address,undefined or thread or memory or realtime")
if(RT_SANITIZER)
    # The sanitizers make stack frames larger.
    list(REMOVE_ITEM RT_COMPILE_FLAGS -Wframe-larger-than=4096)
    if(NOT RT_SANITIZER STREQUAL "realtime")
        # These flags would hide faults that the sanitizers look for, or cut the stack traces short.
        list(REMOVE_ITEM RT_COMPILE_FLAGS
            -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -ftrivial-auto-var-init=zero
            -fno-unwind-tables -fno-asynchronous-unwind-tables)
    endif()
    list(APPEND RT_COMPILE_FLAGS -g -fno-omit-frame-pointer -fsanitize=${RT_SANITIZER} -fno-sanitize-recover=all)
    list(APPEND RT_LINK_FLAGS -fsanitize=${RT_SANITIZER})

    # Test files with a known false alarm, [[sanitizer.ignore]] in gate/gate.toml: a folder with one list for each file,
    # whose first line names the file. It runs when all targets exist, because the property belongs to their folders.
    set(RT_SANITIZER_IGNORE "" CACHE PATH "Folder with lists for -fsanitize-ignorelist")
    function(rt_ignore_in folder)
        file(GLOB lists "${RT_SANITIZER_IGNORE}/*.txt")
        foreach(list IN LISTS lists)
            file(STRINGS "${list}" name LIMIT_COUNT 1)
            string(REGEX REPLACE "^# " "" name "${name}")
            set_property(SOURCE "${name}" DIRECTORY "${folder}" APPEND
                PROPERTY COMPILE_OPTIONS "-fsanitize-ignorelist=${list}")
        endforeach()
        get_property(below DIRECTORY "${folder}" PROPERTY SUBDIRECTORIES)
        foreach(next IN LISTS below)
            rt_ignore_in("${next}")
        endforeach()
    endfunction()
    if(RT_SANITIZER_IGNORE)
        cmake_language(DEFER DIRECTORY "${CMAKE_SOURCE_DIR}" CALL rt_ignore_in "${CMAKE_SOURCE_DIR}")
    endif()
endif()

add_library(product_flags INTERFACE)
target_compile_options(product_flags INTERFACE ${RT_COMPILE_FLAGS})
target_link_options(product_flags INTERFACE ${RT_LINK_FLAGS})

# Test programs register themselves in global objects, compare exact numbers and have large frames.
set(RT_TEST_COMPILE_FLAGS ${RT_COMPILE_FLAGS})
list(REMOVE_ITEM RT_TEST_COMPILE_FLAGS
    -Wglobal-constructors -Wexit-time-destructors -Wfloat-equal -Wframe-larger-than=4096 -Wstack-usage=4096)
add_library(test_flags INTERFACE)
target_compile_options(test_flags INTERFACE ${RT_TEST_COMPILE_FLAGS})
target_link_options(test_flags INTERFACE ${RT_LINK_FLAGS})
