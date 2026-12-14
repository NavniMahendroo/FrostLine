# The C++ starter bot is built with the engine so `arena play` can use it right away.
# Copy this folder to bots/community/<your-bot>/ to start your own C++ bot.
add_executable(ironclad bot.cpp)
target_link_libraries(ironclad PRIVATE frostline_json)
frostline_configure_target(ironclad)
