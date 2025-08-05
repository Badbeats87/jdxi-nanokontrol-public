import mido

def roland_checksum(address_bytes, data_bytes):
    total = sum(address_bytes) + sum(data_bytes)
    return (128 - (total % 128)) & 0x7F

def scale_linear(val, max_val):
    return int(val * max_val / 127)

def scale_offset(val, min_val, max_val):
    return int(val * (max_val - min_val) / 127) + min_val

def send_sysex(base_address, value, output_port, label="", partial=0):
    address = base_address[:]
    if address[2] in (0x20, 0x21, 0x22):
        address[2] = 0x20 + partial
    data = [value & 0x7F]
    checksum = roland_checksum(address, data)
    sysex = [0x41, 0x10, 0x00, 0x00, 0x00, 0x0E, 0x12] + address + data + [checksum]
    msg = mido.Message('sysex', data=sysex)
    output_port.send(msg)
    print(f"Sent {label or 'parameter'} (Partial {partial + 1}): {value}")

param_state = {
    'lfo_sync': False,
    'mod_lfo_sync': False,
    'portamento': False,
    'selected_partial': 0,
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
            if msg.type != 'control_change':
                continue

            cc = msg.control
            val = msg.value
            p = param_state['selected_partial']

            # CC 23: Select Partial (1–3)
            if cc == 23:
                new_partial = min(2, max(0, int(val * 3 / 128)))
                if new_partial != param_state['selected_partial']:
                    param_state['selected_partial'] = new_partial
                    print(f"Selected Partial: {new_partial + 1}")
                continue

            # Toggle Buttons
            if cc == 32:
                param_state['lfo_sync'] = (val == 0)
                send_sysex([0x19, 0x01, 0x20, 0x1E], 0 if param_state['lfo_sync'] else 1, outport, "LFO SYNC", p)
            elif cc == 48:
                param_state['mod_lfo_sync'] = (val == 127)
                send_sysex([0x19, 0x01, 0x20, 0x28], 0 if param_state['mod_lfo_sync'] else 1, outport, "MOD LFO SYNC", p)
            elif cc == 64:
                param_state['portamento'] = (val == 127)
                send_sysex([0x18, 0x00, 0x02, 0x01], 1 if param_state['portamento'] else 0, outport, "PORTAMENTO")

            # Envelope Sliders and Knobs
            if cc == 0:
                send_sysex([0x19, 0x01, 0x20, 0x17], val, outport, "AMP ATTACK", p)
            elif cc == 1:
                send_sysex([0x19, 0x01, 0x20, 0x18], val, outport, "AMP DECAY", p)
            elif cc == 2:
                send_sysex([0x19, 0x01, 0x20, 0x19], val, outport, "AMP SUSTAIN", p)
            elif cc == 3:
                send_sysex([0x19, 0x01, 0x20, 0x1A], val, outport, "AMP RELEASE", p)
            elif cc == 4:
                send_sysex([0x19, 0x01, 0x20, 0x10], val, outport, "FILTER ATTACK", p)
            elif cc == 5:
                send_sysex([0x19, 0x01, 0x20, 0x11], val, outport, "FILTER DECAY", p)
            elif cc == 6:
                send_sysex([0x19, 0x01, 0x20, 0x12], val, outport, "FILTER SUSTAIN", p)
            elif cc == 7:
                send_sysex([0x19, 0x01, 0x20, 0x13], val, outport, "FILTER RELEASE", p)

            # Arp and LFO parameters (non-partial)
            elif cc == 16:
                send_sysex([0x18, 0x00, 0x40, 0x05], scale_linear(val, 127) + 1, outport, "ARP STYLE")
            elif cc == 17:
                send_sysex([0x18, 0x00, 0x40, 0x01], scale_linear(val, 8), outport, "ARP GRID")
            elif cc == 18:
                send_sysex([0x18, 0x00, 0x40, 0x06], scale_linear(val, 11), outport, "ARP MOTIF")
            elif cc == 19:
                send_sysex([0x18, 0x00, 0x40, 0x07], scale_offset(val, 61, 67), outport, "ARP OCTAVE RANGE")
            elif cc == 20:
                send_sysex([0x19, 0x01, 0x20, 0x26], int(val * 5 / 127), outport, "MOD LFO SHAPE", p)
            elif cc == 21:
                if not param_state['mod_lfo_sync']:
                    send_sysex([0x19, 0x01, 0x20, 0x27], val, outport, "MOD LFO RATE", p)
                else:
                    send_sysex([0x19, 0x01, 0x20, 0x29], int(val * 19 / 127), outport, "MOD LFO SYNC RATE", p)

if __name__ == '__main__':
    main()
