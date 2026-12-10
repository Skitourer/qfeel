# Settings

Every force can be tuned in a commented text file. Create it with:

```bash
uv run qfeel --init-config
```

It is written to `%APPDATA%\qfeel\config.toml`; `--config FILE` uses another file.
Restart qfeel after a change. Settings left out of the file keep their default value,
and a mistake (unknown setting, value out of range) stops qfeel with a message that
names the setting.

Forces are fractions of the joystick's maximum force, from `0.0` to `1.0`.

| Section | Setting | Default | Meaning |
|---|---|---|---|
| `device` | `gain` | 0.8 | overall gain of every effect |
| | `update_rate_hz` | 30 | force updates per second |
| | `vendor_id`, `product_id` | 0x045E, 0x001B | preferred joystick (SideWinder FF2); otherwise the first force-feedback joystick |
| `spring` | `minimum` | 0.15 | centring when stopped |
| | `maximum` | 0.85 | centring at full speed |
| | `full_speed_kt` | 140 | indicated airspeed of the maximum centring |
| | `roll_ratio` | 0.75 | roll centring relative to pitch |
| `g_load` | `stiffness_per_g` | 0.15 | pitch centring added per G away from 1 G; 0 disables |
| `trim` | `pitch_travel` | 0.4 | stick travel at full elevator trim (fraction of half the travel); 0 disables |
| | `roll_travel` | 0.3 | same for aileron trim |
| | `invert_pitch`, `invert_roll` | false | reverse the direction of the trimmed centre |
| `damper` | `strength` | 0.12 | permanent damping |
| `stall` | `strength` | 0.45 | stall buffet |
| | `period_ms` | 70 | buffet period (70 ms ≈ 14 Hz) |
| `taxi` | `strength` | 0.22 | ground rumble at full speed |
| | `full_speed_kt` | 60 | ground speed of the strongest rumble |
| `touchdown` | `strength` | 0.9 | strongest touchdown jolt |
| | `full_rate_fpm` | 600 | sink rate of the strongest jolt |
| `simulator` | `simconnect_dll` | empty | full path to `SimConnect.dll` (see [Install](install.md)) |

`full_speed_kt` should match the aircraft you fly: around 100 kt for a light trainer,
250 kt for an airliner. Automatic adaptation to each aircraft is planned.
