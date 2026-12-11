"""Daikin ARC480 LSB bit-reversed 3-frame IR encoder for TuyaLocal mapper."""
from __future__ import annotations

from homeassistant.components.climate import HVACMode
from homeassistant.components.climate.const import (
    FAN_AUTO,
    FAN_DIFFUSE,
    FAN_HIGH,
    FAN_LOW,
    FAN_MEDIUM,
    FAN_MIDDLE,
    FAN_TOP,
    PRESET_BOOST,
    SWING_BOTH,
    SWING_HORIZONTAL,
    SWING_VERTICAL,
)


def reverse_bits(byte_val: int) -> int:
    """Reverse the 8 bits of a byte (MSB <-> LSB for Daikin IR)."""
    return int(f"{byte_val:08b}"[::-1], 2)


def encode_daikin_frame(frame_bytes: bytearray) -> str:
    """Append checksum, bit-reverse each byte, and return uppercase hex."""
    checksum = sum(frame_bytes) & 0xFF
    full_frame = bytearray(frame_bytes) + bytearray([checksum])
    return "".join(f"{reverse_bits(b):02X}" for b in full_frame)


def build_daikin_tuya_mapper_string(
    *,
    head: str,
    hvac_mode: HVACMode,
    last_on_mode: HVACMode,
    target_temp: float,
    fan_mode: str,
    swing_mode: str,
    preset_mode: str,
    econo: bool,
    comfort: bool,
    intelligent_eye: bool,
    outdoor_quiet: bool,
) -> str:
    """Build exact :HEAD:...:KEY:... single-burst string for TuyaLocal mapper."""
    is_boost = preset_mode == PRESET_BOOST
    eff_econo = False if (is_boost or hvac_mode in (HVACMode.DRY, HVACMode.FAN_ONLY)) else econo
    eff_comfort = False if is_boost else comfort
    eff_quiet = False if is_boost else outdoor_quiet
    eff_fan = FAN_AUTO if (is_boost or eff_comfort) else fan_mode
    eff_swing = "off" if eff_comfort else swing_mode

    k1_byte5 = 0x00
    if eff_comfort:
        k1_byte5 |= 0x10
    if intelligent_eye:
        k1_byte5 |= 0x20

    f1_hex = encode_daikin_frame(bytearray([0x11, 0xDA, 0x27, 0x00, 0xC5, k1_byte5, 0x00]))
    f2_hex = encode_daikin_frame(bytearray([0x11, 0xDA, 0x27, 0x00, 0x42, 0x00, 0x00]))

    mode_map = {
        HVACMode.HEAT_COOL: 0,
        HVACMode.DRY: 2,
        HVACMode.COOL: 3,
        HVACMode.HEAT: 4,
        HVACMode.FAN_ONLY: 6,
    }
    power_bit = 0 if hvac_mode == HVACMode.OFF else 1
    active_mode = last_on_mode if hvac_mode == HVACMode.OFF else hvac_mode
    byte5 = (mode_map.get(active_mode, 0) << 4) | power_bit

    if hvac_mode == HVACMode.OFF:
        byte6 = 0x10
    elif hvac_mode in (HVACMode.DRY, HVACMode.FAN_ONLY):
        byte6 = 0x30
    else:
        byte6 = int(round(target_temp * 2))

    fan_map = {
        FAN_LOW: 0x3,
        "level_1": 0x3,
        FAN_MIDDLE: 0x4,
        "level_2": 0x4,
        FAN_MEDIUM: 0x5,
        "level_3": 0x5,
        FAN_HIGH: 0x6,
        "level_4": 0x6,
        FAN_TOP: 0x7,
        "level_5": 0x7,
        FAN_AUTO: 0xA,
        FAN_DIFFUSE: 0xB,
        "silent": 0xB,
    }
    fan_nibble = fan_map.get(eff_fan, 0xA)
    v_swing = 0x0F if eff_swing in (SWING_VERTICAL, SWING_BOTH) else 0x00
    byte8 = (fan_nibble << 4) | v_swing
    byte9 = 0x0F if eff_swing in (SWING_HORIZONTAL, SWING_BOTH) else 0x00

    byte13 = 0x00
    if is_boost:
        byte13 |= 0x01
    if eff_quiet:
        byte13 |= 0x20

    byte16 = 0x80
    if eff_econo:
        byte16 |= 0x04
    if intelligent_eye:
        byte16 |= 0x02

    frame3 = bytearray(
        [
            0x11, 0xDA, 0x27, 0x00, 0x00,
            byte5,
            byte6,
            0x00,
            byte8,
            byte9,
            0x00, 0x06, 0x60,
            byte13,
            0x00,
            0xC1,
            byte16,
            0x00,
        ]
    )
    f3_hex = encode_daikin_frame(frame3)
    key_block = f"01000500@*%$0040{f1_hex}@^%$0040{f2_hex}@^%$0098{f3_hex}@&"
    return f":HEAD:{head}:KEY:{key_block}"
