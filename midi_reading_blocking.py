import mido
import time

def main():
    # 1. List available MIDI input ports
    input_ports = mido.get_input_names()
    print("Available MIDI Input Ports:")
    for idx, name in enumerate(input_ports):
        print(f" [{idx}] {name}")
    
    if not input_ports:
        print("\nNo MIDI devices found. Please plug in a device and try again.")
        return

    # 2. Select a port (Defaults to the first available device)
    port_index = 0  
    port_name = input_ports[port_index]
    print(f"\nOpening and listening to: {port_name}")

    try:
        # 3. Open the input port using a context manager
        with mido.open_input(port_name) as inport:
            print("Successfully connected! Play notes on your device to see output.")
            print("Press Ctrl+C to exit.\n")
            
            # 4. Continually poll and block for incoming messages
            for message in inport:
                print(f"Received: {message}")
                
                # Optional: Parse individual message types
                if message.type == 'note_on':
                    print(f" -> Note On | Key: {message.note} | Velocity: {message.velocity}")
                elif message.type == 'note_off':
                    print(f" -> Note Off | Key: {message.note}")
                    
    except KeyboardInterrupt:
        print("\nStopping MIDI listener. Exiting smoothly.")

if __name__ == "__main__":
    main()