# Austerity: auto arrest and wanted-player teleport

## Latest work: selected sky recovery

Starting from `f2c60cb8cadd60e2265369e6e3cde05b05389897`, the user requested continuation. They previously reported that their chosen sky resets when the game changes its sky. The source already had periodic reapplication; the real game's current behavior and the cause of the report have not been observed.

`austerity.lua` fixes two source-level recovery cases for the standard sky selection: the periodic recovery no longer starts a new generation while the current asynchronous load is still pending, and a failed new selection is retried after 15 seconds even when the previous sky remains visible. In-flight completions are ignored after a selection change, Off, or advanced-sky activation. On a load failure a single notification is shown per selected name until success or a different selection. Game skies are still detached and restored by the previous logic; the existing 64-object tracking limit remains and can prevent complete persistence if exceeded. The separate advanced sky implementation is not otherwise changed. Asset access and visual correctness remain unverified.

Validation from `project`: `../luau-src/luau-compile --null -O0 austerity.lua` and `../luau-src/luau-compile --null -O1 austerity.lua` both exited 0; `git diff --check` exited 0. A temporary Luau mock passed 19 scenarios covering a long pending load, failure and retry with the old sky present, replacement by a new selection, game sky changes, destruction, advanced-sky activation and restore on Off. The Luau compiler was built using `make config=release -j4 luau-compile luau` from official Luau commit `658989e5a686c2983fc47bbf28c20a4733aef232`. No Roblox or phone/PC runtime was tested. Next test an actual game sky transition and resource load on both devices, and investigate the 64-sky limit if it is reached. Overall plan completion remains unmeasured.

## Latest work: sound replacement and diagnostics

Starting from `c2daadcb6f32e0fbcc1cd4ec7d4f096dd45c4918`, the user requested continued work; earlier they reported overlapping game and custom shot sounds, some unavailable sounds and sounds playing on taps. In `austerity.lua`, automatic shot replacement now waits until its selected preload reports `IsLoaded`; otherwise the existing shot-replacement mute condition remains false (independent `Mute Game Sounds` can still mute it). Failed calls do not advance the shot debounce. The new `Sounds → Shoot sound diagnostics` button reports the current selection, load state, candidate events, accepted play calls, deduplications, unavailable events, errors and last source to the screen and console. These counters do not prove a sound was audible or that a candidate was a real shot.

Inspection also found that the legacy kill sound handler stopped the original after finding an eligible name even when custom kill playback was disabled or failed. It now stops that original only after an accepted custom play call; automatic kill playback requires the selected template to report loaded. Test playback can still attempt unloaded assets. This does not guarantee audible playback or distinguish every game sound. The sound module now disconnects discovery and character listeners when stopped, replaces the character listener on respawn, and prevents stopped or delayed work from registering new sound hooks or creating preloads. An older copy of the script cannot retroactively receive the new cleanup logic. No live session was observed; the source of the reported tap behavior is not established.

Validation from `project`: `../luau-src/luau-compile --null -O0 austerity.lua` and `../luau-src/luau-compile --null -O1 austerity.lua` both exited 0; `git diff --check` exited 0. Temporary Luau mocks passed 11 shot readiness/event scenarios, 7 game-sound muting scenarios, 8 kill-playback scenarios, 4 kill-original-stop scenarios and 7 listener-lifecycle scenarios. The compiler was built using `make config=release -j4 luau-compile luau` from official Luau commit `658989e5a686c2983fc47bbf28c20a4733aef232`. Actual Roblox asset access, event provenance, audible playback, suppression and phone/PC behavior were not tested. Next test an available built-in sound and a failing selected sound, then compare diagnostic counters after a real shot versus tapping without firing, including after reload. Overall plan completion remains unmeasured.

## Latest work: feature search navigation

Starting from `f184215b3b3f7c7af0e6a2fdc2096363c682cf6a`, the user requested continuation. On Home → Quick Feature Search, the initial curated results now open the existing feature's settings instead of toggling it; the separate Quick Controls still toggle functions. The search matches translated path components as well as original names, translated names, paths and flags; indexed results show translated paths and kinds. A clear button, a larger phone search field, an explanatory label and translated search messages were added. Changing search resets the result list position. Controls and localization remain dependent on the existing UI implementation, and were not tested in Roblox on either device.

