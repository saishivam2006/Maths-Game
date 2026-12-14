# Math Quest — Endless Mushroom Kingdom

A local, offline, single-player maths adventure for Classes 5–6. Mario runs through an endless, scrolling Mushroom Kingdom of platforms, pipes, bricks, clouds and enemies. Maths is part of the journey: enemies, bosses and pink blocks ask addition, subtraction, multiplication and division questions in simple pop-ups with four answers.

The original **classic trails** (four stages, five trails each, golden maths gates) are kept and still available from the main menu.

## Play

1. Install Python 3.10 or newer.
2. Open a terminal in this folder and run `py -m pip install -r requirements.txt`.
3. Start the game with `py math_quest.py`.

Enter an email ID and player name, then press **PLAY ENDLESS ADVENTURE**.

## Endless adventure controls

| Key | Action |
| --- | --- |
| Space / ↑ / W | Jump (hold for a higher jump) |
| Down / S | Crouch |
| ← / A, → / D | Slow down, speed up |
| 1–4 or click | Answer a question |
| H | Hint |
| F | Use a 50:50 Star in a battle |
| Esc | In a battle, jump away (no reward). Otherwise pause |
| Z / X / C / V | Shield, magnet, double coins, Heart Mushroom |
| P / B / M / F11 | Pause, shop, mute effects, fullscreen toggle |

Endless Survival has no fixed levels or time limit. Wrong answers, spikes and falls cost a heart. Losing all three ends the run and opens a results screen with Play Again and Main Menu options. A Heart Mushroom restores one heart (up to three); an eight-answer streak or boss victory also restores a heart. The shop sells Heart Mushrooms.

## Maths in the adventure

- **Goombas** ask addition and subtraction. **Koopas** ask multiplication and division. **Piranha Plants** ask a mix.
- **Bosses** appear every few hundred metres and need several right answers to defeat.
- **Pink ? blocks** hold a bonus question for extra coins.
- Maths questions adapt to answers in Adaptive difficulty. In Endless Survival, a wrong answer greys out and costs one heart; remaining choices may still be tried if hearts remain. A hint appears after two attempts.

## Coins, rewards and shop

Coins, enemy victories, answer streaks and distance all add to the score. The **Shop** sells outfits (Green Hero, Fire Suit, Sky Blue, Golden Hero, Star Suit) and power-ups (Shield Flower, 50:50 Star, Coin Magnet, Double Coins). **Achievements** pay out bonus coins.

## Local profiles and learning data

The email field identifies a local player profile. This is an offline profile, not an email verification or password-based account; the game has no server and sends no data anywhere. Progress, coins, outfits, power-ups and achievements are stored in SQLite under `%LOCALAPPDATA%\MathQuest\mathquest.sqlite3` (or the user's home folder's `MathQuest` directory if `LOCALAPPDATA` is unavailable). Existing profiles are upgraded automatically.

Every submitted answer is recorded (stage 0 means the endless adventure; classic trails use stages 1–4) with the topic, question, submitted and expected answer, correctness, response time, attempt number, hint use and timestamp. **Learning Dashboard** shows correct and incorrect answers, overall accuracy, average and fastest correct response time, addition/subtraction/multiplication/division performance, separate Maths and Science results, strongest and improving topics, streaks, coins, high score, classic trail completion, and an accuracy chart across recent sessions. **Export Answers CSV** writes the signed-in profile's records to `Documents\MathQuest\exports\math_quest_answers.csv`.

Because email IDs and children's learning records are personal data, this prototype keeps them on the device. A shared teacher dashboard would need a separate, consent-based sync service.

## Performance notes

Pure Python and Pygame only: pixel-art sprites, sound effects and looping 8-bit music are generated locally at start-up. Only visible objects are drawn, off-screen world is discarded, and movement is time-based. Low/Medium/High/Ultra settings adjust scenery density and particle counts for different computers. The game remains playable without an audio device.

## Visual settings

The Graphics & Sound menu is available from the main map and pause menu. It includes Low, Medium, High and Ultra quality presets; fullscreen/windowed mode; Auto, 1366×768, 1600×900 and 1920×1080 display choices where supported; animation, particle effects, shadows, scenery, screen shake, synthesized 8-bit music and sound-effects toggles. The game starts fullscreen, scales its 1040×700 logical canvas without distorting the game view, and supports F11. Its aspect-ratio backdrop refreshes at a lower rate to keep fullscreen rendering responsive.

The endless route now changes environment every 900 metres through Mushroom Meadow, Sunset Dunes, Frosty Peaks and Moonlit Woods, with biome-specific skies, hills, ground palettes, trees, cactus silhouettes, stars and snow. Quality presets change scenery density and effect counts. Mario and enemy pixel sprites, tile textures, coins, blocks and the rest of the artwork are generated locally by Pygame; the project currently has no external art pack or network asset dependency.


## Science and learning settings

Open **Settings** from the main map or pause menu. Science Mode can be enabled or disabled; choose Maths Only, Science Only or Mixed Mode and Easy, Medium, Challenging or Adaptive difficulty. Science questions cover physics, chemistry, biology, environment and general science at a basic Class 7–8 level. The chosen learning settings are saved per local player. The dashboard and answer log separate Maths and Science records.

The window can be resized and scales the game to fit while preserving its proportions. Press **F11** or use the Display Mode setting to switch fullscreen/windowed.
