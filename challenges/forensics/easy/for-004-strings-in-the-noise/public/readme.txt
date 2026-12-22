SENSOR FIRMWARE DUMP
Device  : gateway sensor GW-12
File    : sensor_dump.bin

The device stopped booting after a failed update. A raw dump was made.
The dump has a small text header followed by binary records.

Hints for parsing:
- The ASCII marker KEY=0x.. gives a single-byte XOR key in hex.
- Each record starts with MARK-R1: or MARK-R2:.
- After the colon, one byte stores the payload length, then the payload.
- XOR each payload byte with the key to get ASCII text.

Flag format:
LKS{<decoded R1>_<decoded R2>}
