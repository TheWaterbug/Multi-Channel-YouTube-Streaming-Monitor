# YouTube Live Stream Monitor & Auto-Restart

Automated monitoring and restart system for multiple YouTube live streams fed by IP cameras via ffmpeg on macOS, managed by launchd.

## Overview

Four IP cameras stream continuously to four YouTube channels via ffmpeg pushing RTMP. A per-channel monitor loop checks YouTube's public page every 60 seconds to detect outages, restarts ffmpeg automatically, and sends escalating email alerts if a channel stays down.

## Architecture

```
IP Camera (RTSP)
    └── ffmpeg (LaunchDaemon: StreamToYouTubeN)
            └── RTMP → YouTube ingest
                    └── YouTube broadcast (auto-start)

CheckStreamStatusN (LaunchDaemon, 60s loop)
    ├── curl scrape youtube.com/@handle/live
    ├── offline ≥ 5 min → RestartStream.sh N
    └── offline ≥ 1 hr → send_alert.sh N (escalating)

ResetYouTubeStreamN (LaunchDaemon, 7am + 7pm)
    └── RestartStream.sh N
```

## Why HTML Scraping Instead of the YouTube API

The YouTube Data API `search.list` endpoint costs 100 quota units per call. Checking 4 channels every minute consumes 576,000 units/day against a 10,000/day quota — instantly exhausted.

HTML scraping `youtube.com/@handle/live` and grepping for `isLiveBroadcast` is free, has no quota, and reflects offline status immediately. The API's `search.list` has a ~5-minute indexing lag before showing a stream as offline. Scraping detects it instantly, which allows the monitor to detect outages fast while still waiting 5 minutes before restarting.

## Monitoring Logic

Each `CheckStreamStatusN.sh` loop:

1. Scrapes the channel's `/live` page every 60 seconds
2. On live: resets all counters and clears alert sentinels
3. On offline: increments `OfflineMinutes`; records offline timestamp in `/tmp/stream_monitor/`
4. At 5 consecutive offline minutes: calls `RestartStream.sh`, resets `OfflineMinutes` to 0 (critical — without this reset, the monitor restarts every minute, faster than YouTube can recognize a new stream)
5. Alert emails sent at: 1h, 2h, 3h, 4h offline, then every 24h until resolved

## Restart Flow

`RestartStream.sh <channel>`:

1. `launchctl bootout` the StreamToYouTube daemon
2. Kill the ffmpeg process
3. Sleep 5 seconds
4. Call `youtube_golive.sh <channel>` — creates or reuses a YouTube broadcast via API
5. `launchctl bootstrap` the daemon — ffmpeg reconnects, YouTube auto-starts

## YouTube Live Streaming API Integration

### Why This Is Needed

YouTube has two streaming modes:

- **Stream Now**: Creates a broadcast automatically on first ingest, but if the stream goes offline long enough for the broadcast to end, the next ingest session lands in "Preparing Stream" and never goes live without manual Studio intervention.
- **Scheduled stream with auto-start**: YouTube auto-starts the broadcast when ingest begins. But auto-stop ends the broadcast when ingest stops — the next session needs a new scheduled broadcast.

Neither mode handles repeated stop/start cycles without help. The old solution was browser automation (4 different browsers, one per Google account) to visit the Studio dashboard and trigger the broadcast. This was fragile and tied to saved browser sessions.

### Solution

`youtube_golive.sh <channel>`:

1. Reads the OAuth refresh token for the channel
2. Exchanges it for a short-lived access token
3. Calls `liveStreams.list` to find the `liveStream` resource matching the channel's stream key
4. Calls `liveBroadcasts.list` to check for an existing upcoming broadcast bound to that stream
5. If found: reuses it
6. If not: calls `liveBroadcasts.insert` with `enableAutoStart: true` and `enableAutoStop: true`, then `liveBroadcasts.bind` to attach it to the stream
7. Returns — ffmpeg starts, YouTube auto-starts the broadcast on first ingest

### One-Time OAuth Setup Per Channel

Each channel is a separate Google account. Setup requires:

