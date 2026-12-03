# Voice entry through the intercom, audio pipeline, navigation and position source

> **Status:** idea paper, **proposed only**. Nothing here is a decision; open choices are listed in section F and would become PROVISIONAL decisions after the user answers. No defs, app or firmware change is made by this paper.
> Date: 2026-12-02. Scope: D-121 item 5 (phone is the audio gateway), D-047, D-073, D-076, D-124, D-129 (P1 alerts spoken through the intercom), invariants 3, 4, 7.
> Marking: **[V]** verified from a primary source fetched in this run (see section G), **[K]** from general Android knowledge, not re-verified in this run, **[U]** unverified or contradictory, must be tested on the device or checked with the vendor.

## 0. Current state of the code (vehicle-mobile, read 2026-12-02)

- `AndroidManifest.xml` already declares `android.intent.action.VOICE_COMMAND` (+ `DEFAULT`) on `MainActivity`; `lib/services/voice/voice_triggers.dart` turns it (and the BLE `riderInput` push-to-talk of D-121 item 5) into `VoiceTrigger.startListening` through `VoiceTriggerBus`.
- `lib/services/voice/intercom_audio.dart` is a platform channel (`vehicle_mobile/intercom_audio`) that routes audio to the HFP headset (API 31+: `setCommunicationDevice` with `MODE_IN_COMMUNICATION`; older: SCO).
- `pubspec.yaml` has `speech_to_text ^7.5.0` and `flutter_tts ^4.2.5`. `critical_announcer.dart` speaks P1 template alerts (D-121 item 7, D-129).
- Missing for the user's goal: nothing selects this app as the assistant (an Activity with only `VOICE_COMMAND` is a weak claim, see A.1), no foreground service with a MediaSession, no noise/endpointing stage, no navigation, no phone-GPS service (`ACCESS_FINE_LOCATION` is declared for BLE scanning only).

## A. Android voice entry

### A.1 How a headset/intercom button reaches an app

There are three distinct paths, and which one the user's intercom uses is **not known yet** (test T1 below decides).

