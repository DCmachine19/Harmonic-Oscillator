# -*- coding: utf-8 -*-
"""
Created on Fri Jul  4 15:36:37 2025

@author: willi
"""

import mido

instr = 1
sustain = False

def main():
    print(mido.get_input_names())
    
    M = get_message()
    if M.velocity == 0:
        M0 = M.copy(note=70)
        print(M0)
       
    startup(display)
       
    try:
        input()
        shutdown()
    except KeyboardInterrupt:
        shutdown()
        print("Emergency Shutdown")
    


def startup(action):
    global inport
    inport = mido.open_input(mido.get_input_names()[instr], callback=action) 
    
def shutdown():    
    print("Shutting down MIDI input...")
    try:
        if 'inport' in globals() and inport is not None:
            inport.close()
            print("MIDI port closed.")
        else:
            print("No MIDI port to close.")
    except Exception as e:
        print(f"Error closing MIDI port: {e}")

def get_message():
    msg = mido.Message('note_on', note=69, velocity=127)
    return msg

def display(message):
    global sustain
    print(message)
    if message.type == "control_change":
        if message.channel == 1:
            if message.value == 127:
                sustain = True
                print(message)
                print(sustain)
            elif message.value == 0:
                sustain = False
                print(message)
                print(sustain)
    


if __name__ == "__main__":
    main()