1. A Google Cloud project with YouTube Data API v3 enabled
2. An OAuth 2.0 Desktop app credential (client ID + secret, shared across all channels)
3. Per-channel: visit an authorization URL, approve access, paste the redirect URL — a refresh token is extracted and stored

Refresh tokens do not expire unless explicitly revoked.

## Credential Management

All credentials are stored in `/usr/local/etc/`, owned root, mode 640 (root:staff):

| File | Contents |
|------|----------|
| `cameras.json` | RTSP credentials and URLs keyed by camera IP |
| `stream_keys.json` | YouTube RTMP stream keys keyed by channel number |
| `youtube_tokens.json` | OAuth refresh tokens keyed by channel number |
| `gmail.conf` | SMTP credentials for alert emails |

Helper scripts:
- `camurl.sh <ip>` — returns `rtsp://user:pass@host/path` for a camera
- `streamkey.sh <channel>` — returns the RTMP stream key for a channel

The `StreamToYouTubeN.sh` scripts reference these helpers; no credentials appear in the scripts themselves.

## Email Alerting

`send_alert.sh <channel> <reason>` sends via Gmail SMTP using `curl --ssl-reqd smtp://smtp.gmail.com:587`.

Alert cadence (resets when stream recovers):

| Time offline | Action |
|---|---|
| 1h | Alert #1 |
| 2h | Alert #2 |
| 3h | Alert #3 |
| 4h | Alert #4 |
| Every 24h after | Alert #5, #6, … |

Subject format: `[stream] Channel N (@handle) offline for X min (alert #N)`

State is tracked in `/tmp/stream_monitor/chN.offline_since` and `chN.alert_count`. These clear automatically when the stream recovers, and reset on reboot (which is acceptable — a fresh outage starts a fresh alert sequence).

## Log Management

Each StreamToYouTubeN daemon writes stdout and stderr to `/Library/Logs/`. ffmpeg's stderr is verbose (per-frame progress lines), so logs grow quickly.

`trim_stream_logs.sh` runs hourly via LaunchDaemon and trims any log exceeding 50 MB to its last 10 MB using an in-place tail+truncate. This preserves the file inode so ffmpeg's open file descriptor remains valid — rotating (moving) the file would cause ffmpeg to keep writing to the renamed file indefinitely.

## LaunchDaemons

| Label | Trigger | Purpose |
|-------|---------|---------|
| `StreamToYouTubeN` | RunAtLoad | ffmpeg loop: RTSP → RTMP |
| `CheckStreamStatusN` | RunAtLoad | 60s monitor loop per channel |
| `ResetYouTubeStreamN` | 7am + 7pm daily | Scheduled hard restart |
| `TrimStreamLogs` | Every 3600s | Log size enforcement |

## Files

```
/usr/local/bin/
  StreamToYouTube{1..4}.sh   # ffmpeg loops
  CheckStreamStatus{1..4}.sh # monitor loops
  RestartStream.sh            # daemon bounce + broadcast setup
  youtube_golive.sh           # YouTube API: create/reuse broadcast
  youtube_auth.sh             # one-time OAuth flow per channel
  send_alert.sh               # email via Gmail SMTP
  camurl.sh                   # rtsp URL helper
  streamkey.sh                # stream key helper
  trim_stream_logs.sh         # log size trimmer
  AmcrestSnapshot.sh          # HTTP snapshot with retry
  WyzeSnapshot.sh             # RTSP snapshot with retry

/usr/local/etc/
  cameras.json                # camera credentials by IP
  stream_keys.json            # stream keys by channel
  youtube_tokens.json         # OAuth refresh tokens by channel
  youtube_api.conf            # OAuth client credentials
  gmail.conf                  # SMTP credentials

/Library/LaunchDaemons/
  StreamToYouTube{1..4}.plist
  CheckStreamStatus{1..4}.plist
  ResetYouTubeStream{1..4}.plist
  TrimStreamLogs.plist

/Library/Logs/
  StreamToYouTube{1..4}Log.log
  StreamToYouTube{1..4}Error.log
  CheckStreamStatus{1..4}log.log
  TrimStreamLogs.log

/tmp/stream_monitor/
  ch{1..4}.offline_since      # unix timestamp of offline start
  ch{1..4}.alert_count        # number of alerts sent this incident

```
