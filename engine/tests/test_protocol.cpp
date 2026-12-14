#include "frostline/protocol.hpp"
#include "test_helpers.hpp"

using namespace frostline;
using frostline::testing::kCornerMap;
using frostline::testing::make_map;
using nlohmann::json;

TEST_CASE("a well-formed reply is parsed") {
  const ParsedReply reply =
      parse_reply(R"({"turn":4,"orders":[{"unit":1,"move":"N"},{"unit":3,"move":"STAY"}],"spawn":true})");
  REQUIRE(reply.ok);
  CHECK(reply.turn == 4);
  CHECK(reply.orders.spawn);
  REQUIRE(reply.orders.moves.size() == 2);
  CHECK(reply.orders.moves[0].unit_id == 1);
  CHECK(reply.orders.moves[0].move == Direction::North);
  CHECK(reply.invalid_entries == 0);
}

TEST_CASE("an empty object is a valid do-nothing reply") {
  const ParsedReply reply = parse_reply("{}");
  CHECK(reply.ok);
  CHECK(reply.orders.moves.empty());
  CHECK_FALSE(reply.orders.spawn);
  CHECK_FALSE(reply.turn.has_value());
}

TEST_CASE("unusable replies are rejected with a reason") {
  CHECK(parse_reply("hello").error == "reply is not valid JSON");
  CHECK(parse_reply("[1,2]").error == "reply must be a JSON object");
  CHECK(parse_reply(R"({"orders":{}})").error == "\"orders\" must be an array");
  CHECK(parse_reply(R"({"turn":"3"})").error == "\"turn\" must be an integer");
}

TEST_CASE("bad individual orders are skipped and counted") {
  const ParsedReply reply = parse_reply(
      R"({"orders":[{"unit":1,"move":"UP"},{"unit":"2","move":"N"},7,{"unit":3,"move":"W"}],"spawn":"yes"})");
  REQUIRE(reply.ok);
  CHECK(reply.invalid_entries == 4);
  REQUIRE(reply.orders.moves.size() == 1);
  CHECK(reply.orders.moves[0].unit_id == 3);
  CHECK_FALSE(reply.orders.spawn);
}

TEST_CASE("ready messages") {
  CHECK(parse_ready(R"({"type":"ready","name":"pebble"})") == std::optional<std::string>("pebble"));
  CHECK(parse_ready(R"({"type":"ready"})") == std::optional<std::string>(""));
  CHECK_FALSE(parse_ready(R"({"type":"turn"})").has_value());
  CHECK_FALSE(parse_ready("not json").has_value());
}

TEST_CASE("init and turn messages describe the game for one player") {
  const GameState state(make_map(kCornerMap), GameConfig{});
  const json init = make_init_message(state, 1, MatchInfo{42, 200, {"alpha", "beta"}});
  CHECK(init["type"] == "init");
  CHECK(init["you"] == 1);
  CHECK(init["seed"] == 42);
  CHECK(init["rows"].size() == 8);
  CHECK(init["bases"][1] == json::array({7, 7}));
  CHECK(init["players"][0] == "alpha");

  const json turn = make_turn_message(state, 0);
  CHECK(turn["type"] == "turn");
  CHECK(turn["turn"] == 0);
  CHECK(turn["units"].size() == 2);
  CHECK(turn["owners"][0] == "0.......");
  CHECK(turn["owners"][7] == ".......1");
}