Validation from `project`: `../luau-src/luau-compile --null -O0 austerity.lua` and `../luau-src/luau-compile --null -O1 austerity.lua` each exited 0; `git diff --check` exited 0. Temporary Luau mocks passed 9 search translation/matching scenarios and 5 settings-navigation scenarios; a static check found distinct toggle declarations for all 52 curated entries. The Luau compiler was built with `make config=release -j4 luau-compile luau` from official Luau commit `658989e5a686c2983fc47bbf28c20a4733aef232`. Roblox UI layout, input and gameplay were not tested. No overall completion percentage is established. Next verify actual search navigation and layout on phone and PC, then continue the remaining feature and bug audit in `FEATURE_MATRIX.md`.

## Latest work: Triggerbot filters and control profiles

Starting from `84e867fd07aa9e25d1ef4a8b06af1948121381ee`, the user requested a Triggerbot whitelist and job filters, separate saving and loading of button and keyboard profiles through the existing config page, and further work on the broader screenshot list. The user clarified that item previews work; they were not modified in this work.

`austerity.lua` adds the existing shared aim whitelist to the Triggerbot tab, preserving offline whitelist entries when editing online selections and synchronizing the three dropdowns. Triggerbot offers all, selected, or excluded jobs and an optional existing role filter; unknown jobs are blocked when job filtering is active. The initial 16 names come from `readyall(1).zip`, SHA-256 `d387421a1040d7b863a12d5349218ecc9160eb6c28b221a1e2760488fc1a739c`, `ReplicatedStorage/0220_TeamHandler.ModuleScript.lua`; a button can merge names from the running game's `ReplicatedStorage.Modules.TeamHandler.Teams` if available. Current-game data and behavior have not been verified. Fixed the unreachable Guard branch of automatic role selection.

`Settings → Configs → Control profiles` now saves and loads named button and keybind profiles independently as `Austerity_buttons_<name>.json` and `Austerity_keybinds_<name>.json`; files require executor `readfile`/`writefile`. The ordinary common config also includes the key assignments. Profiles are validated and invalid loads are rejected; an attempted rollback is performed after a load error. No phone or PC executor has been tested. Legacy local mobile layout storage is still present.

Validation from `project`: `../.luau-build/luau-compile -O0 austerity.lua` and `../.luau-build/luau-compile -O1 austerity.lua` exited 0; `git diff --check` exited 0. Temporary Luau tests with mocks passed 8 separate-profile scenarios; earlier isolated checks passed 9 binding scenarios, 8 mobile-layout scenarios, 4 whitelist scenarios, 14 job/role scenarios, and 13 Triggerbot ray/target filtering scenarios. The real UI, game, firing and file persistence were not tested. No overall completion percentage is established; screenshot parity and previously documented issues remain open. Next verify actual game jobs, whitelist behavior and firing, and profile save/load on both devices; continue the screenshot audit in `FEATURE_MATRIX.md` without treating unsupported functionality as complete.

## Latest work: separate tabs

Starting from `ba4df9200e11afc92f3592221391538f11e11f3f`, the user requested separate Triggerbot and other clearer tabs for PC and mobile. The existing controls were moved without creating duplicate toggle/slider/dropdown flags: `Triggerbot`, `Auto combat`, `Weapon tuning`, `Object ESP`, `Bullet tracers`, `Character effects`, `Camera and world`, and `Sounds`. Ground items, vehicle and printer ESP are in `Object ESP`; world shaders, sky and weather are in `VISUALS → World`. Player ESP remains together with the existing linked player-ESP section. The tab sidebar remains a scrolling frame and its scrollbar is now visible.

Auto combat includes links to the existing Aim Assist, Triggerbot and weapon settings; Home shortcuts use the same search-index navigation. `FEATURE_MATRIX.md` records the new paths and the limitations. Configuration flag names and types were compared with the base revision. This does not verify control rendering, input, or gameplay on either device. Not all requested screenshot functionality or previous fixes are complete; Force Hit, Manipulation, Hitscan and Wallbang have no confirmed implementations, and Anti-Aim changes local rotation only.

