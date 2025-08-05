# JD-Xi Raspberry Pi Controller

This Python script provides real-time control of the Roland JD-Xi synthesizer using a nanoKONTROL2 and a Raspberry Pi.

It enables hands-on access to AMP and FILTER envelopes, LFO parameters, and partial switching — simulating a full control surface for the JD-Xi.

## Features

- Maps faders to AMP and FILTER ADSR (multi-byte SysEx)
- Maps knobs to LFO parameters
- TRACK LEFT/RIGHT buttons switch between Partials 1–3
- LED feedback on the nanoKONTROL2 shows the active partial
- Sends default LFO sync and shape values at startup

## Requirements

- Python 3
- `mido` and `python-rtmidi` libraries
- Raspberry Pi (or Linux-based system with MIDI support)
- nanoKONTROL2 (in CC mode)
- Roland JD-Xi connected via USB

## Installation

1. Connect the nanoKONTROL2 and JD-Xi via USB.
2. Ensure the JD-Xi is configured to receive SysEx messages.
3. Install the required dependencies:

    ```bash
    pip install mido python-rtmidi
    ```

## Usage

Run the script with:

```bash
python jdxi_controller.py
```

Once the script is running:

- Faders control AMP and FILTER envelope parameters.
- Knobs control LFO pitch depth and sync note.
- TRACK LEFT and RIGHT buttons cycle through Partial 1, 2, and 3.
- LEDs update to indicate which partial is active.

## MIDI Port Configuration

If your system uses different MIDI port names, modify these variables at the top of the script:

```python
NANOKONTROL_PORT = 'your_nanoKONTROL2_port_name'
JDXI_PORT = 'your_jdxi_port_name'
```

To list available MIDI ports, use:

```bash
python -m mido.scripts.list_ports
```
