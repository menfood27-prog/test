# Austerity: auto arrest and wanted-player teleport

## Request

Improve auto arrest, follow wanted players by teleport until arrest, and provide an adjustable distance initially described as 100 studs. The user clarified that teleport should continue until arrest and described equipping handcuffs and holding mouse or touch until the arrest circle fills. Whether the distance controls target search, handcuff range, or both is awaiting their answer.

## Observed sources

- The repository's `austerity.lua` at base commit `02ee6991bf02a4f0925fae902efcc1d3c8bac5f6` contains player teleport and wanted status helpers, but no auto-arrest implementation was found by searching for arrest and handcuffs.
- The supplied `readyall(1).zip` contains `ReplicatedStorage/0322_Police.ModuleScript.lua`, a tutorial explaining use of handcuffs, and `ReplicatedStorage/0229_ArrestSight.ModuleScript.lua`, which contains sight and hold helpers. The archive does not reveal the live handcuff Tool implementation or the server-side arrest handler. Tutorial behavior does not establish the live arrest protocol or a server-accepted range.
- The existing script reads `Player.Stats.Wanted` and `Player.Stats.InPrison`; actual values and replication in the current game have not been verified in a running session.

## Change

`austerity.lua` contains off-by-default **Follow nearest wanted player** and **Auto use handcuffs (experimental)** toggles in Players → Teleport options. The latter equips a Tool named `Handcuffs`, attempts to activate and hold it while a wanted target is in the configurable client attempt distance, and releases on state changes, focus loss, timeout, or unload. The default 7 studs is only a client-side attempt filter, adjustable up to 100; it is not evidence that the game or server accepts an arrest at that distance. The follow feature selects another valid target if its current target is lost. Both features pause during another teleport or Step TP, and the stop button disables both.

Programmatic Tool activation and target selection are unverified in the real game and may not replicate a real mouse/touch hold. A successful activation call is not a confirmed arrest. The client tool's implementation and server handling remain unknown.

## Validation

- From the `project` directory: `../.luau-build/luau-compile --null -O0 austerity.lua` and `../.luau-build/luau-compile --null -O1 austerity.lua`; both exited 0.
- An isolated Luau harness with mocked players, tools, status and heartbeat passed 15 scenarios covering equip, hold and release, focus, menu, retargeting, imprisonment, timeout, other teleport and cleanup. These mocks do not validate actual game mechanics.
- No test has been performed in Austerity or on a phone/PC executor.

## Next steps

Get the user's answer about the adjustable distance. Test the experimental activation in the current game on the phone and PC; obtain the actual handcuffs client implementation and, where available, server arrest handling or a capture of a normal manual arrest. Verify target selection, activation, real hold behavior and range against that evidence. Do not assert that a client-side slider changes server arrest range without confirmation.
