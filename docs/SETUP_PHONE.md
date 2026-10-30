# Phone setup

How the Android phone reaches Spark on the laptop, and the offline checklist that proves it works (P1-19, D-057).

The laptop is the server. The phone talks to it over **Tailscale**, a private network between your own devices, so nothing is exposed to the internet. The phone keeps working offline and syncs when it can reach the laptop.

| | |
| --- | --- |
| App address | **https://spark.tail0f1784.ts.net** (tailnet only) |
| Laptop | `spark`, Tailscale key expiry disabled |
| Phone | `oneplus-nord-4` |

## 1. Tailscale (done 2026-10-23)

- Laptop: `winget install --id Tailscale.Tailscale -e`, signed in.
- Phone: Tailscale from the Play Store, same account, VPN allowed.
- Admin console (https://login.tailscale.com/admin): **DNS → HTTPS Certificates** on, MagicDNS on, the laptop renamed `spark` with **key expiry disabled**.

## 2. Serve the app from the laptop

```powershell
just db       # Postgres
just serve    # builds the app, then serves it and the API on 127.0.0.1:8000, with the job worker
```

`just serve` replaces `just dev` for everyday use: no hot reload, the built app plus the API and the nightly export (D-056), and from Phase 2 the job worker beside it (D-064). Ctrl+C stops both. It uses port 8000, so stop it before running `just dev`.

Tailscale publishes port 8000 on the tailnet over HTTPS. This was run once and survives restarts:

```powershell
tailscale serve --bg 8000      # https://spark.tail0f1784.ts.net → http://127.0.0.1:8000
tailscale serve status         # check
tailscale serve --https=443 off   # undo
```

Never use `tailscale funnel`: that would put Spark on the public internet.

The phone can only sync while the laptop is on, awake, and running `just serve`. Everything else works offline.

## 3. Install on the phone

1. Make sure Tailscale is connected on the phone (the key icon in the status bar).
2. In **Chrome**, open **https://spark.tail0f1784.ts.net**.
3. Sign in: the pill says "Sign in to sync". Enter `SPARK_API_TOKEN` from the laptop's `.env`. It's long, so it's easiest to copy it across rather than type it, e.g. with Tailscale's **Send file** (Taildrop), then delete the file on both devices. You stay signed in for 400 days (D-039).
4. Chrome menu (⋮) → **Add to Home screen** → **Install**. Open Spark from the home screen from now on: it opens full screen, without Chrome's address bar.
5. **Settings → This device** should say "Kept safe on this device" (persistent storage, so Android won't clear unsynced logs when space runs low). If it says "May be cleared if space runs low", open the app a few more times from the home screen; Chrome grants it to installed apps it sees used.

## 4. Offline checklist

Run it once, top to bottom. Claude checks the laptop side of each step from the database. Steps marked 📱 are on the phone, 💻 on the laptop.

**Before you start:** on the phone, Track → Add the starter check-in (if you haven't), plus a daily tracker called **Test** in a new area also called **Test**, with one **choice** metric (choices **A** and **B**). The Test area is archived at the end.

### A. Offline start and logging
1. 📱 Open Spark once online; wait for "Synced".
2. 📱 Turn on **airplane mode** (Tailscale drops with it). Close Spark fully (swipe it away), then open it from the home screen. It should open normally, with the pill reading "Laptop offline · capture still works".
3. 📱 Make **ten entries**: the check-in's Energy, Mood and One line (3), **A** on the Test metric (1), four quick logs in the dock (4), and two tasks from the "+" sheet (2). Each metric holds one value a day, so changing it again edits the same entry. The pill counts what's waiting to sync.
4. 📱 Turn airplane mode off. Within about a minute the pill says "Synced".
5. 💻 Claude checks that each of the ten arrived **exactly once**.

### B. Conflict (same tracker renamed on both devices)
1. 📱 Airplane mode on. Rename the Test tracker to **Test phone**.
2. 💻 In a laptop browser at https://spark.tail0f1784.ts.net (sign in the same way), rename the same tracker to **Test laptop**. Do this *after* step 1, so the laptop's edit is newer.
3. 📱 Airplane mode off; wait for "Synced".
4. Expected: both devices show **Test laptop** (the newer edit wins), and the laptop logged the phone's version in `sync_conflicts`. Nothing is lost silently.

### C. Tombstone (a delete made offline)
1. 📱 Online: check that the Test metric still shows **A** from step A, and the pill says "Synced".
2. 📱 Airplane mode on. Tap **A** again to clear it.
3. 📱 Airplane mode off; wait for "Synced".
4. Expected: the log is gone on the phone and on the laptop, where it's kept as a tombstone (`deleted_at` set), not erased.

### D. Share to Spark, offline
1. 📱 Airplane mode on.
2. 📱 In **YouTube**, Share a video → **Spark**. The capture sheet opens as a Link, "Shared from YouTube". Save.
3. 📱 In **Chrome**, open any page you've cached and Share → **Spark**. Save.
4. 📱 Open the capture sheet and type a few words with the keyboard up: the Save row should stay visible above the keyboard.
5. 📱 Airplane mode off; wait for "Synced".
6. Expected: both links reach the laptop once each, as unprocessed `source` nodes (`kind: video` for YouTube).

### E. Feel
1. 📱 Scroll Today and Track quickly: the papyrus texture shouldn't stutter (D-046).
2. 📱 Switch the phone to dark mode and back: Spark follows.

### Finish
- 📱 Archive the **Test** area (Track → Test → Archive). Its history is kept; it just leaves Today.
- Tell Claude which steps passed and anything that looked wrong.

## 5. Phase 2 checklist (P2-25)

The new captures and AI actions, offline and with the laptop's AI off. Run `just serve` with Ollama running (since D-090 the default model is `gemma4:e4b`). Claude checks the laptop side of each step from the database. Test items are deleted at the end, so nothing stays in your brain or journal.

**Before you start:** have a small PDF on the phone (any paper or receipt), and one idea in the brain with a dashed suggested link (Brain shows them at 12 o'clock); if there's none, Claude points you to one.

### F. PDF share, offline
1. 📱 Airplane mode on. In the Files app (or Chrome's downloads), share the PDF → **Spark**. The capture sheet opens with the PDF type, "{n} pages · {size}" and "Also save the PDF".
2. 📱 Add the note **"P2-25 test"** and save. The toast says "Saved on this phone · 1 waiting to sync".
3. 📱 Airplane mode off. The pill reaches "Synced"; the AI queue (Settings) shows "Reading a capture", then the PDF's summary appears on its note page.
4. 💻 Claude checks the PDF arrived once, its file is stored, and it was chunked.

### G. Distill, queued offline
1. 📱 Journal → **Write** a short test entry starting **"P2-25 test:"**, with something worth keeping (e.g. "realised I play better after a slow eyes-closed run").
2. 📱 Airplane mode on. Tap **Distill**. It says "Distill when the laptop's back".
3. 📱 Airplane mode off. Within about a minute (plus ~20 s of model time), the entry shows "{n} things worth keeping". Open them, **Keep** one, **Drop** one, then **Undo** the drop.
4. 💻 Claude checks one `distill_requested` event, the proposals, and the kept one as a note.

### H. Keep and dismiss, offline
1. 📱 Airplane mode on. In Brain, **keep** one suggested link and **dismiss** another (or, on Research, Keep a paper). Undo the dismiss, then dismiss again.
2. 📱 Airplane mode off; wait for "Synced".
3. 💻 Claude checks the edges' statuses arrived once, and Settings → Suggestion quality counts them.

### I. Quick log, offline
1. 📱 Airplane mode on. In Today's dock, type **"Played guitar for 20 minutes"** (or a tracker you have) and send.
2. 📱 Airplane mode off. A card "Guitar · 20 min?" appears on Today after ~10–20 s. Tap **Not quite** (so nothing is logged).
3. 💻 Claude checks the proposed log was written and then dismissed.

### J. The laptop's AI off
1. 💻 Quit Ollama (tray icon → Quit), with `just serve` still running.
2. 📱 Within a minute the pill says **"Synced · AI paused"**; Think with me and Describe new trackers say "AI is off on the laptop"; capture and logging still work.
3. 💻 Start Ollama again; the pill returns to "Synced".

### Finish (Phase 2)
- 📱 Delete the test PDF, the "P2-25 test:" entry and anything kept from it (⋯ → Delete; Undo isn't needed).
- Tell Claude which steps passed and anything that looked wrong.