| Path | What the headset sends | What Android does | Who can handle it |
|---|---|---|---|
| P-HFP | HFP `AT+BVRA=1` ("voice recognition activation") over the RFCOMM control channel; phone answers OK and opens a SCO link [V: Google describes BVRA as the command that starts the assistant session on a paired phone and that the headset sends `AT+BVRA=1`] | The Bluetooth stack (headset client service) turns it into a voice-command broadcast/intent and the system launches the **voice command / assistant** handler [K: the exact internal intent (`ACTION_VOICE_COMMAND`, or the assistant's own entry) is AOSP-version dependent] | The default digital assistant (role holder) and, [K] on some versions, any Activity registered for `android.intent.action.VOICE_COMMAND` |
| P-MEDIA | AVRCP/HID media keys (play/pause, next, `KEYCODE_HEADSETHOOK`); a long press on a single-button headset is often a long `HEADSETHOOK` or `KEYCODE_VOICE_ASSIST` [K] | `MediaSession` dispatch: the key goes to the most recently active media session, else to a registered media-button receiver [K] | Any app with an active `MediaSession` (foreground service) |
| P-ASSIST | Not Bluetooth specific: hardware assist key or long press of the power/home button | `ACTION_ASSIST` to the default assistant (`VoiceInteractionService`) | Only the assistant role holder |

Intent constants: `ACTION_VOICE_COMMAND` "Start Voice Command", `ACTION_ASSIST` "Perform assist action", `ACTION_WEB_SEARCH` "Perform a web search" [V: Android `Intent` reference]. `ACTION_WEB_SEARCH` is only a search query intent, irrelevant for our trigger.

What an app can register:

| Mechanism | Needs user settings? | Reliability for our goal |
|---|---|---|
| Activity with `VOICE_COMMAND` filter (exists today) | Often a chooser the first time, or none if the system sends the assist intent elsewhere [K] | Low to medium: works only if the handset's Bluetooth path really emits `VOICE_COMMAND` instead of Gemini's assistant call |
| `VoiceInteractionService` + `VoiceInteractionSessionService` + `RecognitionService` metadata, then the user sets the app as **default digital assistant** | Yes: one user action. `RoleManager.ROLE_ASSISTANT` exists since API 29 and a role is granted with user consent through `createRequestRoleIntent`; role availability must be checked with `isRoleAvailable` [V: RoleManager reference]. Whether OEM ROMs expose a role dialog for the assistant is [U] | High: this is the same entry Gemini uses, so both P-HFP and P-ASSIST arrive here |
| Foreground service + active `MediaSession` + `MediaButtonReceiver` | Needs `RECORD_AUDIO`, notification permission, foreground-service type `microphone` (API 34 rule) [K] | Medium: catches P-MEDIA only if our session is the "last active" one; Android decides, and Spotify/YouTube compete |
| Accessibility service | Yes, heavy; Play policy review | Not recommended |

Needs user-granted settings versus code: the assistant selection, the runtime microphone/Bluetooth/notification permissions and the battery exemption are always user actions; everything else is code.

### A.2 Redmi / Xiaomi (MIUI / HyperOS): changing the default assistant

What is **verified** in this run:

- Xiaomi's FAQ page for switching between Gemini and Google Assistant exists (title only; the page itself returned HTTP 403 to our fetch, so its steps are only known from the search snippet): Settings > Google > All services > Search, Assistant & Voice > Google Assistant > "Digital assistants from Google" [V that the FAQ and the snippet exist; steps **[U]** until seen on the device]. This only switches **between Google's two assistants**; it does not install a third-party assistant.
- A reseller guide names Settings > Apps > Default apps > Digital assistant app, and a "Button shortcuts" entry under Additional settings for the side-button long press [U: third-party source, menu names not confirmed on HyperOS].
- A Chinese article (Aug 2026) reports that on Xiaomi a non-default assistant setting can revert to the built-in assistant after a reboot because the voice-service configuration is incomplete, with an adb-based fix [U: the commands were truncated and not read].

What is **not verified** and must not be quoted as fact: a hidden "Assist & voice input" menu name on Redmi, any HyperOS-specific "headset button action" setting, and the exact adb commands below.

Generic Android mechanism (AOSP, [K], to be confirmed by reading the device **read-only** with the user's own adb, which this run did not do): the default assistant is stored in `Settings.Secure` keys `assistant` and `voice_interaction_service` (and `voice_recognition_service` for the recogniser), each a `package/Class` component name. A proposed manual test sequence for the user (not executed here):

```
# read only, to learn what is set today
adb shell settings get secure assistant
adb shell settings get secure voice_interaction_service
adb shell settings get secure voice_recognition_service
# after our app ships a VoiceInteractionService (component names are placeholders until it exists):
#   adb shell settings put secure assistant <our.package>/<our.VoiceInteractionService>
#   adb shell settings put secure voice_interaction_service <our.package>/<our.VoiceInteractionService>
# Writing these secure keys needs WRITE_SECURE_SETTINGS (granted once via adb: pm grant <pkg> android.permission.WRITE_SECURE_SETTINGS) [K];
# on HyperOS an extra "USB debugging (security settings)" developer toggle may be required [U].
```

Recommendation: use the normal UI (default-assistant picker or the `ROLE_ASSISTANT` request intent) first; use adb `put` only as a diagnostic, because a wrong component name can leave the phone without a working assistant (revert with the saved `get` values).

Background-restriction checklist for Xiaomi (the vendor-specific names are [U], the need is [K] and well known): allow **Autostart** for the app, set battery saver to **No restrictions**, lock the app in recents, allow **Display pop-up windows while running in the background** and **Show on lock screen** (needed when an Activity must start from a button press while the screen is off), allow notifications, and exclude from RAM cleaners. Include a one-screen checklist with deep links (`Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`, `ACTION_APPLICATION_DETAILS_SETTINGS`) in the app; do not rely on Xiaomi-specific intents.

### A.3 Flutter implementation plan (design only)

1. **Native Kotlin module `voice_entry`** in `vehicle-mobile/android` (platform channel `vehicle_mobile/voice_entry`, existing `IntercomAudio` stays):
   - `RiderVoiceInteractionService` (`BIND_VOICE_INTERACTION`) + `RiderVoiceSessionService` + a no-op `RiderRecognitionService` (required by the metadata XML) so the app qualifies as an assistant; its session immediately starts `MainActivity` with `startListening` (reusing `VoiceTriggerBus`).
   - `VoiceForegroundService` (type `microphone|connectedDevice`, started while a ride session or "voice standby" is on) holding a `MediaSession` with a `MediaSession.Callback.onMediaButtonEvent` that maps `HEADSETHOOK` long press / `KEYCODE_VOICE_ASSIST` to `startListening`, short press to repeat last answer (matches `stopAfterTap` semantics).
   - Wake/lock: `FLAG_SHOW_WHEN_LOCKED` / `setShowWhenLocked(true)` and `setTurnScreenOn(true)` on `MainActivity` only for a voice trigger; a short `PARTIAL_WAKE_LOCK` while recording; no full wake lock.
2. **Manifest**: keep the `VOICE_COMMAND` filter, add `ASSIST` (+ `DEFAULT`), the service declarations with `android:permission="android.permission.BIND_VOICE_INTERACTION"`, `FOREGROUND_SERVICE_MICROPHONE`, `FOREGROUND_SERVICE_CONNECTED_DEVICE`, `MODIFY_AUDIO_SETTINGS` (exists), `RECORD_AUDIO` (exists).
3. **Screen off / lock screen**: on a trigger with the screen off, STT in a foreground service keeps working with the mic; showing the UI needs the show-when-locked flags; keep the whole loop usable without looking: audio earcon on listening start, TTS answer, no screen interaction (matches D-129 audio-first alerts).
4. **Settings screen** in the Flutter app: "Make Ride Assistant my voice assistant" button (role request), a checklist (battery, autostart, lock-screen), and a **diagnostic page that logs which entry fired** (VOICE_COMMAND, ASSIST, media key, BLE push-to-talk) with timestamps. This is test T1.
5. **Fallback if the intercom sends only a media key** (or only Gemini's path):
   - F1: the foreground service + `MediaSession` (above); long press of the intercom button is read as `HEADSETHOOK` long press. Works only while our session is the active media-button target; mitigation: keep our session `setActive(true)` and play a silent looped audio track [K, known hack, battery cost].
   - F2: the existing **BLE handlebar push-to-talk** (`riderInput`, D-047, D-121): always works, independent of the intercom and of Android policy. This is the guaranteed path; the intercom button is a convenience.
   - F3: if Gemini keeps winning, accept it as a second app: a Gemini voice-command "open Ride Assistant" is a user-side Google feature, not ours (not designed here).

## B. Audio quality with a weak intercom microphone

### B.1 What the link gives us

- HFP narrowband (CVSD) is 8 kHz mono; wideband (mSBC, HFP 1.6) is 16 kHz [K]. Whether the user's intercom negotiates mSBC is unknown: **measure** (T2). Bluetooth LE Audio/LC3 headsets are [K] not common in motorcycle intercoms.
- While SCO is open, the intercom's group talk pauses like a call (D-121 item 5), and media (A2DP) quality drops to the SCO codec. Open SCO late, close right after TTS.
- Android shows "Bluetooth SCO" capture only after `setCommunicationDevice` / SCO start; the STT engine must be fed from that route (the `speech_to_text` plugin uses the system recogniser, which takes the default input; test that it really uses the SCO mic, T3).

### B.2 Stage pipeline and latency budget

```
intercom mic -> HFP/SCO (8/16 kHz) -> [1 capture + route] -> [2 AGC/gain] -> [3 noise suppression]
 -> [4 VAD + endpointing] -> [5 streaming ASR (tr-TR, biased)] -> [6 command matcher / confirm]
 -> POST /chat (D-121) or local fixed command -> [7 TTS] -> SCO -> intercom speaker
```

| Stage | Options (cost, risk) | Notes |
|---|---|---|
| 1 Capture | `AudioRecord` source `VOICE_COMMUNICATION` at the SCO rate; route via `setCommunicationDevice` | Needed if we run our own ASR; the platform `SpeechRecognizer` records by itself and gives no raw audio |
| 2 AGC | Android `AutomaticGainControl` effect or WebRTC APM AGC | A weak mic needs digital gain; clipping from wind gusts must be limited |
| 3 Noise suppression | Android `NoiseSuppressor` (device dependent [K]); RNNoise (BSD-3, tiny, 48 kHz native, resample 8/16 -> 48 needed) ; DeepFilterNet (MIT/Apache dual, heavier, better on non-stationary noise); WebRTC APM NS (BSD) | All [K], none verified here. The intercom usually already runs its own DSP, so measure before adding stages: extra processing can hurt ASR |
| 4 VAD/endpointing | WebRTC VAD (mostly speech/non-speech, weak in wind), Silero VAD (MIT, ONNX), or the ASR's own endpointing | Use a short fixed command window (see below): push-to-talk release is an explicit endpoint, which removes most endpointing risk |
| 5 ASR | (a) Android `SpeechRecognizer`, on-device recogniser via `createOnDeviceSpeechRecognizer` and `isOnDeviceRecognitionAvailable`, both API 31; language availability via `RecognitionSupport` and `triggerModelDownload` [V: SpeechRecognizer/RecognitionSupport reference]; **whether tr-TR is installed on the Redmi is [U]** (T4); no phrase biasing control beyond `EXTRA_BIASING_STRINGS` on newer APIs [K, U]. (b) Vosk `vosk-model-small-tr-0.3`, about 35 MB, Apache-2.0, "wideband" model [V: Vosk model list], WER listed TBD, known weak (a third party reports 34 % WER on its own set [U: vendor benchmark]), but supports grammar (closed vocabulary) which fits fixed commands. (c) sherpa-onnx with a community Turkish streaming Zipformer, int8 (e.g. 4.5 M-param "seda-v0.2-tiny" about 7 MB, author-reported 0.77x real time on a low-end phone in a browser and 11.2 % WER on FLEURS-TR; 23.6 M-param "turkish-stt-zipformer" about 27 MB) [V that these model cards exist; all accuracy numbers are the authors' own, **[U]**; licence depends on training data, check before use]. (d) Whisper tiny/small via whisper.cpp or faster-whisper on the Pi: better accuracy, non-streaming, 1-3 s on a Pi 5 for a short clip [K, U]; adds a network hop phone -> Pi and breaks "phone only" when the Pi is off | Strategy: **closed-vocabulary first** (fixed commands: Vosk grammar or sherpa keyword/hotword biasing), open question to `/chat` only after a successful transcript. Whisper on the Pi is the accuracy fallback when the host is reachable |
| 6 Matching + confirmation | Fuzzy match to the command catalog (edit distance on a normalised Turkish form), confidence threshold | Ambiguous or low confidence: read back "Did you mean X?" and wait for "yes/no" (two fixed words, easy for any ASR); never act on a destructive or state-changing command without confirmation; read-only questions need none (the assistant is read-only, invariant 1) |
| 7 TTS | Android system TTS (`flutter_tts`, already used) with an installed tr-TR voice; Piper (MIT, VITS ONNX, good Turkish voice availability is [U]) as an on-device alternative via sherpa-onnx | Keep P1 alerts as short pre-templated phrases; consider caching pre-rendered audio for the fixed alert set (zero synthesis latency) |

Wind: put the intercom mic in the wind shadow (hardware), rely on its own wind filter; in software use a high-pass (about 100-150 Hz) before NS and a clipping limiter. Wind noise at highway speed is the likely dominant failure; measure SNR vs speed (T5) before choosing DeepFilterNet. A speed-aware policy is useful: above a speed threshold, restrict to the fixed command set plus mandatory confirmation, and prefer the BLE button over open dictation.

Barge-in: while TTS plays through the same SCO link, capture is the intercom mic and the speaker is the intercom ear, so there is **no acoustic echo to the mic** in a helmet in practice, but the recogniser may hear residual leakage. Design: stop TTS on any new trigger press (button = barge-in, simple and robust); software barge-in by voice is **not** recommended (false triggers in wind).

### B.3 Latency targets (end of speech to first audible answer)

| Stage | Target | Stretch | Note |
|---|---|---|---|
| Trigger to listening earcon | 300 ms | 150 ms | includes SCO open (SCO open can take 300-800 ms [K, U], measure; keep SCO open during a ride "voice standby" if battery allows) |
| Endpoint after end of speech | 400 ms | 250 ms | with button release it is about 0 |
| ASR final (command) | 400 ms | 200 ms | on-device streaming; Whisper on the Pi 1500 ms budget |
| Command match + local answer | 50 ms | 20 ms | fixed commands, no LLM |
| `/chat` round trip incl. LLM verbalisation | 2.5 s | 1.5 s | D-121 local llama.cpp on the Pi, measured separately |
| TTS first audio | 300 ms | 150 ms | system TTS; cached audio for alerts |
| Total, fixed command | 1.5 s | 0.8 s | |
| Total, `/chat` question | 4 s | 2.5 s | acceptable only for non-urgent questions |
| P1 alert (D-129) trigger to first spoken word | 1.0 s from alert event at the phone | 0.6 s | no LLM, no ASR in this path; SCO already open or opened on event |

Safety framing: none of this is on the safety path (invariants 3, 4); it is informational. Voice must never be the only channel for a P0 event.

### B.4 What can be measured at the desk now (no bike)

| Test | Needs | Measure |
|---|---|---|
| T1 Entry diagnostic | the phone + intercom + the diagnostic page (A.3 item 4) | which intent/key fires on short/long press, with and without Gemini default; screen on/off |
| T2 Codec/sample rate | phone + intercom, `adb shell dumpsys bluetooth_manager` or `AudioRecord` logging (user runs adb on their own phone) | CVSD vs mSBC, actual sample rate |
| T3 Route check | app | does `SpeechRecognizer` really hear the SCO mic (record the same sentence from phone mic vs intercom mic, compare transcripts) |
| T4 ASR bench | recorded corpus: the 30 fixed commands x 5 repetitions, spoken through the intercom at 3 noise levels (silence, speaker playing wind/engine noise at 60/75/85 dB SPL from a laptop) | command accuracy, WER, real-time factor per engine (Android on-device, Vosk, sherpa-onnx, Whisper on the Pi) on the Redmi |
| T5 Noise stage A/B | same recordings | accuracy with/without RNNoise, DeepFilterNet, high-pass; CPU % and battery cost |
| T6 Latency | timestamps in the app log | table B.3 per stage |
| T7 TTS | app | first-audio latency, voice naturalness for the 10 P1 phrases, intelligibility at 75-85 dB ambient |

Needs the bike: wind/engine noise validation, helmet fit and mic position, SCO behaviour over a 1-hour ride, speed-dependent accuracy.

## C. Navigation

### C.1 Options evaluated

| Option | What it is | Facts [V unless marked] |
|---|---|---|
| C1 Google Navigation SDK for Android/iOS via `google_navigation_flutter` | Google's turn-by-turn UI and engine embedded in our app | SDK supports driving, walking, cycling and "two-wheel vehicles" (page does not say "motorcycle" explicitly). The Flutter plugin is **Beta 0.13.0**, Apache-2.0, route tokens support only driving and two-wheeler, needs Flutter 3.44+, Kotlin 2.3+, AGP 9+, JDK 17, minSdk 24, a Google Cloud API key, and the app must request location permission itself. Mobility Services developers must contact Sales first (the page does not define who is "Mobility Services"; a personal rider app is probably not, **[U]**). On Android the `startGuidance()` call starts a foreground service with turn notifications, so background navigation is supported; `taskRemovedBehavior` decides whether it continues after the app is swiped away. Android 14 needs background location ("Allow all the time") for best accuracy. Navigation SDK for Android cannot be used together with the Maps SDK in one app. Voice guidance volume/mode is configurable (release notes: `AudioGuidanceSettings`, with Bluetooth audio setting) [V via search summary; exact API and whether it targets an HFP headset **[U]**, T8]. Pricing: one SKU "Navigation Request", 1,000 billable events/month free, then USD 25 per 1,000 up to 100k; the definition of "billable event" was not on the page **[U]** |
| C2 Google Maps app by intent/URL | Our app only hands the destination to the Google Maps app | `google.navigation:q=...&mode=l` where `mode` `l` = two-wheeler, `d` driving, `b` cycling, `w` walking, `avoid=t,h,f` [V: Android Maps intents page, which says two-wheeler routes include narrow roads and trails unavailable to cars; the example is in India, so **motorcycle-specific routing quality in Turkey is [U]**, test it]. Free, no key, no SDK terms for us. Google Maps keeps running in the background and speaks through whatever audio route is active (own audio settings, [K]). We cannot read its position, route or state |
| C3 Routes API + own rendering | Google Routes API for route geometry, our own UI/voice | Server API (pricing per request, Maps terms on caching/derivative content apply [K, U]); we write the turn-by-turn logic, voice, re-routing: large effort; Google content must be shown on a Google map under the terms [K, U] |
| C4 Mapbox Navigation SDK | Commercial SDK, OSM-based | Pricing models: metered trips (default for new accounts, for fewer than 50 trips/month users) or unlimited trips (more than 200 trips/month); trip = active guidance or free drive; MAU-based fee plus free tier [V: Mapbox docs via search; prices and motorcycle profile **[U]**]. Flutter support is third-party [K, U]. Position can be supplied by us (custom location provider) [K, U] |
| C5 HERE / TomTom SDKs | Commercial; both have motorcycle/two-wheeler support in some products [K, U] | Not researched in depth; same cost/lock-in profile as C1/C4 |
| C6 OsmAnd / Organic Maps (apps) | Open-source apps with offline maps; OsmAnd has its own intents and a motorcycle-capable profile [K, U] | Same "hand over" pattern as C2 with offline capability and no Google dependency; integration surface is smaller and less documented [U] |
| C7 Open stack in our app (MapLibre + OSM tiles + Valhalla/OSRM/GraphHopper on our server) | Fully ours | Position stays on our servers (matches D-076/D-081 item 4); needs hosted tiles and routing; motorcycle profile exists in GraphHopper/Valhalla [K, U]; large effort, best long-term fit for privacy and the commercial phase |

### C.2 Google terms that matter (what is verified)

- Attribution must not be removed; use the official Google Maps logo (16-19 dp) or the exact text "Google Maps" in Roboto 12-16 sp; keep attribution near the content [V: Navigation SDK policies page].
- Road names and speed limits returned during a session may not be captured or persisted for use outside the user session (counts as scraping) [V].
- UI must not compromise driver safety: no distracting animations during guidance, no overlays without explicit driver action, no overlays hiding the driver position or key navigation info [V]. So our own widgets over the Google map during guidance are restricted.
- Heavy/large vehicle navigation needs Google's written consent (not relevant to a motorcycle) [V].
- The policies page does **not** state rules on combining the SDK with our own sensors or location [V that it is silent]. Whether the SDK can take an external location source (our GNSS) is **[U]**: the Android SDK exposes `RoadSnappedLocationProvider` for reading and a simulator for testing; an official input path for external fixes was not found in this run.
- A line "Non-commercial applications" appeared in the fetched prohibited-uses list; the summary tool may have mangled it. It must be read in the original text before any plan assumes we can use the SDK in a commercial product **[U, blocking for a commercial phase]**.
- General Google Maps Platform Terms (section 3.2.3: no scraping/caching, restrictions on combining content with other data, derivative works) were **not readable** in this run (the page was truncated) **[U]**; the Android Geocoder terms allow caching of coordinates for 30 days and forbid use with a non-Google map [V, but a different service]. A lawyer or the user must read the current text before commercial use.
- "No recording of data / restrictions on sensors" as stated in the assignment is **not confirmed** by any source read here. Treat it as a risk to check, not as a fact.

### C.3 Honest assessment of "embed Google navigation in our app"

- Sensible for a **personal prototype** because it gives good routing, traffic and spoken guidance with little work, and two-wheeler is a supported route mode.
- It conflicts with three platform principles: (1) **privacy**: D-076 lets position go only to the user's own servers and, through vehicle-mcp, to the LLM; Google Navigation sends position (and destinations) to Google, a third party, so D-076 / Q-035 would have to be amended explicitly; (2) **vendor lock-in and cost** for the commercial multi-vehicle product (D-078): per-request pricing, a Beta Flutter plugin, strict UI rules; (3) **testability**: the guidance is a black box, we cannot read the route state except through plugin events, and cannot merge it with our ride log without clarifying the terms.
- The same privacy exposure exists for C2 (Google Maps app) but without our SDK obligations; the app only passes a destination.
- Our app does not need to **be** the navigation app to be useful: the assistant can start the route ("navigate to X": C2), keep recording the ride, and later narrate bike facts. That separates the safety/telemetry product from a map vendor.

### C.4 Cost / risk table and recommendation

| Option | Dev effort | Running cost | Privacy (D-076) | Terms risk | Background + intercom voice | Our access to route/position | Fit for commercial phase |
|---|---|---|---|---|---|---|---|
| C1 Navigation SDK | medium (Beta plugin, API key, UI rules) | free to 1,000 events/month, then USD 25/1,000 [V]; "event" unit [U] | position to Google | medium-high, text not fully read | yes (foreground service), voice route to HFP [U] | route events via plugin; reading road-snapped location [V], exporting it restricted [U] | weak (cost, terms) |
| C2 Maps intent | low (days) | 0 | destination and position to Google | low for us | yes (Google Maps app); voice to the active audio route | none | acceptable as optional "open in Google Maps" |
| C3 Routes API + own UI | high | per request | route requests to Google | medium-high | ours to build | full | weak |
| C4 Mapbox | medium-high | MAU/trip based | to Mapbox | medium | yes | custom location input [U] | medium |
| C6 OsmAnd / Organic Maps by intent | low | 0 | stays on phone (offline) | low | yes | none | acceptable |
| C7 MapLibre + OSM + self-hosted routing | very high | server cost only | best (own servers) | OSM attribution only | ours | full | best |

**Recommendation (proposal, OPEN DECISION for the user):** now: **C2** (hand over to Google Maps with `mode=l`) behind a voice command, plus the phone/our GPS ride recording continuing as today; keep C1 as a time-boxed spike (one evening, only after the legal text is read and only if the user accepts that Google sees position). Later: evaluate C7 for the commercial phase. Do not build custom turn-by-turn now.

### C.5 Open stack plan (C7, for offline use and the commercial phase)

Decided path for later (D-146 item 4); not started. Markers as above: [K] general knowledge, [U] to verify before work.

| Layer | Candidate | Notes |
|---|---|---|
| Map data | OpenStreetMap extract for Turkey (Geofabrik daily extracts) [K] | ODbL licence: attribution "© OpenStreetMap contributors" required; derived databases share-alike [K] |
| Vector tiles | Protomaps PMTiles (one static file, served by vehicle-server or kept on the phone for offline) or OpenMapTiles schema built with Planetiler [K] | A Turkey extract fits on the phone for offline use; size and build time [U] |
| Rendering | MapLibre GL in Flutter (`maplibre_gl` plugin) [K] | Open-source fork of Mapbox GL; no per-user fee; plugin maturity on Android/iOS/web [U] |
| Routing | Valhalla (has a `motorcycle` costing model) or GraphHopper (custom models; motorcycle profile) or OSRM (Lua profiles) [K, U] | Runs on vehicle-server (Pi or VPS, D-077); Valhalla tiles for Turkey on a Pi 5: memory and build time [U]; offline routing on the phone is a later step |
| Turn-by-turn | Our own guidance: maneuver list from the router, distance triggers from our position (D-144: M8N primary, phone fallback), spoken through our TTS to the intercom (§B) | Largest effort: re-routing, lane/roundabout phrasing, Turkish street-name pronunciation [U] |
| Search / geocoding | Nominatim or Photon on our server [K] | Public Nominatim forbids heavy use: self-host for the product [K] |

What it gives that C2 cannot: route data inside our app (fuel range vs remaining distance, engine-temperature advice on climbs, ride marks on the route), offline maps, position never leaving our servers (D-076), no per-event cost. What it costs: hosting, building and updating tiles and routing graphs, and our own guidance logic and its testing.
Suggested order when it starts: (1) map display with PMTiles on the phone, (2) Valhalla on the server with the motorcycle model, route shown on the map, (3) spoken guidance, (4) offline routing.

## D. Position source

### D.1 Comparison

| Aspect | Our module (u-blox NEO-M8N on the H743, D-060 moved to rt-core) | Phone GNSS (Android fused/GNSS) |
|---|---|---|
| Update rate | up to 10 Hz with a reduced constellation set (M8N is 5-10 Hz depending on constellations [K]; datasheet not re-read) | typically 1 Hz; some phones 5-10 Hz via raw GNSS [K, U] |
| Accuracy | open-sky CEP about 2.5 m, speed from Doppler (good for EKF) [K]; no sensor fusion unless done in rt-core (EKF, D-121 context) | similar GNSS; phone fused provider adds Wi-Fi/cell and map snapping, worse in a pocket or tank bag [K, U] |
| Latency | UART to H743, tens of ms; timestamp from PPS at the MCU (Q-008, `time-sync-options.md`) | location callbacks batched, tens to hundreds of ms jitter [K]; no PPS |
| Availability | only when the bike is powered (D-052/D-129 power rules); hot start seconds, cold start up to minutes | always when the phone is on and permitted; no external antenna (helmet/tank bag/pocket) |
| Time owner | the H743: PPS + NAV-PVT iTOW gives UTC-aligned timestamps shared on the platform bus | the phone OS clock |
| Privacy path | rt-core -> platform CAN -> Kuksa -> server (own infrastructure, D-076) | phone -> our server, and also the phone's Google Play services (system fused provider) |
| Safety use | speed/heading feed the EKF; position is QM only | never a safety input (invariant 3) |

### D.2 Impact of D-076 and Google Navigation

D-076 is provisional and allows position to our own servers and the LLM (through vehicle-mcp). If Google Navigation (C1) or Google Maps (C2) is used, the phone's GPS and destination reach Google regardless of our module: that is a **third recipient**, which D-076 does not cover. The choice of our GPS vs phone GPS does not remove that exposure; it only changes which data **we** record. Proposal: record in a decision that (a) navigation vendor traffic is outside our data flow and is covered by the user's own consent for a personal prototype, (b) our recorded position is always from our module when available, (c) Q-035 must cover the commercial phase.

### D.3 Recommended scheme (proposal, open)

- **Primary:** our NEO-M8N on the H743 (rt-core) for ride recording, EKF, derived signals, and position published as VSS; one timestamp authority (PPS).
- **Fallback / complement:** the phone's location when the bike is off or the module has no fix, tagged with its source so downstream never mixes them silently; the phone also supplies a **trip start/end and parking location** while the bike is powered down.
- **Navigation engine** (whichever C option) uses its own position source independently; we do not try to inject our fixes into Google's engine (terms and API unverified), and we do not feed its position into our records.

```
                +---------------------+
 NEO-M8N --UART--> rt-core (H743)      |  PPS -> timestamp authority
 (10 Hz, PPS)   |  gnss decode, EKF    |
                +----------+----------+
                           | platform CAN (decoded GNSS block, E2E)
                           v
                  linux-node (Pi): CAN -> Kuksa (VSS) -> vehicle-server (own host, D-076)
                           |                                 ^
                           |                                 | position source = "bike"
        BLE (bike ESP32 bridge, D-073/D-112)                 |
                           v                                 |
   phone app (vehicle-mobile) -- phone GNSS (1 Hz) ---------+  position source = "phone", only when no bike fix
        |   \-- navigation: Google Maps / Navigation SDK (own position, Google sees it, outside our flow)
        \-- intercom voice (HFP) <-> assistant (/chat, vehicle-mcp; position only per D-076)
```

Handling rules: the source field is mandatory on every stored fix; phone fixes are never used for the EKF or for safety; if both exist, store both with their sources and let the server compare (this also gives a free accuracy benchmark); position leaves the phone only to the user's own host (D-063/D-076 guard in `token_guard.dart`) and, for navigation, to the chosen vendor.

### D.4 Signals that would be needed in vehicle-defs (names only; no defs edited here)

Proposed names, to be reconciled with `vehicle-signal-taxonomy.md` and VSS before any `/signal-change`: `gnssFixType`, `gnssNumSv`, `gnssHdop`, `gnssPositionAccuracyH`, `gnssSpeedAccuracy`, `gnssPpsLocked`, `gnssUtcTimeValid`, `gnssTimeOfWeekMs`, `gnssLatitude`, `gnssLongitude`, `gnssAltitude`, `gnssHeading`, `gnssSpeed`, `gnssUpdateRateHz`, `positionSource` (enum: bike, phone, none), `phoneLocationAccuracy`, `phoneLocationAgeMs`, plus a BLE block for phone-origin location only if the phone ever sends position to the bike (not proposed). VSS side: `Vehicle.CurrentLocation.*` (standard) with a source attribute in our overlay.

## E. Backlog (max 10, each small)

| # | Item | Test / measure | Needs phone | Needs bike |
|---|---|---|---|---|
| 1 | Entry diagnostic page: log VOICE_COMMAND / ASSIST / media key / BLE events (A.3 item 4) | T1 on desk with intercom, Gemini default on and off | yes | no |
| 2 | `ASSIST` filter + `VoiceInteractionService` skeleton and "make default assistant" flow with Xiaomi checklist | button press while screen off opens listening; reboot persistence check | yes | no |
| 3 | `VoiceForegroundService` + `MediaSession` fallback | long press as `HEADSETHOOK` reaches the app with music app running | yes | no |
| 4 | Audio route probe: codec, sample rate, SCO open time (T2, T3, T6) | log table | yes | no |
| 5 | ASR bench harness with the fixed-command corpus (Android on-device, Vosk grammar, sherpa-onnx, Pi Whisper) | T4: command accuracy and RTF at 3 noise levels | yes (+ Pi) | no |
| 6 | Noise A/B (high-pass, RNNoise, DeepFilterNet) on the same corpus | T5 accuracy delta and CPU | yes | no |
| 7 | Command matcher with confirmation and cached P1 alert audio | unit tests (Dart), latency log | no | no |
| 8 | "Navigate to X" voice command through the Maps intent with `mode=l` | check route quality in Turkey on 3 known routes, voice through the intercom | yes | no |
| 9 | Phone location source with `positionSource` tag in the recorder (no defs yet, local field) | compare phone vs module tracks on a short ride | yes | yes (module) |
| 10 | Navigation SDK spike (only after the user's yes and the terms read): audio to intercom, background, event reading | T8 | yes | optional |

## F. Questions for the user (decisions needed)

1. Is Google seeing position and destinations acceptable for the **personal prototype** (C1/C2), and do we write that as a PROVISIONAL amendment of D-076, with the commercial phase left to Q-035?
2. Navigation now: C2 (hand over to Google Maps) or the C1 spike, or an offline/open alternative (C6/C7)?
3. Is a third-party assistant switch on the Redmi acceptable (it replaces Gemini's long-press entry), or should Gemini stay and our entry be the BLE handlebar button plus the media-key path?
4. Which intercom model is it (HFP version, wideband support, whether the voice button sends `BVRA` or a media key)? Test T1/T2 answers this, but the model name saves a day.
5. Accuracy floor for commands: is a closed vocabulary (about 30 commands plus `/chat` after confirmation) acceptable on the first version?
6. Position primary: confirm "our module primary, phone fallback, source tag stored" and that phone location may be recorded to the user's server.
7. Is a legal read of the Google Maps Platform terms (non-commercial line, section 3.2.3, no-sensor-combination claims) wanted before any C1 work?

### F.1 Answers (2026-12-02)

- Q6 position: **decided, D-144** (M8N primary, phone fallback, source tag stored, EKF uses only the module).
- Q5 closed vocabulary: **decided, D-145** (closed vocabulary first, under the assistant's own name; name open as Q-045).
- Q3 default assistant: **keep Gemini as the phone's default for now** (D-145 item 3); our entry is the BLE handlebar button plus the intercom media-key path.
- Q4 intercom: the user recalls a "KN Master 2250 Pro" class unit, not confirmed; T1/T2 decide.
- Q1, Q2, Q7 navigation: **decided, D-146** (C2, Google Maps by intent, `mode=l`; C1/C3 not used; the open stack C7 in §C.5 is the documented later path; a legal read is needed only before C1 or a commercial use).

## G. Sources (fetched or searched 2026-12-02)

| Topic | URL | Used for |
|---|---|---|
| Navigation SDK overview | https://developers.google.com/maps/documentation/navigation/android-sdk/overview | travel modes incl. two-wheeler; no sales/pricing there |
| Navigation SDK policies | https://developers.google.com/maps/documentation/navigation/android-sdk/policies | attribution, no persisting road names/speed limits, UI safety, heavy vehicles; "non-commercial" line [U] |
| google_navigation_flutter | https://pub.dev/packages/google_navigation_flutter | Beta 0.13.0, requirements, route token modes, Apache-2.0, Mobility Services sales |
| Background location (Nav SDK) | https://developers.google.com/maps/documentation/navigation/android-sdk/background-location-usage | foreground service in `startGuidance()`, Android 14 |
| Nav SDK release notes (search summary) | https://developers.google.com/maps/documentation/navigation/android-sdk/release-notes | audio guidance settings incl. Bluetooth, only seen via search summary [U] |
| Maps Platform pricing | https://developers.google.com/maps/billing-and-pricing/pricing | Navigation Request SKU, free cap, tiers |
| Google Maps intents (Android) | https://developer.android.com/guide/components/google-maps-intents | `google.navigation`, `mode=l`, `avoid` |
| Android `Intent` reference | https://developer.android.com/reference/android/content/Intent | VOICE_COMMAND / ASSIST / WEB_SEARCH one-line definitions |
| `RoleManager` | https://developer.android.com/reference/android/app/role/RoleManager | `ROLE_ASSISTANT`, request flow, user consent |
| Google Assistant BVRA | https://developers.google.com/assistant/accessories/integrate/bluetooth/voice-optimization | `AT+BVRA=1`, headset-initiated activation (search summary) |
| `SpeechRecognizer` / `RecognitionSupport` | https://developer.android.com/reference/android/speech/SpeechRecognizer , https://developer.android.com/reference/android/speech/RecognitionSupport | on-device recogniser, API 31, language download |
| Xiaomi FAQ Gemini/Assistant | https://www.mi.com/global/support/faq/details/KA-539321/ | page exists; **HTTP 403, content not read** |
| Third-party HyperOS guide | https://drfone.wondershare.com/android-xiaomi/how-to-switch-google-gemini-and-assistant-on-xiaomi-hyperos.html | menu names [U] |
| Vosk models | https://alphacephei.com/vosk/models | `vosk-model-small-tr-0.3`, about 35 MB, Apache-2.0 |
| Turkish zipformer cards | https://huggingface.co/atasoglu/seda-v0.2-tiny , https://huggingface.co/duxx/turkish-stt-zipformer | sizes and author-reported WER [U] |
| Mapbox Navigation pricing guide | https://docs.mapbox.com/android/navigation/guides/pricing | metered vs unlimited trips model |
| Maps service terms | https://cloud.google.com/maps-platform/terms/maps-service-terms | only Geocoder caching clause seen; Navigation clauses not read [U] |

## H. Claims the run could not verify (carry into tests)

- Which intent or key the user's intercom button emits; whether Android routes it to `VOICE_COMMAND`, `ASSIST` or a media key on HyperOS.
- Any Redmi/HyperOS menu name beyond the generic "Default apps > Digital assistant app" (third-party), the hidden "Assist & voice input" entry, the headset-button setting, and the `settings put secure ...` keys and `WRITE_SECURE_SETTINGS` flow on HyperOS.
- Whether the Xiaomi FAQ steps are current (page unreadable).
- Whether tr-TR on-device recognition is installed and usable with a Bluetooth SCO input.
- Accuracy and speed of all Turkish ASR models (author-reported only), RNNoise/DeepFilterNet benefits, M8N and phone update rates, SCO open time.
- Navigation SDK: the "Non-commercial applications" prohibition, the definition of a billable event, the audio-guidance-to-HFP behaviour, any way to feed external location, the "no recording / sensor combination" restrictions, and the full General Maps Platform Terms.
- Motorcycle-specific route quality of `mode=l` in Turkey.
- Mapbox/HERE/TomTom/OsmAnd motorcycle and offline details beyond the Mapbox pricing model.
