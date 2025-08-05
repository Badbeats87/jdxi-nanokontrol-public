import mido

def roland_checksum(address_bytes, data_bytes):
    total = sum(address_bytes) + sum(data_bytes)
    return (128 - (total % 128)) & 0x7F

def scale_linear(val, max_val):
    return int(val * max_val / 127)

def scale_offset(val, min_val, max_val):
    return int(val * (max_val - min_val) / 127) + min_val

def send_sysex(address, value, output_port, label=""):
    data = [value & 0x7F]
    checksum = roland_checksum(address, data)
    sysex = [0x41, 0x10, 0x00, 0x00, 0x00, 0x0E, 0x12] + address + data + [checksum]
    msg = mido.Message('sysex', data=sysex)
    output_port.send(msg)
    print(f"Sent {label or 'parameter'}: {value}")

param_state = {
    'lfo_sync': False,
    'mod_lfo_sync': False,
    'portamento': False,
}

def main():
    print("Available MIDI inputs:")
    for port in mido.get_input_names():
        print(f" - {port}")
    print("\nAvailable MIDI outputs:")
    for port in mido.get_output_names():
        print(f" - {port}")

    nano_port_name = 'nanoKONTROL2:nanoKONTROL2 nanoKONTROL2 _ CTR 28:0'
    jdxi_port_name = 'JD-Xi:JD-Xi MIDI 1 32:0'

    with mido.open_input(nano_port_name) as inport, mido.open_output(jdxi_port_name) as outport:
        print("Listening for NanoKontrol controls... (Ctrl+C to quit)")
        for msg in inport:
            if msg.type == 'control_change':
                cc = msg.control
                val = msg.value

                # Toggle buttons
                if cc == 32:
                    param_state['lfo_sync'] = (val == 0)
                    send_sysex([0x19, 0x01, 0x20, 0x1E], 0 if param_state['lfo_sync'] else 1, outport, "LFO SYNC")
                elif cc == 48:
                    param_state['mod_lfo_sync'] = (val == 127)
                    send_sysex([0x19, 0x01, 0x20, 0x28], 0 if param_state['mod_lfo_sync'] else 1, outport, "MOD LFO SYNC")
                elif cc == 64:
                    param_state['portamento'] = (val == 127)
                    send_sysex([0x18, 0x00, 0x02, 0x01], 1 if param_state['portamento'] else 0, outport, "PORTAMENTO")

                # Sliders and knobs
                if cc == 0:
                    send_sysex([0x19, 0x01, 0x20, 0x17], val, outport, "AMP ATTACK")
                elif cc == 1:
                    send_sysex([0x19, 0x01, 0x20, 0x18], val, outport, "AMP DECAY")
                elif cc == 2:
                    send_sysex([0x19, 0x01, 0x20, 0x19], val, outport, "AMP SUSTAIN")
                elif cc == 3:
                    send_sysex([0x19, 0x01, 0x20, 0x1A], val, outport, "AMP RELEASE")
                elif cc == 4:
                    send_sysex([0x19, 0x01, 0x20, 0x10], val, outport, "FILTER ATTACK")
                elif cc == 5:
                    send_sysex([0x19, 0x01, 0x20, 0x11], val, outport, "FILTER DECAY")
                elif cc == 6:
                    send_sysex([0x19, 0x01, 0x20, 0x12], val, outport, "FILTER SUSTAIN")
                elif cc == 7:
                    send_sysex([0x19, 0x01, 0x20, 0x13], val, outport, "FILTER RELEASE")
                elif cc == 16:
                    scaled_val = scale_linear(val, 127) + 1
                    send_sysex([0x18, 0x00, 0x40, 0x05], scaled_val, outport, "ARP STYLE")
                elif cc == 17:
                    scaled_val = scale_linear(val, 8)
                    send_sysex([0x18, 0x00, 0x40, 0x01], scaled_val, outport, "ARP GRID")
                elif cc == 18:
                    scaled_val = scale_linear(val, 11)
                    send_sysex([0x18, 0x00, 0x40, 0x06], scaled_val, outport, "ARP MOTIF")
                elif cc == 19:
                    scaled_val = scale_offset(val, 61, 67)
                    send_sysex([0x18, 0x00, 0x40, 0x07], scaled_val, outport, "ARP OCTAVE RANGE")
                elif cc == 20:
                    scaled_val = int(val * 5 / 127)
                    send_sysex([0x19, 0x01, 0x20, 0x26], scaled_val, outport, "MOD LFO SHAPE")
                elif cc == 21:
                    if not param_state['mod_lfo_sync']:
                        send_sysex([0x19, 0x01, 0x20, 0x27], val, outport, "MOD LFO RATE")
                    else:
                        scaled_val = int(val * 19 / 127)
                        send_sysex([0x19, 0x01, 0x20, 0x29], scaled_val, outport, "MOD LFO SYNC RATE")
                elif cc == 22:
                    scaled_val = max(1, val)
                    send_sysex([0x19, 0x01, 0x20, 0x2C], scaled_val, outport, "MOD LFO PITCH DEPTH")
                elif cc == 23:
                    scaled_val = max(1, val)
                    send_sysex([0x19, 0x01, 0x20, 0x3B], scaled_val, outport, "MOD LFO RATE CONTROL")

if __name__ == '__main__':
    main()
