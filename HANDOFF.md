# Austerity: auto arrest and wanted-player teleport

## Request

Improve auto arrest, follow wanted players by teleport until arrest, and provide an adjustable distance initially described as 100 studs. The user clarified that teleport should continue until arrest. Whether the distance controls target search, handcuff range, or both is awaiting their answer.

## Observed sources

- The repository's `austerity.lua` at base commit `02ee6991bf02a4f0925fae902efcc1d3c8bac5f6` contains player teleport and wanted status helpers, but no auto-arrest implementation was found by searching for arrest and handcuffs.
- The supplied `readyall(1).zip` contains `ReplicatedStorage/0322_Police.ModuleScript.lua`, a tutorial explaining use of handcuffs, and `ReplicatedStorage/0229_ArrestSight.ModuleScript.lua`, which contains sight and hold helpers. The archive does not reveal the live handcuff Tool implementation or the server-side arrest handler. Tutorial behavior does not establish the live arrest protocol or a server-accepted range.
- The existing script reads `Player.Stats.Wanted` and `Player.Stats.InPrison`; actual values and replication in the current game have not been verified in a running session.

## Change

`austerity.lua` contains an off-by-default **Follow nearest wanted player** toggle in Players → Teleport options. It follows one living wanted player until they are no longer wanted, become imprisoned, die, or leave; then it selects the nearest remaining valid wanted player. It pauses during another player/object teleport or Step TP. The stop button disables it. It does not activate handcuffs and does not change their range.

## Validation

- From the `project` directory: `../.luau-build/luau-compile --null -O0 austerity.lua` and `../.luau-build/luau-compile --null -O1 austerity.lua`; both exited 0.
- An isolated Luau harness with mocked players, status, and heartbeat passed eight scenarios: closest target, target retention, status change, prison, other teleport pause, Step TP pause, toggle off/on, and dead target.
- No test has been performed in Austerity or on a phone/PC executor.

## Next steps

Get the user's answer about the adjustable distance. Obtain the actual handcuffs client implementation and, where available, server arrest handling or a capture of a normal manual arrest, then verify the target selection, action and range against that evidence. Do not assert that a client-side slider changes server arrest range without confirmation. Test in the current game and report the observed result.
