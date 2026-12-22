```
/fh_report podium date_from:01-08-2026 date_to:22-08-2026 top:3
```

Returns an ephemeral report listing whoever held those positions on each day in that range. If you have more than one server configured, add `server:` — see [Multiple servers](#multiple-servers-server--commands_channel_id) above.

Everything is optional and easy to type:

- **Dates** are written `dd-mm-yyyy` (also `25/12/2026`, `25.12.2026`, `25122026`, `25-12-26`, `25-12` for this year, or the old `2026-12-25`). `today`, `yesterday` and `7d` (seven days ago) work too, and the date fields suggest these as you type.
- Leave **both dates empty** and you get the **latest day with data**. `date_to` is **today** when only `date_from` is typed; `date_from` is the same day as `date_to` when only `date_to` is typed. Dates typed the wrong way round are swapped. A day is recorded in the history when it closes, so today only appears from tomorrow; if nothing is found, the answer says which dates the history does cover.
- `top` is **3** when left empty (1 to 50).
- A long answer is split into pages with **◀ Previous** / **Next ▶** buttons that anyone who sees the message can press (in a public channel the page changes for everybody), so it never goes over Discord's 6000-character limit for an embed.

# Fh_Report — DCSServerBot Plugin

> [!IMPORTANT]
> **Fh_Report is moving into DCSServerBot.** It has been merged, as the **Foothold** plugin, into
> [DCSServerBot](https://github.com/Special-K-s-Flightsim-Bots/DCSServerBot), which is now the source
> of new features and fixes. This repository is no longer developed.
>
> - **Not released yet:** today the Foothold plugin is only in the `development` branch of DCSServerBot.
>   Until a DCSServerBot release includes it, you can keep using this plugin.
> - **Once released:** move to the Foothold plugin, following
>   [its documentation](https://github.com/Special-K-s-Flightsim-Bots/DCSServerBot/tree/development/plugins/foothold).
>   The commands change from `/fh_report` to `/foothold` and the configuration file is `foothold.yaml`.
> - **Migration assistant:** with DCSServerBot stopped and the Foothold plugin present, run
>   `migrate_to_foothold.cmd`. It converts your configuration, keeps your Discord message and updates
>   `main.yaml`, saving a copy of what it changes. It does not switch the bot to another branch.

Automatically posts and keeps updated a Discord embed with the current Foothold campaign status — front line progress, zone control, and pilot leaderboard — reading directly from the Foothold save files. No database required.

Works on standalone single-node setups and on multi-node cluster setups (Master + Agent nodes) without any additional configuration.

---

## What it does

On a configurable interval the plugin reads the Foothold `.lua` save files and updates a single Discord embed in a configured channel with:

- **Progress bar** showing the balance of zone control between BLUE and RED
- **BLUE and RED zone columns** with zone levels and optional upgrade slot indicators, sorted by level and damage state
- **Pilot leaderboard** with rank, session, daily points, optional career card, and optional punishment status
- **Daily Podium** of the best pilots of past days, and a **Session History** of the finished sessions (one per map played) with the best pilots of each

The embed is always **edited in place** — it never spams new messages.

Multiple server instances are supported — each can have its own channel, campaign name, and display settings.

### Slash commands

| Command | Who | What it does |
|---|---|---|
| `/fh_report player` | everyone (admins can look up anyone) | a pilot's rank, session and career stats — see [personal stats](#fh_report-player--personal-stats-command) |
| `/fh_report podium` | everyone | who held the top places of the Daily Podium over a range of days — see [Daily Podium](#daily-podium) |
| `/fh_report sessions` | admins | the recorded sessions, with filters, per-session tables and a champions table — see [Session History](#fh_report-sessions--look-through-the-records-admins) |
| `/fh_report session_close`, `session_delete`, `session_reopen`, `session_edit` | admins | correct the session history by hand — see [Correcting the history](#correcting-the-history-by-hand-admins) |
| `/fh_report update` | admins | refresh the report now — see [update](#fh_report-update--refresh-the-report-now-admins) |
| `/fh_report upgrade` | admins | update the plugin from GitHub — see [upgrade](#fh_report-upgrade--update-from-discord-admins) |

---

## Requirements

- [DCSServerBot](https://github.com/Special-K-s-Flightsim-Bots/DCSServerBot) v3.x or later (by Special K)
- [Foothold campaign](https://github.com/leka1986/Lekas-Foothold) (by Leka) active on at least one DCS instance

Both ways Foothold writes its files are read: the older one (each table in one block) and the newer one, which saves in the background and writes each table one line per entry, through a temporary `.staged` file and a `.staged-backup` of the previous one. Pilots that Foothold keeps by name until it can tie them to a UCID (`legacyPlayers` in `Foothold_Ranks.lua`, `legacyPlayerStats` in the campaign save) are listed too, without a UCID, until they join and Foothold claims them.

---

## Installation

### Fresh install

1. Download the zip and extract it
2. Run `install.cmd` — it auto-detects your DCSServerBot installation
3. Edit `config/plugins/fh_report.yaml`:
   - Set each server block key to the **instance name** defined in your `nodes.yaml` (on a cluster, under its **node name**: see [Multi-node](#multi-node-master--agents))
   - Set `channel_id` and `campaign_name` for each server
4. Restart DCSServerBot

### Updating from a previous version

Run `install.cmd` — it detects the existing config and migrates it automatically:
- Preserves all your existing values
- Adds new variables with their defaults
- Updates header comments

---

## Configuration

All configuration lives in `config/plugins/fh_report.yaml`. The `DEFAULT` section applies to all servers and can be overridden per server block.

### Options reference

Listed in the same order they appear in `fh_report.yaml` itself:

| Option | Default | Description |
|---|---|---|
| `admin` | `Admin` | Comma-separated Discord role name(s) and/or username(s) allowed to view other players' stats with `/fh_report player` |
| `report_layout` | `R` | Which leaderboard tables to show, in what order, optionally rotating — see [Leaderboard](#leaderboard) |
| `points_detail_D` / `points_detail_S` / `points_detail_R` | none | Extra data each table shows beyond its own value — see [Leaderboard](#leaderboard) |
| `update_interval` | `300` | Seconds between embed refreshes. Not below `60`: Foothold saves about every 60 s, so shorter times gain nothing. Can also be set inside a server's block for that server alone — see [Update interval per server](#update-interval-per-server-update_interval) |
| `daily_reset_hour` | `0:00` | Time (`HH:MM`, 24 h, e.g. `8:30`) when daily points reset, in the time zone of the server's Scheduler `timezone` (UTC without one) — see [Daily reset time](#daily-reset-time) |
| `daily_reset_schedule` | — | Per-day reset time override (`HH:MM`, e.g. a different time on weekends) |
| `show_map` | `true` | `false` = hide the mission's map on the second line of the embed title — see [Map in the title](#map-in-the-title-show_map) |
| `bar_length` | `40` | Number of squares in the progress bar |
| `bar_style_emoji` | `false` | `true` = emoji bar 🟦🟥 (recommended for mobile) |
| `max_zones` | `15` | Max zones per column. Omit for all |
| `zone_name_length` | `16` | Max characters for zone names (8–24, clamped) |
| `slot_status` | `false` | `true` = show active vs destroyed upgrade slots |
| `sort_zones_by_waypoint` | `false` | `true` = sort zones by mission waypoint number instead of level — see [Zone ordering](#zone-ordering-by-mission-waypoint-sort_zones_by_waypoint) below |
| `strip_callsign` | `false` | `true` = strip flight callsign prefix from pilot names |
| `max_pilots` | `20` | Max pilots listed in each leaderboard table (R, S, D) — a whole number of 1 or more, `0` = no limit. The shipped config sets 20 so a new install on a big community does not list everyone; a config with no such line has no limit |
| `max_pilots_R` / `max_pilots_S` / `max_pilots_D` | `max_pilots` | The same, for the Rank / Session / Daily table only; shipped commented out, so they follow `max_pilots` until you uncomment one. See [Pilot limits](#pilot-limits-per-table) |
| `show_all_pilots` | `false` | `true` = split into multiple fields showing all pilots |
| `show_pilot_card` | `false` | `true` = show career stats card per pilot (requires Foothold v4.5+) |
| `pilot_card_icon` | `🔸` | Emoji shown at the start of the pilot career card line |
| `show_session_card` | `false` | `true` = show session combat stats card per pilot |
| `session_card_icon` | `🔸` | Emoji shown at the start of the session stats card line |
| `show_daily_card` | `false` | `true` = show daily combat stats card per pilot |
| `daily_card_icon` | `🔸` | Emoji shown at the start of the daily stats card line |
| `podium_days` / `podium_top` | `7` / `1` | Daily Podium settings when `report_layout` is `P` on its own — see [Daily Podium](#daily-podium) below |
| `podium_combined_days` / `podium_combined_top` / `podium_combined_min3_latest_day` | `7` / `1` / `false` | Daily Podium settings when `P` is combined with other letters — see [Daily Podium](#daily-podium) below |
| `session_history_count` / `session_history_latest_top` / `session_history_top` / `session_history_min_points` | `3` / `3` / `1` / `200` | The `H` block of finished sessions — see [Session History](#session-history) below |
| `show_punishment` | `false` | `true` = show punishment badges |
| `show_bob` | `true` | `false` = hide every Blue on Blue (`BoB`) count, taken from DCSServerBot's Mission Statistics plugin — see [Blue-on-blue](#blue-on-blue-bob) |
| `excluded_ucids` | none | List of UCIDs to hide from the leaderboard |
| `enable_updates` | `true` | `false` = this instance never reads, posts, or edits anything for this server — see [Enabling or disabling per instance](#enabling-or-disabling-per-instance-enable_updates) below |
| `show_player_cmd_hint` | `true` | `true` = add a footer reminder pointing players to `/fh_report player` |
| `player_cmd_hint_text` | `Type /fh_report player to see your own stats.` | Customize the footer reminder text |
| `show_new_release` | `true` | `true` = the footers note when a newer stable release exists (see *The "new release" note*); `false` = never look for it. Read from `DEFAULT`, applies to every server |
| `show_unranked_pilots` | `true` | `true` = pilots that only the campaign save knows (no record in `Foothold_Ranks.lua`) are also listed, without a rank. See [Pilots without a rank](#pilots-without-a-rank-show_unranked_pilots) |
| `saves_dir` | auto | *(per server only)* Override Foothold saves path. Only needed for non-standard locations |
| `commands_channel_id` | none | *(per server only)* Extra channel(s) allowed to run `/fh_report player`/`podium` for this server, besides its own report channel — see [Multiple servers](#multiple-servers-server--commands_channel_id) below |

### Example config

```yaml
DEFAULT:
  report_layout: DPSR
  points_detail_D: SR
  points_detail_S: RD
  points_detail_R: SD
  update_interval: 300
  bar_length: 40
  strip_callsign: true
  show_pilot_card: true
  show_punishment: true

DCS_Server:                           # instance name from nodes.yaml
  channel_id: 1458145804685541508
  campaign_name: "Operation — FootHold"
  excluded_ucids:
    - e435a8583ad34583b7a709f58d98a6af
```

---

## Zone display

| Zone type | Counted in bar | Listed in column |
|---|---|---|
| Active BLUE / RED | ✅ | ✅ Top, sorted by level and damage |
| Suspended BLUE / RED | ✅ | ✅ Bottom, shown as fully filled |
| Neutral (`side=0`) | ✅ | ❌ |
| Hidden (name starts with `hidden`) | ❌ | ❌ |

Neutral zones are counted in the progress bar but not listed. Suspended zones appear at the bottom shown as fully filled.

---

## Upgrade slot display (`slot_status`)

**`slot_status: false`** (default) — shows zone level as fully filled:
```
Bardufoss    🔹🔹🔹
Kalixfors    🔹🔹🔹🔹
```

**`slot_status: true`** — shows active vs destroyed upgrade slots (first 5 slots only):
```
Bardufoss    🔹◇◇     ← 3 slots, only 1 active
Kalixfors    🔹🔹🔹🔹  ← 4 slots, all active
```

- `🔹` = active BLUE slot · `◇` = destroyed BLUE slot
- `🔺` = active RED slot · `△` = destroyed RED slot

Only the first 5 upgrade slots are shown. Higher-numbered slots serve other purposes and are excluded.

---

## Leaderboard

### Report layout (`report_layout`)

Which leaderboard tables to show, and in what order, is built from five letters — use any subset, in any order:

| Letter | Table | Sorted by |
|---|---|---|
| `D` | Daily Leaderboard | Today's points |
| `P` | Daily Podium — historical closing events, see [Daily Podium](#daily-podium) | — |
| `S` | Session Leaderboard | Current session points |
| `R` | Pilot Leaderboard | Career rank |
| `H` | Session History — the finished sessions, see [Session History](#session-history) | — |

Examples:

```yaml
report_layout: R        # just the Rank table (the default)
report_layout: DS       # Daily table, then Session table
report_layout: DPS      # Daily, Podium, then Session — no Rank table at all
report_layout: DPSR     # all four, Daily first
```

`P` only makes sense combined with at least one of `D`/`S`/`R` — `P` on its own shows just the Podium and nothing else (see [Daily Podium](#daily-podium)).

`report_layout: none` shows no tables at all — just the campaign progress bar and the BLUE/RED bases. It can also be one of the groups in a rotation (e.g. `DPS, none`). A `D` table is silently skipped on a cycle with no daily data yet.

**Rotating between compositions** — comma-separate any number of them to cycle through, one step per `update_interval`, wrapping back to the first after the last:

```yaml
report_layout: DP, SR
```

Shows `DP` one cycle, `SR` the next, `DP` again, and so on — no separate cadence setting, and it always restarts at the first group after a bot restart. Daily/Podium data is kept up to date every cycle regardless of which group happens to be showing.

### Extra data per table (`points_detail_D` / `points_detail_S` / `points_detail_R`)

By default each table shows only its own value — e.g. the Session table shows just `(S: nnn)`. To show more, list the letters you want (`D`/`S`/`R`) in the order you want them, per table:

```yaml
report_layout: DPSR
points_detail_D: SR   # Daily table   → (D: nnn · S: nnn · R: nnn)
points_detail_S: RD   # Session table → (S: nnn · R: nnn · D: nnn)
points_detail_R: SD   # Rank table    → (R: nnn · S: nnn · D: nnn)
```

Nothing is added automatically — not even the table's own letter — so if you want a table's own value shown, its own letter has to be in its own string. This also means you can do things that weren't possible before, like a Session table sorted by session activity but displaying only Rank:

```yaml
report_layout: S
points_detail_S: R    # → (R: nnn), the table's own session value is omitted on purpose
```

These two settings are global — they apply the same regardless of which `report_layout` group is currently showing, if you're rotating between several.

> **Upgrading from an older version?** Your existing `points_order` / `compact_points` config is converted to `report_layout` / `points_detail_D`/`S`/`R` automatically the first time you run `install.cmd` — see the [Changelog](#changelog) for the exact mapping. Nothing to do by hand.

### Callsign stripping (`strip_callsign: true`)

- `UZI 1-1 | Pilot1` → `Pilot1`
- `GUNSTAR 11 | Pilot2 | 307` → `Pilot2` ← numeric trailing segment discarded
- `Ford 1 - Pilot3` → `Pilot3`
- `[SQD] Pilot4` → `[SQD] Pilot4` ← squadron tags preserved

### Pilot ranks

| Credits | Rank |
|---|---|
| 0 | Recruit |
| 3,000 | Aviator |
| 5,000 | Airman |
| 8,000 | Senior Airman |
| 12,000 | Staff Sergeant |
| 16,000 | Technical Sergeant |
| 22,000 | Master Sergeant |
| 30,000 | Senior Master Sergeant |
| 45,000 | Chief Master Sergeant |
| 65,000 | Second Lieutenant |
| 90,000 | First Lieutenant |
| 120,000 | Captain |
| 155,000 | Major |
| 195,000 | Lieutenant Colonel |
| 240,000 | Colonel |
| 290,000 | Brigadier General |
| 345,000 | Major General |
| 405,000 | Lieutenant General |
| 470,000 | General |
| 540,000 | General of the Air Force |

### Pilot career card (`show_pilot_card: true`)

Requires Foothold v4.5 or later. Shows a career stats line below each pilot in the Rank table only (the `R` letter in `report_layout`). Data sourced from Foothold_Ranks.lua — historical career totals, not session or daily stats. Values of zero are omitted. If all values are zero the card is not shown.

The icon preceding the card line is configurable via `pilot_card_icon` (default: 🔸).

```
🥇 `Pilot1` — Colonel (R: 241,500)
·　🔸 129h Fixed · 13h Helo · 47 Kills · 23 Traps · 12k lbs · 3 Deaths
🥈 `Pilot2` — Lieutenant Colonel (R: 198,320)
·　🔸 89h Fixed · 31 Kills
·　⚖️ JAG indictment filed (32 p.p.) 🔨🔨🔨
```

Stats shown:
- Fixed-wing flight hours (total minus helicopter)
- Helicopter hours (only if > 0)
- Total kills
- Carrier traps
- In-flight refuels received
- Pilot deaths

### Blue-on-blue (`BoB`)

`show_bob` (default `true`; a config without the line counts as `true`) switches all of this on or off. `false` hides every `BoB` below and skips its database queries; the penalties in force of `/fh_report player` stay under `show_punishment`.

`n BoB` appears in the stats card of a pilot (rank, session and daily cards), always as the second-to-last entry, right before Deaths, and it is never dropped when a card is cut to its maximum size. It is the friendly fire DCS actually reported, read from the DCSServerBot **Mission Statistics** plugin (`missionstats`): a player's hit or kill on a unit of their own coalition. **BoB = destroyed + damaged.** Without that plugin (or with its persistence off) there is no data and `BoB` is simply left out.

- *Destroyed*: every kill of a friendly unit.
- *Damaged*: DCS reports every single hit as an event, so hits are grouped into one incident per attacker, victim and minute. A group is not counted when a kill of that victim type happened in that same minute, so a kill never counts twice.
- Hits on yourself and on neutral units are ignored.

| Card | Counts |
|---|---|
| Rank (`show_pilot_card`) | everything Mission Statistics has kept, on all servers |
| Session (`show_session_card`) | this server since the current session started |
| Daily (`show_daily_card`) | this server since the last daily reset |

**Session** here is the life of the Foothold campaign (the *Session Leaderboard*): it starts when the campaign is reset and keeps going through mission reloads. It is only used to count things since then (the session `BoB`); no date is ever shown. A reset is noticed when:
- the **save file changes name** (another map) or **reappears** after the "campaign not started" screen (the admin deleted the tracking files): a new session right away;
- the save is **reset in place** (Foothold empties the *same* file when a campaign is won, so the file's creation date says nothing): every known pilot gone, or points and kills both dropping. It is confirmed on a second look one cycle later, so a read that catches the file while Foothold is rewriting it cannot restart the session.

The start is dated at the mission start DCSServerBot recorded since the campaign was last seen intact (Foothold reloads the mission right after a reset), or at the moment it was noticed when there is none or the gap is over an hour. A campaign already running when Fh_Report first looks at it has no known start, so it counts from the daily reset before that first look: the session always includes the day, until the next reset is noticed. Each noticed reset is written to the bot log (`new campaign session … from …`). The state, with a small baseline of pilots so a bot restart does not lose track, is kept in `.fhc/fhr_session.json`.

`/fh_report player` adds, before Career Stats:
- **Career Stats** gets a `Blue-on-Blue (BoB)` line under `Kills`, with the same all-time number as the rank card and its detail, e.g. `19 (5 destroyed · 14 damaged)`;
- the **Session Stats / Daily** table gets a `BoB` row (session and daily counts side by side, second-to-last, before Deaths; left out when both are zero);
- **Blue-on-Blue (BoB)**: this session's and today's counts (no all-time total, so it matches the stats; the section is left out when both are zero), and the incidents of the **current session on this server** (up to the latest 10, with a note when there are more), with date and victim (the player's name, or `AI unit (type)`).
- **Penalties in force** (only with `show_punishment: true`, from the **Punishment** plugin): the level, name and hammers the player currently holds, as in the main embed, plus what sustains it by event (`Team kill ×1 (10.8 p.p.) · Friendly fire ×2 (4.8 p.p.)`). These are the points left **after Punishment's decay**: they drop level by level and the section disappears once they reach zero, while the BoB history stays. Punishment counts everything it sanctions (not only BoB) and cannot be tied to one specific BoB incident.

### Session and daily stats cards (`show_session_card` / `show_daily_card`)

Similar cards showing combat stats for the current session or the current day, shown only on the Session table (`S`) or Daily table (`D`) respectively. Data comes from the campaign save file (playerStats), not from career totals.

```
🥇 `Pilot1` — Staff Sergeant (S: 11,357)
·　🔸 5 Msn · 3 Ach · 5 Air · 4 SAM · 27 Ground · 1 Death
```

Shows up to 7 fields, in priority order: missions completed (`Msn`: every mission objective, including map-specific ones and the CTLD logistics a pilot is paid for — zone upgrades, zone supply deliveries, warehouse and special deliveries, upgrade transfers; kills, deaths, captures, zone captures, rescues, refuels and counters are not missions), achievements unlocked (`Ach`), air/helo kills, SAM kills, ground/structure/infantry kills, ship kills, pilot rescues (`Resc`), refuels, deaths. Lowest-priority fields are dropped first if there are more than 7 with data. Deaths is always shown if greater than zero. Values of zero are omitted; if everything is zero the card is not shown.

The daily card uses the same daily reset mechanism as daily leaderboard points (see `daily_reset_hour` above). Icons are configurable independently via `session_card_icon` and `daily_card_icon` (default: 🔸 for both).

**Manual reset**: this plugin has no commands. To manually reset the daily counters (points and stats), delete `saves_dir/.fhc/fhr_daily_snapshot.json` (and the older `daily_snapshot.json` too, if it is still there) — the counter always restarts cleanly at 0, never retroactively counting what was already accumulated. A campaign restart (new map, admin reset) is also detected automatically: if both total points and total kills drop for common players, the snapshot resets on its own.

---

## Where a server runs (footer tag)

On a cluster of **more than one node**, the footer of every embed (the report, `/fh_report player` and `/fh_report podium`) adds a letter after the version, so you can see where each server works: `Fh_Report Ver. 14.3.1 • M` means the server runs on the **Master**, `• N` that it runs on a remote **node**. With a single node there is no tag.

## `/fh_report update` — refresh the report now (admins)

`/fh_report update` refreshes a server's report embed immediately, without waiting for the next cycle. It is for admins only (the roles or names in the `admin` option of that server's block) and it replies privately.

It is most useful for a server whose mission is **paused or stopped**: the plugin does not refresh those on its own (see [Update interval per server](#update-interval-per-server-update_interval)), and this command reads the Foothold files as they are and updates the embed **without unpausing or starting anything**.

- With several servers, use the `server` option; left empty it uses the server of the channel where you run it, like the other commands. `commands_channel_id` applies as usual.
- A server with `enable_updates: false` is not refreshed: the command says so.
- If the `report_layout` rotates between compositions, a manual refresh advances it one step, like any other refresh.
- It never runs at the same time as the automatic refresh of the same server.
- The reply is private and removes itself: after 10 seconds when the update worked, after 30 seconds for anything else (a refusal or an error), so it does not clutter the channel.

## `/fh_report upgrade` — update from Discord (admins)

`/fh_report upgrade` checks GitHub for a newer version of this plugin and offers to install it. It needs the `Admin` role of DCSServerBot, replies privately, and only the admin who ran it can press the buttons.

1. The reply shows the installed version and what is newer, with the release notes: the latest **release**, and the **development branch** when its version is higher. A **pre-release** is marked with a clear warning.
2. Buttons: **Update to release**, **Update to development branch**, **Cancel** (or let it expire after two minutes). Running the command and cancelling is the way to just check. A button is disabled when there is nothing newer on that side.
3. The development branch is work in progress and may contain errors, so choosing it first shows a **warning of the risk**, and nothing is installed until you press **Accept the risk and update**.
4. When the update finishes you are told it worked and asked whether to **restart DCSServerBot now** or **later**. If you restart, the message updates by itself once DCSServerBot is back, confirming which version is running, and then disappears. Messages that only inform (nothing newer, a cancelled or expired offer, *Later*, an error) remove themselves after a few seconds. The new version only takes effect after a restart: choosing *Later* leaves it installed and active at the next restart.
5. Safety:
   - It downloads only from this plugin's GitHub repository, over HTTPS (a release's zip, or the development branch's).
   - Only the plugin's own files are taken from that zip; each one is checked (it must compile, and the version inside must be what was announced) before anything is replaced.
   - The previous files are kept in `plugins/fh_report/.backup`, and if anything fails halfway they are put back and nothing restarts.
   - Your `fh_report.yaml` is migrated with the downloaded migration script, the same one `install.cmd` runs.
   - Other files you keep in the plugin folder are not touched.
6. The restart is the same one as DCSServerBot's own `/node restart` on the master node. It relies on how you start the bot: launched with `run.cmd` (or `run.sh`, or a service that starts it again) it comes back by itself; launched any other way it would only stop.

### If something goes wrong

- If the installation itself fails, the previous files are put back by the plugin and nothing restarts.
- If the new version installs but does not work (the bot or the plugin fails to start), stop DCSServerBot, copy the files from `plugins/fh_report/.backup` over the ones in `plugins/fh_report` (all of them except `RESTORE.txt`, keeping the `schemas` subfolder) and start it again. `.backup/RESTORE.txt` says the same. `.backup` holds only the plugin files, not `install.cmd`; to use that, download a release from GitHub.

It is not an automatic updater: nothing happens unless an admin runs the command and confirms. `install.cmd` stays the way to do the first installation, and the way to update a version older than the one that introduced `/fh_report upgrade`.

### The "new release" note in the footers

When a newer **stable release** exists (pre-releases and the development branch never count), the footer of every embed says so after the version, for example `Fh_Report Ver. 14.5.0 • M · 📣 Ver. 14.6.0 available`. GitHub is looked at only when the day closes and when an admin runs `/fh_report update` (at most once every six hours otherwise), and nothing is shown if it cannot be reached. The note disappears by itself once that version is installed. Admins update with `/fh_report upgrade`. Turn it off with `show_new_release: false` in `DEFAULT`.

## Pilots without a rank (`show_unranked_pilots`)

Foothold writes its ranking file, `Foothold_Ranks.lua`, only when the ranking system is on: `RankingSystem = true` in the mission's `Foothold_Config.lua` (with `false`, the default of that file, no pilot is saved there). A pilot who has just joined a campaign that has ranks has no record yet either. The leaderboards are built from that file, so without a record the pilot would not be listed, however many points the campaign save holds for them.

With `show_unranked_pilots: true` (the default) those pilots are read from the campaign save (`playerStats`: points and stats) and:

- are listed in the **Session** and **Daily** tables with their points and, if enabled, their stats cards, **without a rank** (there are no credits to rank them by);
- are **not** in the **Rank** table, which needs credits;
- appear in the Podium without a rank, as pilots unknown to the ranking always did;
- can use `/fh_report player` when their UCID can be matched (from the save or from the `ucidToName` table of `Foothold_Ranks.lua`).

`false` goes back to listing only the pilots that have a record in `Foothold_Ranks.lua`. Turning the ranking system on in Foothold is a gameplay decision of its own (shop and carrier restrictions, rank loss when killed): this option only makes the report useful when it is off.

## Configuration editor (`tools/fh_report_config.cmd`)

A small window to change `fh_report.yaml` without editing the text: the options are grouped in tabs (Server, Layout, Refresh and reset, Map and zones, Pilot cards, Podium, Pilots, Footer), each with its explanation (the **?** button shows the full text from the file header), the release it appeared in, what applies now and where it comes from (this block, `DEFAULT` or the plugin's own default). You edit `DEFAULT` or one server at a time, and **Add server...** creates a new block.

- The file keeps its comments and order; only the lines you change differ. Values are checked as you type (the reason appears under the field) and the whole file again when you save, with a list of **Problems** at the bottom; double-click one to go to it.
- **Save** keeps the previous file next to it as `fh_report.yaml.<date>.bak` (the last ten are kept). DCSServerBot reads the file when it starts, so restart the bot afterwards.
- If the file cannot be read (for example a key written twice, which stops the plugin from loading), the editor says which line and **File > Open the file in a text editor** lets you fix it.
- **Without Python:** `Fh_Report_Config.exe` has Python, tkinter and the option list packed inside; nothing else to install. GitHub builds it by itself (a workflow, tested before it builds and run once built to check it starts) and keeps the latest one in the **[`builds` branch](https://github.com/pierpaolobirdi/fh_report-dcsserverbot-plugin/tree/builds)**: open `Fh_Report_Config.exe` there and download it (its SHA-256 is next to it). Put it next to `fh_report_config.cmd` (or in `tools\dist`) and the launcher uses it, or just run it from anywhere. It is rebuilt whenever the editor or the option list changes; it is not part of the plugin and `/fh_report upgrade` does not touch it. `tools\build_exe.cmd` builds the same file by hand. Without the `.exe` the launcher looks for a Python with tkinter and ruamel.yaml (DCSServerBot's own first, then the ones installed on the computer) and, if there is none, says so in a window.
- It lives in `tools/` of the release (next to `install.cmd`), is run with `tools\fh_report_config.cmd [DCSServerBot folder]` and uses DCSServerBot's own Python (`%USERPROFILE%\.dcssb`), which already has ruamel.yaml; the last folder used is remembered. It is **not** installed or updated by `/fh_report upgrade`: use the copy that comes with the release you downloaded. It describes the options of the release it comes with and takes their types and limits from the schema of the installed plugin, so use the copy of the release you have installed.
- Dark window with an amber accent. Windows only for now.

## Settings in the DCSServerBot web console

The plugin ships a schema (`plugins/fh_report/schemas/fh_report_schema.yaml`), so the web console's **Settings** page builds a form for `fh_report.yaml` (switches, numbers and text fields for every option, per `DEFAULT`, node or server block). The same schema is used by DCSServerBot to check the file when it loads. Notes:

- Saves apply after a restart of the bot, like any other plugin setting.
- `report_layout` is a text field: letters `D`, `P`, `S`, `R`, or groups separated by commas (`DP, SR`).
- A new variable is added to the schema together with the plugin. `/fh_report upgrade` and `install.cmd` install the schema file with the rest, and `migrate_config.py` (which both run) puts it in place too, so it also arrives when the update is made by an older version of the command.
- If you copy the plugin files by hand, copy the `schemas` folder as well, or run `migrate_config.py` on your `fh_report.yaml`: without the schema the settings form is shown read-only.

## `/fh_report player` — personal stats command

A read-only slash command that shows a single player's full stats as a private (ephemeral) message — no buttons, nothing editable, just information.

```
/fh_report player
/fh_report player player_name:Pilot1
```

- With a single server configured, this works from **any channel** — no need to specify it. With more than one server configured, see [Multiple servers](#multiple-servers-server--commands_channel_id) below.
- **Without `player_name`**: shows your own stats, resolved via your linked Discord account (the same link used by `/linkme`). If your Discord isn't linked yet, you'll be prompted to run `/linkme` first.
- **With `player_name`**: only available to admins (see `admin` config option below). Everyone else gets a permission error and should leave it empty to see their own stats.
- If the player has linked their Discord account with `/linkme`, their **Discord avatar** appears at the top right of the card. Without a link (or if DCSServerBot does not answer in time) the card is shown without it.

The embed shows, in order: UCID, Last seen, a combined Session + Daily stats table, Career Stats (from `Foothold_Ranks.lua`), and current mission status. Session and Daily points are shown directly in the combined table's title (e.g. `Session Stats (S: 10,971)` / `Daily (D: 890)`).

Unlike the compact cards on the main campaign embed, this table shows **every individual stat key** side by side for Session and Daily, not just the summarized categories — nothing is capped or dropped (a `-` means no value on that side). Rows are sorted in a fixed order: mission objectives first (generic ones like CAP/SEAD/CAS mission, and map-specific ones such as "Destroy enemy Bridge" — anything that isn't one of Foothold's standard non-mission stats counts as a mission) → achievements → air → helo → SAM → infantry → ground units → structure → ship → pilot rescues → refuels → any other/unrecognized stat key → deaths always last. A couple of stats get friendlier labels/units to avoid confusion: Foothold's own `Flight time` counter (limited to helicopters and a few transport aircraft — see the Career Stats note above) shows as **Transport Flight Time: Xh Ym**, and `Refueling` shows as a plain event count (**N events**) rather than a bare number.

### Who can look up other players (`admin`)

```yaml
admin: Admin, SomeSpecificUser
```

Comma-separated list — each entry can be a Discord **role name** (as defined in your server) or a specific **username**. Defaults to `Admin` if not set. Anyone not on this list can only ever see their own stats.

### Map in the title (`show_map`)

When DCSServerBot knows which map the mission runs on, it's shown as a second line of the embed title:

```
📡  Operation Nova314 — FootHold
🗺️  Afghanistan
```

The map is read from DCSServerBot — it is never configured here, so it can't disagree with the mission. The last known map is kept per server while the bot runs and replaced when DCSServerBot reports another one. If none is known yet (for example, the bot restarted while the server is stopped), it is read once from the current mission file. Until a map is known, nothing is shown. Hide it with `show_map: false`.

### Files in `.fhc`

Everything Fh_Report keeps in `Saves\.fhc` starts with `fhr_` (`fhr_daily_snapshot.json`, `fhr_daily_history.json`, and `fhr_session.json` with the campaign session start, and `fhr_session_history.json` with the finished sessions); files starting with `fhc_` belong to Fh_Control (`fhc_waypoints.lua` is shared by both). Earlier versions kept the two daily files under the same names without `fhr_` (`daily_snapshot.json`, `daily_history.json`): they are still read until the new file exists, and the old copy is deleted by a later cycle, once the new one has been read back successfully. The deletion goes through DCSServerBot's node API, so it also works on remote agent nodes; on a DCSServerBot too old to have it, the old file is simply left unused.

### Footer reminder (`show_player_cmd_hint`)

By default, the main campaign embed's footer includes a short reminder pointing players to the command:

```
Type /fh_report player to see your own stats.
```

Disable with `show_player_cmd_hint: false`, or customize the wording with `player_cmd_hint_text`.

### Multiple servers (`server` / `commands_channel_id`)

This applies to both `/fh_report player` and `/fh_report podium`.

- **One server available** (configured and registered in DCSServerBot — the ones the `server` option lists): nothing to do — both commands work from any channel, and there's nothing to specify. A block of a server that is off or not registered does not count as a second one.
- **More than one server available**: a `server` option (with autocomplete) appears on both commands. Leave it empty only in the channel DCSServerBot assigns to one of your servers (the option's list then shows just that server, and that is the one used); anywhere else you must pick one from the list. The list shows every server when you run the command outside those channels.

By default, both commands can be run from **any channel**, for any number of servers. To restrict that, set `commands_channel_id` per server — a list of extra channels (besides that server's own report channel) where its commands are allowed:

```yaml
commands_channel_id:
  - 1234567890123456789
  - 1234567890123456780
```

Once set for a server, its commands only work from its own report channel or one of these — from anywhere else, the bot replies with an error instead. This is independent of how many servers you have configured; it's evaluated per server.

---

## Punishment badges (`show_punishment: true`)

Reads accumulated punishment points from the DCSServerBot Punishment plugin and shows a badge below each sanctioned pilot in the leaderboard:

```
🥇 `Pilot1` — Technical Sergeant (R: 19,765)
🥈 `Pilot2` — Staff Sergeant (R: 14,639)
·　🔍 `Pilot2` JAG's investigation (18 p.p.) 🔨🔨
🥉 `Pilot3` — Aviator (R: 2,626)
·　⚖️ `Pilot3` JAG indictment filed (32 p.p.) 🔨🔨🔨
```

| Points | Icon | Status | Severity |
|---|---|---|---|
| 1 – 10 | 🧿 | JAG's watch | 🔨 |
| 11 – 25 | 🔍 | JAG's investigation | 🔨🔨 |
| 26 – 50 | ⚖️ | JAG indictment filed | 🔨🔨🔨 |
| 51 – 100 | ⛓️ | Confined to quarters | 🔨🔨🔨🔨 |
| 101 – 200 | 🔒 | Brig time | 🔨🔨🔨🔨🔨 |
| 200+ | 💀 | Dishonorably discharged | 🔨🔨🔨🔨🔨🔨 |

Requires the DCSServerBot Punishment plugin. If not present, the option is silently ignored.

---

## Multi-node (Master + Agents)

### What runs where

Fh_Report runs **only on the Master**. It reads and writes each instance's Foothold files (the `Saves` folder, including `.fhc`) through DCSServerBot's node API, wherever the instance runs. Nothing is installed on the agent nodes and no shared drive is needed. If you set `saves_dir` by hand, it is a path **on the node that hosts the instance**; left empty it is found automatically.

### How a server is identified

A server is identified by its **node name** plus its **instance name**, not by the instance name alone. The node name is the one from `nodes.yaml`, the same you use in DCSServerBot's other plugin configs. Instance names only have to be unique inside one node, and DCSServerBot's default (`DCS.dcs_serverrelease`) appears on every node of a cluster, so the instance name alone cannot say which server you mean.

### Writing the config

Two forms are accepted, and **they can be mixed in the same file**.

**By node (recommended on a cluster):** each block goes under its node.

```yaml
DEFAULT:
  report_layout: R

MyNode1:
  DCS.dcs_serverrelease:
    channel_id: 1234567890123456789
    campaign_name: "Server A"

MyNode2:
  DCS.dcs_serverrelease:
    channel_id: 1234567890123456780
    campaign_name: "Server B"

# the flat form still works, mixed in the same file (instance name unique in the cluster)
DCS.otra:
  channel_id: 1234567890123456781
```

**Flat (the classic form):** the block is named after the instance (`DCS.otra:` above). It is fine whenever that name is unique in your cluster. With a single node nothing changes: your existing config keeps working untouched.

For each server the plugin looks, in this order, for: (1) a block under its **node** (`<node>:` then `<instance>:`), (2) a **flat** block named after the instance, (3) otherwise the server has no block and is ignored. So a `<node>:` entry wins over a flat block with the same instance name. `DEFAULT` applies to every server, whichever form it uses, and each block overrides it as usual.

### When a flat block is ambiguous

If a flat block's name matches instances on **several nodes**, the plugin cannot know which one you meant. **None of those servers gets a report** (it never guesses or posts to the wrong channel) and a **warning is written once to the bot log** listing the nodes involved. Fix it by moving the block under the node it belongs to; if the same settings are meant for several nodes, repeat the block under each one.

The bot log also tells you about entries that match nothing: a `<node>:` name no node has, a node without that instance, or a flat block whose instance does not exist.

### Discord messages and commands

- Each server keeps its **own** report message in its own channel. Message ids saved by older versions are moved automatically to the right server when the instance name is unique; if it is ambiguous the old id is dropped and the plugin finds its message again by looking in the channel, so nothing is duplicated.
- The `server` option of `/fh_report player` and the other commands lists the servers of every node that DCSServerBot has registered and that have a block. With only one available it is used automatically; with several and `server` left empty, the server **of the channel where you run the command** is used; if that channel belongs to no server, the available ones are listed.

### Choosing which servers get a report

A server without a block is ignored, so to have reports on only some servers, write only their blocks. `enable_updates: false` (see [below](#enabling-or-disabling-per-instance-enable_updates)) pauses a server's report while keeping its block; the `/fh_report player` command keeps working for it.

- **Set the update rate per server** with `update_interval` inside its block (see [Update interval per server](#update-interval-per-server-update_interval)): a long one for remote nodes saves reads, a short one for servers on the Master.
- **Keep groups apart** with the per-server options: its own `channel_id`, `admin` roles and `commands_channel_id` (see [Multiple servers](#multiple-servers-server--commands_channel_id)), so a command typed in one group's channel cannot query another group's server.
- **The daily reset follows each server's own time zone**: the `timezone` of that instance in the Scheduler plugin (see [Daily reset time](#daily-reset-time)), so nodes in different regions can reset at their local time.

---

## Update interval per server (`update_interval`)

`update_interval` is the number of seconds between refreshes of a report. Each refresh reads the server's Foothold files, so on a cluster it is also the main cost in I/O operations: on a server of the Master it is cheap, on one of a remote node every read crosses the network. You can therefore choose the rate per server.

- In `DEFAULT` it applies to every server (default `300`).
- Written **inside a server's block** (flat or under its node) it applies to that server alone, and `DEFAULT`'s value is ignored for it.

```yaml
DEFAULT:
  update_interval: 300

MyNode1:                       # the Master: reads are cheap
  DCS.dcs_serverrelease:
    channel_id: 1234567890123456789
    update_interval: 60

MyNode2:                       # a remote node: fewer reads
  DCS.dcs_serverrelease:
    channel_id: 1234567890123456780
    update_interval: 600

DCS.otra:                      # no value of its own: uses DEFAULT's 300
  channel_id: 1234567890123456781
```

**How the intervals combine.** The plugin keeps one loop, and the **shortest interval in the file sets its beat** (60 s above). Every other server updates every whole number of beats, **rounded up**: the 300 s server every 5 beats, the 600 s one every 10. A server whose interval is not a multiple is rounded up, so with a beat of 60 s a server set to 100 s updates every 120 s. Use multiples of the shortest interval and you get exactly what you write. A server that appears later (a node registering after the bot starts) is updated at once.

Things to know:
- **Don't go below 60.** Foothold rewrites its save file about every 60 seconds (every 30 during the first moments after the mission starts), so a shorter interval only repeats reads of data that has not changed.
- **Only a running mission is refreshed.** Foothold writes its files only while the mission runs, so a server whose mission is paused, loading or stopped is skipped, with no reads at all, on the Master or on a remote node. Each server is still refreshed once on the first cycle after the plugin loads and once every time its status changes: the last state when it pauses or stops, and a fresh one as soon as it runs again. A skipped server is also refreshed once when its daily reset time passes (the `daily_reset_hour` / `daily_reset_schedule` of its block, in its Scheduler time zone), so the day is closed and the new one starts on time even with nobody playing. While it is skipped, its message keeps the time of that last refresh. A server that pauses when empty (the Scheduler's pause-when-empty option) therefore costs nothing while nobody is on it.
- The shortest interval is the freshness limit of the whole file; no server updates faster than it.
- The rotation of `report_layout` compositions and the daily reset follow each server's own rate: a server on 600 s can take up to ten minutes to show a reset.
- An invalid value (`soon`, `0`, a negative number) in a block falls back to `DEFAULT`'s, with a warning once in the bot log.
- It is read when the plugin loads, so reload the plugin (or restart the bot) after changing it.

**Planned.** To cut the I/O further on large clusters, a small optional extension for the nodes is being considered. It would tell the Master when a server's Foothold file has changed, so the Master reads only then instead of on a timer. Since Foothold rewrites that file at most about once a minute, the extension would notify at most once a minute per server; the saving is mostly on servers whose mission is stopped (nothing changes, so nothing is read), and on those running with long intervals it would also bring fresher data. The plugin would stay on the Master and this per-server interval would remain the simple default; the extension would be an alternative the administrator chooses depending on the installation. It is not implemented yet.

---

## Enabling or disabling per instance (`enable_updates`)

Fh_Report works per DCS instance: it only acts on the instances that have a block in `fh_report.yaml` (see [Multi-node](#multi-node-master--agents) for how a block is matched to a server). `enable_updates` lets you pause any of them without deleting its settings.

- `enable_updates: true` (default) — normal operation.
- `enable_updates: false` — that instance's report is paused: nothing is read, posted or edited for it. Its settings stay in the file, so you can turn it back on later. The `/fh_report player` and `podium` commands keep working for it (removing the block would remove them too).

It applies to a server already matched to a block; it does not fix an ambiguous flat block (see [Multi-node](#multi-node-master--agents)).

Changes are picked up when the plugin is reloaded (or the bot restarts).

`disable_updates` (older versions) no longer exists: the installer's migration turns it into `enable_updates` with the opposite value. If you update by copying files without running it, rename it yourself, or that server will report again.

### Duplicate installs

If the same Foothold instance is reachable from more than one `fh_report` installation in the same cluster — for example, one config next to the master and another on an agent box hosting that instance — both installations would try to manage the same Discord message.

The plugin never creates **duplicate messages**: before posting, it checks the channel for an existing Fh_Report message for that campaign and adopts it. But both configs would still keep **updating that same message**, flipping it between their settings. To avoid that, set `enable_updates: false` on every duplicate copy except the one that should be in control.

---

## Daily reset time

The reset time is written as `HH:MM` on a 24-hour clock, with minutes if you want them, and each weekday can have its own:

```yaml
DEFAULT:
  daily_reset_hour: 8:30          # 08:30 (08:30 and 15:30 are valid too)
  daily_reset_schedule:
    sat: 7:00
    sun: 15:30
```

A plain number is still read as an hour (`4` means `4:00`), so a configuration written for the older versions keeps working; the installer rewrites those to `4:00` and touches nothing else. An invalid value (`24:00`, `8:60`, `ocho`) falls back to `0:00` and logs a warning once. The counters are checked every `update_interval`, so a reset shows in the first update after its time.

### Time zone

`daily_reset_hour` and `daily_reset_schedule` are written in the time zone DCSServerBot already knows for the server: the `timezone` of that instance in the **Scheduler** plugin (`config/plugins/scheduler.yaml`). Fh_Report has no time zone setting of its own.

```yaml
# config/plugins/scheduler.yaml
DCS.mi_servidor:
  timezone: Europe/Madrid
```
```yaml
# config/plugins/fh_report.yaml
DEFAULT:
  daily_reset_hour: 6        # 06:00 Madrid time, all year round
```

- With a `timezone` (an IANA name such as `Europe/Madrid`), the hour is the local wall-clock hour and follows summer/winter time by itself. The weekdays of `daily_reset_schedule` are the weekdays in that zone.
- Without one (or without the Scheduler plugin) the hour is **UTC**, as it always was. Note this differs from the Scheduler's own default, which is the machine's local time.
- An unknown zone name falls back to UTC and logs a warning.
- It is per server, since the Scheduler's `timezone` is. Changing it for your restarts moves the daily reset too.

It affects everything that depends on the daily reset: the Daily table, the Podium day labels and the daily `BoB` count. After a change, one daily period is longer or shorter than 24 hours as the counters switch to the new hour (nothing is lost), and the Podium dates are the dates in that zone from then on.

---

## Pilot limits per table

Every table has its own limit, whatever `report_layout` is or rotates through: `max_pilots_R`, `max_pilots_S` and `max_pilots_D` for the Rank, Session and Daily tables, with `max_pilots` as the limit of any table that has none of its own. Nothing is shared or moved between tables, and the Podium has no limit here.

```yaml
DEFAULT:
  max_pilots: 15       # every table lists at most 15 pilots...
  max_pilots_R: 20     # ...except Rank, which lists 20
  max_pilots_D: 10     # ...and Daily, 10
```

- A limit is a whole number of 1 or more; `0` means no limit for that table; anything else is ignored with a warning in the bot log.
- What does not fit is cut with `+ N more pilots`, or listed in extra fields with `show_all_pilots: true`. Discord's own size limits (1024 characters per field, 6000 per embed) still apply when you set none.
- Pilot cards, `BoB` and the penalty lines make each pilot taller, so a low limit helps when several tables are shown.

The shipped config has one live line, `max_pilots: 20` (every table lists 20 pilots), and the three per-table lines as commented examples to uncomment if you want a table to differ. An existing config that listed everyone is not changed by an update: the installer adds `max_pilots: 0  # before: not set (no limit)`, so only new installs start at 20.

Older versions chose the limit by the number of tables (`max_pilots`, `max_pilots_2t`, `max_pilots_3t`). The installer converts them for you, keeping what each table shows today: with a layout of one table, `max_pilots` stays as it is; with two or more it takes the value that `_2t` / `_3t` gave, and a server that changes the layout gets its own explicit lines. The lines it writes carry a comment with the old values (`# before: max_pilots 20, max_pilots_2t 15`), and it prints what it changed. `max_pilots_2t` and `max_pilots_3t` are no longer read, so if you update by copying files without running the installer, set the per-table limits by hand.

---

## Daily Podium

A historical leaderboard, tracked automatically day by day. Every time the daily counters reset (midnight UTC by default, or in the Scheduler's time zone, or on a detected campaign restart), Fh_Report records who held the top spots that day into a small local file (`saves_dir/.fhc/fhr_daily_history.json`) — no database, no manual steps.

### Seeing it in the main embed (`P` combined with other letters)

Add `P` anywhere in `report_layout` alongside `D`/`S`/`R` — everything else works exactly the same, just with the Podium table inserted at that position:

```yaml
report_layout: DPSR
podium_combined_top: 1
podium_combined_min3_latest_day: true
```

```
📅 __Daily Leaderboard · by Today's Points__
🥇 `Pilot1` — Piloto por Instinto (D: 650)
·　🔸 1 Msn · 2 Ach · 2 Air · 1 SAM · 5 Ground

👑 __Daily Podium__
__22/08/2026__
🥇 `Pilot1` — Piloto por Instinto — 1,607 pts
🥈 `Pilot2` — Batman — 1,105 pts
🥉 `Pilot3` — Senior Airman — 480 pts
__21/08/2026__
🥇 `Pilot4` — Piloto por Instinto — 2,725 pts

📊 __Session Leaderboard · by Current Session__
🥇 `Pilot4` — Piloto por Instinto (S: 20,897)
...

🏆 __Pilot Leaderboard · by Rank__
🥇 `Pilot1` — Second Lieutenant (R: 62,339)
...
```

Here `podium_combined_top: 1` means every day normally shows only the champion — but `podium_combined_min3_latest_day: true` forces yesterday specifically to show the top 3, so the most recent day gets extra detail while older days stay compact. Ranks shown are always current (not frozen from that day). A day with a campaign restart shows `(Session End)` next to its date.

### A dedicated Podium-only table (`P` on its own)

Use `report_layout: P` for a standalone table with no pilot leaderboard at all — useful if you want a wider window of history without crowding the main leaderboard, optionally rotating it in alongside other compositions:

```yaml
report_layout: DPSR, P
podium_days: 14
podium_top: 3
```

### Looking further back (`/fh_report player` → `/fh_report podium`)

For anything beyond what fits in the embed, `/fh_report podium` looks up any date range and any position (1st through 50th) on demand:

```
/fh_report podium date_from:2026-08-01 date_to:2026-08-22 top:3
```

Returns an ephemeral report listing whoever held those positions on each day in that range. If you have more than one server configured, add `server:` — see [Multiple servers](#multiple-servers-server--commands_channel_id) above.

### Options reference

| Option | Default | Description |
|---|---|---|
| `podium_days` | `7` | Days shown when `report_layout` is `P` on its own. `0` = since campaign start |
| `podium_top` | `1` | Top N positions shown per day when `report_layout` is `P` on its own (1-50) |
| `podium_combined_days` | `7` | Same as `podium_days`, but when `P` is combined with other letters |
| `podium_combined_top` | `1` | Same as `podium_top`, but when `P` is combined with other letters |
| `podium_combined_min3_latest_day` | `false` | Force at least the top 3 for the most recent day when `P` is combined with other letters, even if `podium_combined_top` is lower |

---

## Session History

The plugin records every session, so the report can show who won the last ones. A session is the life of one Foothold save: it **ends when the map changes** (the save file changes, finished or not) or when the same save is **reset** (its points and kills fall back to zero). When it ends, the season points (`Points` of the campaign save) of **every** pilot are kept in `Saves\.fhc\fhr_session_history.json`, so the result survives Foothold emptying the file. Coming back to a map whose points did not fall is the same session, not a new one: its entry is reopened and updated when it ends again.

Add `H` to `report_layout` to show the finished sessions, newest on top. It looks like the Daily Podium: the most recent session lists its first places with its start and end dates, the older ones one line each with their end date, the map (in capitals) and the champion.

```yaml
report_layout: DPSRH
session_history_count: 3         # sessions listed (0 = every one recorded)
session_history_latest_top: 3    # positions of the most recent one (1-3)
session_history_top: 1           # positions of each older one (1-3)
session_history_min_points: 200  # recorded only if all its pilots add up to at least this many points
```

| Option | Default | Description |
|---|---|---|
| `session_history_count` | `3` | Finished sessions listed by `H` (`0` = every one recorded) |
| `session_history_latest_top` | `3` | Positions shown for the most recent session (1-3) |
| `session_history_top` | `1` | Positions shown for each older session (1-3) |
| `session_history_min_points` | `200` | A session whose pilots add up to fewer season points is not recorded (`0` = record all) |

A session that was already running when Fh_Report first looked has an estimated start date (marked with `~`). Sessions that ended before this was installed are not recorded.

Earlier development builds called the options `campaign_history_*` and the file `fhr_campaign_history.json`: `install.cmd` and `/fh_report upgrade` rename the options in `fh_report.yaml`, and the old file is still read (and the new one written) when the new one does not exist yet, so rename it to `fhr_session_history.json` with the bot stopped, or just delete the old one once the new one is there.

### `/fh_report sessions` — look through the records (admins)

Answers privately, and only to the admins (the `admin` setting, like `/fh_report update`). With no options it lists every recorded session, newest first, the first three places of each. Everything can be filtered, and the answer is paged like `/fh_report podium`.

| Option | What it does |
|---|---|
| `view` | `list` (default), `detail` (the whole table of one session: length, how it ended, every pilot) or `champions` (wins, podiums and best score per pilot) |
| `map` | Only sessions on this map (suggestions come from the recorded ones) |
| `date_from` / `date_to` | Only sessions that **ended** between two dates — `dd-mm-yyyy`, `today`, `yesterday` or `7d` |
| `pilot` | Only the sessions this pilot played (name or UCID). With `champions` it shows that pilot's record: position and points in each session |
| `session` | For `detail`: which session (suggestions list them by map and dates); the latest finished one by default |
| `order` | `newest` (default) or `oldest` first |
| `top` | Positions shown: per session for `list` (default 3), in the table for `detail` and `champions` (default 10) |
| `server` | Which server, when more than one is configured |

### Correcting the history by hand (admins)

Four commands change the records. They answer privately, are for the admins only, and leave an entry in DCSServerBot's audit log. `session_close`, `session_delete` and `session_reopen` ask for a confirmation first (only who asked can press the buttons); `session_edit` applies at once and says what it changed. Every `session` option suggests the recorded sessions.

| Command | What it does |
|---|---|
| `/fh_report session_close` | Ends the running session now (its end is the current time) and starts the next one from now; the session counts start again too. A session closed this way is never reopened by itself, even if the save has not been reset — which is what to use when a reset went unnoticed. If Foothold did **not** reset its save, the new session starts with the points the save already has |
| `/fh_report session_delete session:` | Deletes a **finished** session from the history (the running one must be closed first, or it would be recorded again at the next update) |
| `/fh_report session_reopen session:` | Makes a finished session the running one again, for when it was closed by mistake (a hand edit of the points looked like a reset). It must be the map being played now. The session running in its place is dropped and its table merged in (each pilot keeps the higher score), and from then on it follows the save again |
| `/fh_report session_edit session: map: start: end:` | Corrects the map or the dates (`dd-mm-yyyy`, `today`, `yesterday`, `7d`). A start given by hand is exact, so its `~` goes away. The end can only be set on a finished session |

## Zone ordering by mission waypoint (`sort_zones_by_waypoint`)

By default, zones in each column are sorted by level and slot damage. Turning this on instead orders them by their mission waypoint number — BLUE zones highest-first, RED zones lowest-first — so the columns read like a front-line progression. Zones without a waypoint assigned fall to the end of the active list, same place suspended zones already sit.

```yaml
sort_zones_by_waypoint: true
```

This needs a one-time cache shared with Fh_Control (if installed) and only refreshes automatically when needed (missing cache, or a detected campaign restart) — never on every update, and only while the mission is actually running. Until that cache is available, zones fall back to the normal level-based sort automatically.

---

## Files

| File | Purpose |
|---|---|
| `commands.py` | Main plugin logic |
| `listener.py` | Placeholder event listener (required by DCSSB) |
| `__init__.py` | Plugin registration |
| `version.py` | `PLUGIN_RELEASE` (this plugin's release, `x.y.z`) and `__version__` (DCSServerBot's database-schema version; leave it at `1.0`) |
| `fh_report.yaml` | Configuration template (goes in `config/plugins/`) |
| `migrate_config.py` | Migration script, called automatically by `install.cmd` on updates |
| `install.cmd` | Installation and update script |
| `tests/` | Automated tests (developers only — not needed to run the plugin) |

---

## Versioning (developers)

The release number is `PLUGIN_RELEASE` in `plugins/fh_report/version.py`, and nowhere else: the
footers, `/fh_report upgrade`, `install.cmd` and external tools read it from there. Bump it with
every release, keeping the line exactly as it is (`PLUGIN_RELEASE = "x.y.z"`).

`__version__`, in the same file, is **not** the release. DCSServerBot's core reads it as the
plugin's database-schema version (it expects `major.minor` and logs `migrated to version ...`
whenever it changes), and Fh_Report has no tables, so it stays at `1.0`.

`commands.py` still carries one `FH_REPORT_RELEASE = "x.y.z"` line. It is a bridge for installations older than 14.6.1, whose `/fh_report upgrade` accepts a downloaded release only if it finds that line. The code does not use it and a test keeps it equal to `PLUGIN_RELEASE` (so bump both). **Keep it in every release**: without it an installation older than 14.6.1 refuses to jump straight to the new release. For the same reason a file that did not exist in 14.6.1 is not copied by those older upgrades: every file under `plugins/fh_report/` must be in the list of that version (a test checks it) or be put in place by `migrate_config.py`, which the older upgrade does run from the new release.

---

## Tests (developers)

The `tests/` folder checks parsing, rendering, daily tracking and the slash
commands against small stand-ins for discord.py and DCSServerBot, so no bot,
Discord or database is needed:

```
pip install pytest
python -m pytest tests
```

`tests/golden/` pins the exact embed and daily-tracking output. After an
intentional change to that output, regenerate it with
`FH_UPDATE_GOLDEN=1 python -m pytest tests` and review the diff.

---

## Changelog

See [Releases](https://github.com/pierpaolobirdi/fh_report-dcsserverbot-plugin/releases) for full release notes.
