"""Report only the state actually available to this prototype."""
def status(hardware):
    return ('INT8 CPU reference online. FPGA not connected. '
            f'Sensors simulated. LED {"on" if hardware.led_on else "off"} ({hardware.color}).')
