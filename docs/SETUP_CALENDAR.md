# Setting up Google Calendar

Spark reads the calendars you choose, and puts timed tasks in its own calendar named **Spark** (Phase 3, D-097). To do that, it needs a Google sign-in of its own: an OAuth client in a Google Cloud project that you own. It takes about 10 minutes, once.

What goes to Google: only a task's title, date, time, length and repeat. Never its notes, and nothing from your notes, ideas or journal. Only the laptop talks to Google; the phone never does.

## 1. Make the OAuth client

In the Google Cloud Console (console.cloud.google.com):

1. **Create a project** named **Spark** (the project picker at the top → New project), and select it.
2. **Turn on the Calendar API:** APIs & Services → Library → **Google Calendar API** → Enable.
3. **The consent screen:** APIs & Services → OAuth consent screen (in newer consoles, **Google Auth Platform → Get started**).
   - App name **Spark**, and your own email as the support email.
   - Audience: **External**.
   - Contact information: your email. Agree, then Create.
4. **Leave it in Testing.** Publishing to Production would ask for a homepage, a privacy policy and domains, which Spark doesn't need. The cost of Testing: Google ends the sign-in after **7 days**, and Settings asks you to reconnect (one click, see below).
5. **Add yourself as a test user:** Audience → Test users → Add users → the Google account whose calendar Spark should use.
6. **The scope:** Data access → Add or remove scopes → `https://www.googleapis.com/auth/calendar` → Update → Save.
7. **The client:** Clients → Create client (or Credentials → Create credentials → OAuth client ID).
   - Application type: **Desktop app**. Name: **Spark laptop**. Create.
   - Copy the **Client ID** and **Client secret**. No redirect address is needed: a Desktop app client accepts Spark's loopback address (`http://127.0.0.1:8000/api/calendar/callback`) by itself.

## 2. Give them to Spark

Add two lines to `.env` at the repo root, and restart Spark (`just dev` or `just serve`):

```
GOOGLE_CLIENT_ID=….apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=…
```

`.env` is never committed. Don't paste these anywhere else.

## 3. Connect

On the **laptop**, open Spark in its browser (`http://127.0.0.1:8000`, or the dev server), then **Settings → Calendar → Connect Google Calendar**.

- Google asks you to sign in, then warns that it **hasn't verified this app**. That's expected for your own app in Testing: **Continue**.
- Leave the calendar box ticked and allow. Google sends you back to Settings, which says "Google Calendar is connected".
- Spark lists your calendars. Switch on the ones to read. It also makes (or finds) a calendar named **Spark**; that's where your timed tasks will go.

Connect only works in the laptop's own browser, because Google sends you back to `127.0.0.1`. On the phone, Settings shows the state and says so.

## 4. What Spark reads

- The laptop's worker (`just serve` or `just dev` runs it) reads the calendars you switched on **every 10 minutes**, from 7 days back to 8 weeks ahead. **Sync calendar now** in Settings reads them at once, and so does switching a calendar on.
- The day's events show on **Today**, among your tasks, read only. All-day events are one line at the top. The phone keeps what it last had, so they show offline too.
- In **Settings → Goals → Free time for goals**, set when goals can have time (weekdays and weekends). Spark then counts this week's free time for goals as that window minus your busy events, instead of the hours you typed. Events marked "free" in Google don't count.

## 5. What Spark writes

- A task with a day **and a time** becomes an event in the **Spark** calendar at the next sync (every 10 minutes, or **Sync calendar now**). Set the time in Capture → Task, or tap a task on Today. Without a length, the event is 30 minutes.
- **Only its title, day, time, length and repeat go to Google**, never its notes or its goal.
- Change it in Google and the task follows: its title, day, time, length, and for a repeating task the whole series ("All events"). If both sides changed, the later change stands.
- **Delete it in Google** and the task loses its time, but it stays in Spark.
- **"This event" only:** one occurrence of a repeating task moved, lengthened or deleted in Google changes that one day in Spark too, and the other way round. Changing "All events" to another time clears the one-day changes, as Google does.
- Finish, pause or delete the task, or take its time away, and the event still to come goes from Google. What's past stays.
- An event you add to the Spark calendar yourself is just an event: it shows on Today like the others.
- **Settings → Calendar → Send timed tasks to Google Calendar:** switching it off takes the events still to come out of Google; the tasks keep their times.

## Every week: Reconnect

In Testing, Google ends the sign-in after 7 days. Spark then stops syncing the calendar (nothing else) and Settings says **"Google needs you to reconnect"**. On the laptop, press **Reconnect** and allow again. Nothing is lost.

## Disconnect

Settings → Calendar → **Disconnect** tells Google to forget Spark's sign-in and deletes it on the laptop. The events already in the Spark calendar stay there (switch off **Send timed tasks** first to take them out). If the laptop is offline at the time, Spark forgets it anyway; you can also remove **Spark** at myaccount.google.com → Security → Third-party apps.

## Where the sign-in is kept

In the laptop's database, in its own table (`google_auth`). It's never synced to the phone, never in the export, and the nightly backup leaves it out (D-108). A database restored from a backup asks you to Connect again.

## When something's off

| Settings says | What to do |
| --- | --- |
| "Add your Google client to the laptop's .env first" | Step 2, then restart Spark. |
| "Connect from Spark in the laptop's browser" | You're on the phone, or on the laptop through its Tailscale address: open `http://127.0.0.1:8000` on the laptop. |
| "Spark needs the calendar box ticked on Google's page" | Connect again and leave the calendar permission ticked. |
| "Google needs you to reconnect" | The weekly Testing expiry, or the access was removed in your Google account: Reconnect. |
| "Can't reach Google · will retry" | The laptop is offline or Google is busy; it tries again by itself. |
| "Not synced yet" | Switch a calendar on (or press **Sync calendar now**); the worker must be running. |
| Google says "Access blocked: Spark has not completed the Google verification process" | Your account isn't a test user (step 5). |
