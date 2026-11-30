# Device Test Log (Human Verification)

| Date | Device / Android | Chrome ver. | Scenario | Expected | Observed | Pass? |
|---|---|---|---|---|---|---|
| | | | Tap-start / tap-done, Tamil answer | transcript shown live; sends on ✓ | | |
| | | | Hold-to-talk, release | sends on release | | |
| | | | Speak, **pause 3 s**, continue | one turn, not cut off | | |
| | | | Chrome ends session by itself | auto-restart, text kept | | |
| | | | Duplicate-text check (long answer) | no repeated phrases | | |
| | | | Mic denied | `mic_denied` card + type box | | |
| | | | Network off during speech | `stt_network` + type box | | |
| | | | Tamil clip playback, every feedback/hint | audible, natural | | |
| | | | Parent summary playlist (days 0, 1, 4) | whole sentences, natural | | |
| | | | Shared-phone low battery mode / 4G | usable, no stalls | | |