Validation: `../.luau-build/luau-compile --null -O0 austerity.lua` and `../.luau-build/luau-compile --null -O1 austerity.lua` both exited 0; `git diff --check` exited 0. Static comparison found the same 411 integrated control definitions and 253 native flag declarations as the base revision; 13 relocated group locations and the scrolling sidebar were checked. A temporary Luau mock passed five cross-tab navigation scenarios. The real UI and game were not tested.

## Latest work: Triggerbot discovery and screenshot audit

Starting from `416644bcc92561ca34ee397e590407fdab039a4f`, the Home quick controls gained buttons to open the existing Triggerbot and Auto Combat sections. These use the existing search index and do not create duplicate combat systems. References to the old Keybind tab in relevant instructions were corrected to `Controls / Mobile buttons`, with Russian labels for the relevant controls.

Triggerbot is in `Aim assist → Triggerbot`. A diagnostics button reports the current detected input mode, whether an equipped gun and ammunition metadata were recognized, and whether the touch callbacks are available. The diagnostics does not fire or prove that a later shot will work. On touch, these callbacks depend on executor upvalue access and a compatible game client. Game source evidence is in `readyall(1).zip`, `ReplicatedStorage/0285_Controller.ModuleScript.lua` (tool and touch firing handlers) and `0281_HUD.ModuleScript.lua` (touch callbacks).

`FEATURE_MATRIX.md` records screenshot features found in source and the parts that remain unconfirmed. It does not claim screenshot parity or game testing. `../.luau-build/luau-compile --null -O0 austerity.lua` and `-O1` passed with exit 0. Temporary mocked tests passed three quick-navigation scenarios and six Triggerbot-diagnostic scenarios. No actual PC, mobile or game runtime was available.

## Latest work: search and tracers

The user asked to continue the wider Austerity work. Starting from commit `9de6e377f2b5aaf33b68cbf8aa0b3f1e820a72ec`, the feature search was extended to include text inputs and nested buttons. Text inputs now have a persistent label, a larger touch target, and participate in native page search ordering/filtering. Quick search matches multiple words across the name, translated name, path and flag, reports an empty result, and includes quick entries for wanted follow, experimental auto arrest and the active-functions list. UI behavior still requires live testing on phone and PC.

The 2D bullet tracer now clips the visible segment to a near plane and the viewport instead of hiding the entire line when one endpoint is behind the camera. Its endpoint dot is shown only when the real endpoint is on screen and in front. The 3D tracer and origin-based ownership heuristic remain unchanged; the game files' `Effects.Tracer` call does not itself provide a verified owner. Visual appearance, device performance and actual game behavior are not tested.

The Item farming Keep list now has a name filter matching the internal and display names. Preview rendering is limited to visible results when filtering. Both Keep and farm card previews reattempt rendering when their source object or availability of parts changes, including after a previously successful preview. The catalog still depends on objects and templates observable to the client and is not proven complete. A local Keep selection is not evidence that the game has stored an item.

Validation for these changes: from `project`, both `../.luau-build/luau-compile --null -O0 austerity.lua` and `../.luau-build/luau-compile --null -O1 austerity.lua` returned 0; `git diff --check` returned 0. Temporary Luau mock checks passed nine projection scenarios, seven search-matching scenarios, three search-registration scenarios, five item-preview-refresh scenarios and five Keep-filter scenarios. They do not substitute for Roblox testing.

The original wider list includes sky persistence, sounds, ESP, item farming, menu/mobile controls, transport and other features. Their current runtime status has not been fully audited, so no overall completion percentage is established. The previously reported sounds and sky issues remain to be verified against a live session. The included game archive is `readyall(1).zip` (SHA-256 `d387421a1040d7b863a12d5349218ecc9160eb6c28b221a1e2760488fc1a739c`), including `ReplicatedStorage/0285_Controller.ModuleScript.lua` and `0284_Effects.ModuleScript.lua` for tracer call/implementation evidence.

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
