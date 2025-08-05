import mido
from mido import Message, open_input, open_output

# MIDI Port Names
NANOKONTROL_PORT = 'nanoKONTROL2 nanoKONTROL2 _ CTR'
JDXI_PORT = 'JD-Xi MIDI 1'

# State variables
arp_style_value = 0
arp_motif_value = 0
octave_range_index = 3  # maps to value 64 (center)
arp_duration_value = 0
arp_grid_value = 0

# Fader CC to SysEx parameter mapping for ADSR
fader_sysex_map = {
    0: [0x19, 0x01, 0x20, 0x17],  # AMP Attack
    1: [0x19, 0x01, 0x20, 0x18],  # AMP Decay
    2: [0x19, 0x01, 0x20, 0x19],  # AMP Sustain
    3: [0x19, 0x01, 0x20, 0x1A],  # AMP Release
    4: [0x19, 0x01, 0x20, 0x10],  # Filter Attack
    5: [0x19, 0x01, 0x20, 0x11],  # Filter Decay
    6: [0x19, 0x01, 0x20, 0x12],  # Filter Sustain
    7: [0x19, 0x01, 0x20, 0x13],  # Filter Release
}

# Knob CC mappings: CC number → (type, param)
KNOB_SYSEX_MAP = {
    1: ('SysEx', [0x19, 0x01, 0x20, 0x14]),  # Filter Env Depth
    2: ('SysEx', [0x19, 0x01, 0x20, 0x0E]),  # Filter Env Velocity Sens
    3: ('SysEx', [0x19, 0x01, 0x20, 0x16]),  # AMP Velocity Sens
    4: ('SysEx', [0x19, 0x01, 0x20, 0x0D]),  # Filter Key Follow
    5: ('SysEx', [0x19, 0x01, 0x20, 0x0A]),  # Filter Mode
    6: ('SysEx', [0x19, 0x01, 0x20, 0x0B]),  # Filter Slope
    7: ('CC', 5),                            # Portamento Time
    8: ('SysEx', [0x19, 0x01, 0x20, 0x06]),  # Oscillator Pulse Width
}

def checksum(address_bytes, data_byte):
    values = address_bytes + [data_byte]
    return (128 - (sum(values) % 128)) & 0x7F

def build_sysex(address, value):
    header = [0xF0, 0x41, 0x10, 0x00, 0x00, 0x00, 0x0E, 0x12]
    data_byte = value & 0x7F
    chksum = checksum(address, data_byte)
    return bytes(header + address + [data_byte, chksum, 0xF7])

def send_sysex_param(outport, address, value):
    msg = build_sysex(address, value)
    outport.send(Message('sysex', data=msg[1:-1]))

def send_portamento_switch(outport, state):
    value = 1 if state else 0
    address = [0x18, 0x00, 0x20, 0x10]
    send_sysex_param(outport, address, value)

def main():
    global arp_style_value, arp_motif_value, octave_range_index, arp_duration_value, arp_grid_value

    print("Connecting to MIDI ports...")
    inport = open_input(NANOKONTROL_PORT)
    outport = open_output(JDXI_PORT)
    print("Connected. Listening for control input...")

    for msg in inport:
        if msg.type == 'control_change':
            control = msg.control
            value = msg.value
            knob = control - 16 + 1  # knob index (CC 17–24 → 1–8)

            # Knobs
            if 1 <= knob <= 8 and knob in KNOB_SYSEX_MAP:
                param_type, param_info = KNOB_SYSEX_MAP[knob]
                if param_type == 'CC':
                    outport.send(Message('control_change', control=param_info, value=value))
                elif param_type == 'SysEx':
                    send_sysex_param(outport, param_info, value)

            # Faders 1–8: CC 0–7
            if 0 <= control <= 7 and control in fader_sysex_map:
                address = fader_sysex_map[control]
                send_sysex_param(outport, address, value)
                print(f"Fader {control+1} → {address[-1]:02X} = {value}")

            # Portamento Switch (CC 32)
            if control == 32:
                send_portamento_switch(outport, value == 127)

            # Arp Style (CC 33 / 49)
            if control == 33:
                arp_style_value = (arp_style_value + 1) % 64
                print(f"Arp Style = {arp_style_value}")
                send_sysex_param(outport, [0x18, 0x00, 0x40, 0x05], arp_style_value)
            if control == 49:
                arp_style_value = (arp_style_value - 1) % 64
                print(f"Arp Style = {arp_style_value}")
                send_sysex_param(outport, [0x18, 0x00, 0x40, 0x05], arp_style_value)

            # Motif (CC 34 / 50)
            if control == 34:
                arp_motif_value = (arp_motif_value + 1) % 12
                print(f"Motif = {arp_motif_value}")
                send_sysex_param(outport, [0x18, 0x00, 0x40, 0x06], arp_motif_value)
            if control == 50:
                arp_motif_value = (arp_motif_value - 1) % 12
                print(f"Motif = {arp_motif_value}")
                send_sysex_param(outport, [0x18, 0x00, 0x40, 0x06], arp_motif_value)

            # Octave Range (CC 35 / 51)
            if control == 35:
                octave_range_index = (octave_range_index + 1) % 7
                val = 61 + octave_range_index
                print(f"Octave Range = {val - 64} semitones")
                send_sysex_param(outport, [0x18, 0x00, 0x40, 0x07], val)
            if control == 51:
                octave_range_index = (octave_range_index - 1) % 7
                val = 61 + octave_range_index
                print(f"Octave Range = {val - 64} semitones")
                send_sysex_param(outport, [0x18, 0x00, 0x40, 0x07], val)

            # Duration (CC 36 / 52)
            if control == 36:
                arp_duration_value = (arp_duration_value - 1) % 10
                print(f"Duration = {arp_duration_value}")
                send_sysex_param(outport, [0x18, 0x00, 0x40, 0x02], arp_duration_value)
            if control == 52:
                arp_duration_value = (arp_duration_value + 1) % 10
                print(f"Duration = {arp_duration_value}")
                send_sysex_param(outport, [0x18, 0x00, 0x40, 0x02], arp_duration_value)

            # Grid (CC 37 / 53)
            if control == 37:
                arp_grid_value = (arp_grid_value - 1) % 9
                print(f"Grid = {arp_grid_value}")
                send_sysex_param(outport, [0x18, 0x00, 0x40, 0x01], arp_grid_value)
            if control == 53:
                arp_grid_value = (arp_grid_value + 1) % 9
                print(f"Grid = {arp_grid_value}")
                send_sysex_param(outport, [0x18, 0x00, 0x40, 0x01], arp_grid_value)

if __name__ == '__main__':
    main()
