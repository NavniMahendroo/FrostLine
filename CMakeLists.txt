cmake_minimum_required(VERSION 3.20)

project(
  frostline_arena
  VERSION 0.1.1
  DESCRIPTION "Bot battle arena: a deterministic C++ engine for territory-capture matches"
  LANGUAGES C CXX
)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
  set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
endif()

option(FROSTLINE_BUILD_TESTS "Build the engine unit tests" ON)
option(FROSTLINE_SANITIZE "Build our targets with AddressSanitizer + UBSan (GCC/Clang)" OFF)
option(FROSTLINE_WARNINGS_AS_ERRORS "Treat compiler warnings in our code as errors" OFF)

# Every executable lands in build/bin, whatever the generator or configuration.
# The Python tooling relies on this to find the engine and compiled bots.
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
foreach(config IN ITEMS DEBUG RELEASE RELWITHDEBINFO MINSIZEREL)
  set(CMAKE_RUNTIME_OUTPUT_DIRECTORY_${config} "${CMAKE_BINARY_DIR}/bin")
endforeach()

# ---------------------------------------------------------------------------
# Dependencies
#   nlohmann/json and doctest are single headers vendored in engine/third_party.
#   reproc++ (cross-platform child processes) is fetched at configure time.
# ---------------------------------------------------------------------------
include(FetchContent)

set(REPROC++ ON CACHE BOOL "" FORCE)
set(REPROC_TEST OFF CACHE BOOL "" FORCE)
set(REPROC_EXAMPLES OFF CACHE BOOL "" FORCE)
set(REPROC_INSTALL OFF CACHE BOOL "" FORCE)
FetchContent_Declare(
  reproc
  GIT_REPOSITORY https://github.com/DaanDeMeyer/reproc.git
  GIT_TAG v14.2.7
  GIT_SHALLOW TRUE
)
FetchContent_MakeAvailable(reproc)

# Treat reproc's headers as system headers so our strict warnings don't flag them.
foreach(dep IN ITEMS reproc reproc++)
  get_target_property(dep_includes ${dep} INTERFACE_INCLUDE_DIRECTORIES)
  set_target_properties(${dep} PROPERTIES INTERFACE_SYSTEM_INCLUDE_DIRECTORIES "${dep_includes}")
endforeach()

add_library(frostline_json INTERFACE)
target_include_directories(frostline_json SYSTEM INTERFACE "${CMAKE_CURRENT_SOURCE_DIR}/engine/third_party")

add_library(frostline_doctest INTERFACE)
target_include_directories(frostline_doctest SYSTEM INTERFACE "${CMAKE_CURRENT_SOURCE_DIR}/engine/third_party")

# Applies the project's warning and sanitizer policy to one of *our* targets.
function(frostline_configure_target target)
  if(MSVC)
    target_compile_options(${target} PRIVATE /W4 /permissive- /utf-8)
    if(FROSTLINE_WARNINGS_AS_ERRORS)
      target_compile_options(${target} PRIVATE /WX)
    endif()
  else()
    target_compile_options(${target} PRIVATE -Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wsign-conversion)
    if(FROSTLINE_WARNINGS_AS_ERRORS)
      target_compile_options(${target} PRIVATE -Werror)
    endif()
    if(FROSTLINE_SANITIZE)
      target_compile_options(${target} PRIVATE -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all)
      target_link_options(${target} PRIVATE -fsanitize=address,undefined)
    endif()
  endif()
endfunction()

if(FROSTLINE_BUILD_TESTS)
  enable_testing()
endif()

add_subdirectory(engine)
add_subdirectory(bots/starter-cpp)

# Community C++ bots: any bots/community/<name>/CMakeLists.txt is picked up automatically.
file(GLOB community_bot_lists CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/bots/community/*/CMakeLists.txt")
foreach(list_file IN LISTS community_bot_lists)
  get_filename_component(bot_dir "${list_file}" DIRECTORY)
  add_subdirectory("${bot_dir}")
endforeach()

# End-to-end check with real child processes: two copies of the C++ starter bot play a
# short match. Unit tests use fake bots, so this is what catches platform-specific pipe
# bugs (it runs on every OS in CI, including Windows, without needing Python).
if(FROSTLINE_BUILD_TESTS)
  set(selfplay_spec "${CMAKE_BINARY_DIR}/selfplay-$<CONFIG>.json")
  file(
    GENERATE
    OUTPUT "${selfplay_spec}"
    CONTENT "{\"map\": \"${PROJECT_SOURCE_DIR}/maps/first-snow.json\", \"seed\": 1, \"turn_ms\": 2000,
 \"rules\": {\"max_turns\": 60},
 \"bots\": [{\"name\": \"ironclad-a\", \"command\": [\"$<TARGET_FILE:ironclad>\"]},
          {\"name\": \"ironclad-b\", \"command\": [\"$<TARGET_FILE:ironclad>\"]}]}
"
  )
  add_test(NAME engine-real-processes COMMAND frostline-engine run "${selfplay_spec}")
  set_tests_properties(
    engine-real-processes
    PROPERTIES PASS_REGULAR_EXPRESSION "\"faults\":\\[\\],.*\"turns\":60" FAIL_REGULAR_EXPRESSION "\"ok\":false"
    # A hung pipe should fail fast instead of eating the CI job's whole time budget.
    TIMEOUT 120
  )
endif()
