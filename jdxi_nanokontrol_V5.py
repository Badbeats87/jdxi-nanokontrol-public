import mido

# MIDI ports
NANOKONTROL_PORT = 'nanoKONTROL2:nanoKONTROL2 nanoKONTROL2 _ CTR 32:0'
JDXI_PORT = 'JD-Xi:JD-Xi MIDI 1 28:0'

# Button CCs
TRACK_LEFT_CC = 61
TRACK_RIGHT_CC = 62

# LED feedback CCs
PARTIAL_LED_CCS = {
    0: 32,  # SOLO 1
    1: 48,  # MUTE 2
    2: 64   # REC 3
}

# Parameter mappings: control_number -> (label, sys_offset, multi_byte)
CC_MAPPING = {
    0:  ("AMP Attack",        0x17, True),
    1:  ("AMP Decay",         0x18, True),
    2:  ("AMP Sustain",       0x19, True),
    3:  ("AMP Release",       0x1A, True),
    4:  ("FILTER Attack",     0x10, True),
    5:  ("FILTER Decay",      0x11, True),
    6:  ("FILTER Sustain",    0x12, True),
    7:  ("FILTER Release",    0x13, True),
    16: ("LFO Pitch Depth",   0x22, False),
    17: ("LFO Sync Note",     0x1F, False),
}

current_bank = 0  # Partial index

BANKS = {
    0: "Partial 1",
    1: "Partial 2",
    2: "Partial 3"
}

def calculate_checksum(address, value):
    total = sum(address) + value
    return (128 - (total % 128)) & 0x7F

def build_sysex(value, bank_index, offset, multi_byte):
    base_address = [0x19, 0x01, 0x20 + bank_index]

    if offset == 0x1F:
        value = int(value / 127 * 19)  # Scale LFO sync note to 0–19
    else:
        value = max(0, min(127, value))

    if multi_byte:
        messages = []
        for i in range(4):
            addr = base_address + [offset + i]
            val = max(0, min(127, value + i))
            checksum = calculate_checksum(addr, val)
            msg = [
                0xF0, 0x41, 0x10, 0x00, 0x00, 0x00, 0x0E, 0x12,
                *addr, val, checksum, 0xF7
            ]
            messages.append(msg)
        return messages
    else:
        addr = base_address + [offset]
        checksum = calculate_checksum(addr, value)
        return [[
            0xF0, 0x41, 0x10, 0x00, 0x00, 0x00, 0x0E, 0x12,
            *addr, value, checksum, 0xF7
        ]]

def update_leds(outport, active_bank):
    for bank, cc in PARTIAL_LED_CCS.items():
        val = 127 if bank == active_bank else 0
        outport.send(mido.Message('control_change', control=cc, value=val))

def send_lfo_defaults():
    for partial in range(3):
        # Tempo Sync ON → offset 0x1E = value 1
        addr1 = [0x19, 0x01, 0x20 + partial, 0x1E]
        val1 = max(0, min(127, 1))
        chk1 = calculate_checksum(addr1, val1)
        msg1 = [0xF0, 0x41, 0x10, 0x00, 0x00, 0x00, 0x0E, 0x12, *addr1, val1, chk1, 0xF7]
        print(f"Sending Tempo Sync ON to Partial {partial+1}: {msg1}")
        outport.send(mido.Message('sysex', data=msg1[1:-1]))

        # LFO Shape SQR → offset 0x1C = value 3
        addr2 = [0x19, 0x01, 0x20 + partial, 0x1C]
        val2 = 3
        chk2 = calculate_checksum(addr2, val2)
        msg2 = [0xF0, 0x41, 0x10, 0x00, 0x00, 0x00, 0x0E, 0x12, *addr2, val2, chk2, 0xF7]
        outport.send(mido.Message('sysex', data=msg2[1:-1]))

# Open MIDI ports
inport = mido.open_input(NANOKONTROL_PORT)
outport = mido.open_output(JDXI_PORT)
ledport = mido.open_output(NANOKONTROL_PORT)

update_leds(ledport, current_bank)
send_lfo_defaults()
print("✅ JD-Xi controller ready: Faders = AMP/FILTER ADSR, Knobs = LFO, TRACK < > = Partial")

for msg in inport:
    if msg.type == 'control_change':
        # Bank switching
        if msg.control == TRACK_LEFT_CC and msg.value == 127:
            current_bank = max(0, current_bank - 1)
            update_leds(ledport, current_bank)
            print(f"🔁 Switched to {BANKS[current_bank]}")
        elif msg.control == TRACK_RIGHT_CC and msg.value == 127:
            current_bank = min(2, current_bank + 1)
            update_leds(ledport, current_bank)
            print(f"🔁 Switched to {BANKS[current_bank]}")

        # Parameter control
        elif msg.control in CC_MAPPING:
            label, offset, is_multi = CC_MAPPING[msg.control]
            sysex_list = build_sysex(msg.value, current_bank, offset, is_multi)
            for sysex in sysex_list:
                outport.send(mido.Message('sysex', data=sysex[1:-1]))
            print(f"🎛 {label} = {msg.value} → {BANKS[current_bank]}")
