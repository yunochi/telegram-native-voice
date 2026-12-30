# telegram-native-voice

Hermes plugin, no core patch. In Telegram DMs and groups, switch a cached voice note to AUDIO without checking capabilities in the hook. Hermes alone chooses native model audio or a file note (no automatic transcription). Hermes prepares it; the plugin neither downloads nor stores it. Explicit agent.audio_input_mode overrides are respected.

On the gateway host, run `bash install.sh` for a fresh install or `bash install.sh --update` to overwrite `__init__.py` and `plugin.yaml` without a backup. Updating preserves settings and enablement. Restart the gateway afterward. Disable: `hermes plugins disable telegram-native-voice` and restart. The --copy-only flag is for isolated tests.

Offline test from the Hermes Python environment: `python -B test_voice.py [optional-local.ogg]`. Uses an isolated profile, synthetic silence and stubbed model capability/authorization. For live verification send an uncaptioned mic recording while idle. Check gateway.log for `telegram-native-voice: routed voice as audio` then `Media routing: native. 1 audio file(s)` and verify content, not just the log.

Uses private gateway methods. Leaves the original event on missing methods, rejected profile routes or already prepared STT. Converted notes no longer trigger voice-only auto replies. Does not undo Telegram spoken-mention preprocessing. AUDIO follows file queueing semantics rather than voice interruption. After reclassification, a later encoding failure or route change gets Hermes file fallback, not automatic STT. No edits to STT language, credentials or gateway settings.