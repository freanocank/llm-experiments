# Which log belongs to which game?


[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The [session index](sessions.csv) lists 25 log segments under 24 session IDs. The September game appears twice because one player took over from another. Look for `20260911_093914` to see both parts. The first segment ends at skill step 3013, and the next recorded step is 3016.

| To find… | Open |
|---|---|
| What the agent saw before or after a request | [Game logs and screen text](raw/README.md) |
| What the player did after a collision or a handoff | [Event tables and replays](derived/README.md) |
| What changed between two versions of a question | [Test prompts and answer keys](cases/README.md) |

The last column of the index gives the deepest level recorded in that segment. A model listed as `unknown` could not be identified from the available evidence.

We used these games to develop the tests. Keep a game and all its variants together when splitting data, so a mirrored version of a familiar map cannot count as an unseen game.
