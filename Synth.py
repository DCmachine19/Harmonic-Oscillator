# -*- coding: utf-8 -*-
"""
Created on Fri Jan 11 15:00:01 2025

@author: William Neuroth
"""

from os import path

import midi_info as mid

import numpy as np
import sounddevice as sd
from scipy import signal
import scipy.io.wavfile as wavfile


import tkinter as tk
from tkinter import messagebox
from PIL import ImageTk, Image
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import queue

import os

samplerate = 44100
nyquist = 0.5 * samplerate
buffer_size = 1024

channels = 1
idx = 0

# Wavetable

#Custom external wavetable
file_path = r"Synth\Synth\B3.wav"

try:
    sample_rate, custom_data = wavfile.read(file_path)
    
    arr = np.array(custom_data)
    custom = arr/max(arr)

except FileNotFoundError:
    print(f"Error: The file '{file_path}' was not found.")
except Exception as e:
    print(f"An error occurred: {e}")

wavetable_idx = 127

TableLen = 2048
Table_idxs = np.arange(TableLen)

wavetable_library = {
    'sine': np.sin(2 * np.pi * np.arange(TableLen) / TableLen),
    'square': np.sign(np.sin(2 * np.pi * np.arange(TableLen) / TableLen)),
    'saw': 2 * (np.arange(TableLen) / TableLen) - 1,
    'triangle': 2 * np.abs(2 * (np.arange(TableLen) / TableLen) - 1) - 1,
    'custom' : custom[(wavetable_idx * 2048) : ((2048 * wavetable_idx) + 2048)]
}



def wavetable_frame_update(n_idx):
    wavetable_library['custom'] = custom[(n_idx * 2048) : ((2048 * n_idx) + 2048)]



x_points = np.arange(2048)
y_points = custom[(wavetable_idx * 2048) : ((2048 * wavetable_idx) + 2048)]
plt.plot(x_points, y_points)
plt.show



vol = 0.3
fundamental = 440
sustain = False

test = 0

plot_queue = queue.Queue(maxsize=5)


#GLOBAL SETTINGS
current_waveform = "sine"
current_envelope = [0.1, 0.2, 0.8, 0.5]
current_filter = [3000, 4, False]


#preset manager logic

save_file = "Synth\\Synth\\Preset_Bank.txt"

# Ensures the file exists and has some initial content if it's empty
if not os.path.exists(save_file) or os.stat(save_file).st_size == 0:
  with open(save_file, "w") as f:
    f.write("Default:[0.1, 0.2, 0.8, 0.5, 3000, 4, False]")

class Preset:
    def __init__(self):
        self.P0 = {"Envelope" : [0.1, 0.2, 0.8, 0.1] ,
                   "Filter" : [3000, 4, True] ,
                   
                   }
        
        self.P1 = {"Envelope" : [0.1, 0.2, 0.8, 0.5] ,
                   "Filter" : [3000, 4, False] ,
                   
                   }
        
        self.prelist = [self.P0, self.P1]
        self.P = self.prelist[0]

        with open(save_file, "r") as Preset_Bank:
            Sets1 = Preset_Bank.read()
            Sets = Sets1.split("\n")
            

            self.Bank = {}
            for pre in Sets:
                temp = pre.split(":", 1) 
                if len(temp) < 2: 
                    print(f"Warning: Malformed preset line encountered: '{pre}'. Skipping.")
                    continue
                else:
                    listgen = []
                    for i in temp[1][1:-1].split(", "):
                        if i[0] in "0123456789":
                            listgen.append(float(i))
                        elif i[0] in "TF":
                            listgen.append(bool(i))
                        self.Bank[temp[0]] = listgen
                

    def Reset(self):
        with open(save_file, "w") as f:
            f.write("Default:[0, 0, 0, 0, 0]")
        print("Cleared")

    def LoadPreset(self, n):
        global current_waveform, current_envelope, current_filter
        
        
        current_waveform = ["sine", "square", "triangle", "saw", "custom"][int(self.Bank[n][0])]
        current_envelope = self.Bank[n][1:5]
        current_filter = [int(self.Bank[n][5]), int(self.Bank[n][6]), bool(self.Bank[n][7])]
        print(self.Bank[n])
        print(current_filter, current_envelope, current_waveform)

    def OverwritePreset(self, n):
        with open(save_file, "w") as f:
            f.write("")
        print("Cleared")

        self.Bank[n] = self.getcurrent_state()
        with open(save_file, "a") as f:
            for name, info in self.Bank.items():
                if name == "Default":
                    f.write(f"{name}:{info}")
                else:
                    f.write(f"\n{name}:{info}")
        print("done")

    def SavePreset(self, n):
        if n in self.Bank:
            print(n)
            #self.OverwritePreset(n)
        else:
            with open(save_file, "a") as f:
                f.write("\n" + n + ":" + str(self.getcurrent_state()))

        print("saved")

    def getcurrent_state(self):
        
        wtemp = 0
        for shape in ["sine", "square", "triangle", "saw", "custom"]:
            if shape == current_waveform:
                break
            else:
                wtemp +=1

        current_state = [wtemp] + current_envelope + current_filter
        print(current_state)
        return current_state


Settings = Preset()


def main():
    
    mid.startup(midi_data)
    print("MIDI port opened")
    try:
        with sd.OutputStream(channels=channels, callback=callback, samplerate=samplerate, blocksize=buffer_size):
            
            #midi_data(mid.get_message())
            
            APP.update_plot()
            APP.mainloop()
            
            print(idx)
    except Exception as e:
        print("Error during MIDI operation:", e)
    finally:
        try:
            mid.shutdown()
        except Exception as e:
            print("Error during MIDI shutdown:", e)
        print("complete")
 

def callback(outdata, frames, time, status):
    global idx
    global test
    if status:
        print("Audio Error:", status)
    
    t = (idx + np.arange(frames)) / samplerate
    
    data = mixer.mix(NoteGenerator.GenInstances, frames).reshape(-1, 1)
    data *= vol
    outdata[:] = data
    idx += frames

    
    
    try:
        plot_queue.put_nowait((t.copy(), data.copy()))
    except queue.Full:
        pass

def midi_data(message):    
    global sustain
    
    if message.type == "control_change":
        if message.channel == 1 and not message.value == 64:
            
            if message.value == 127:
                sustain = True
                    
            elif message.value == 0:
                sustain = False
            
            for note in NoteGenerator.GenInstances:
                note.susupdate()
             
    else:
        NoteGenerator(message=message)

class Mixer:
    def __init__(self, headroom=0.8, smoothing_factor=0.001):
        self.headroom = headroom
        self.smoothing_factor = smoothing_factor
        self.dampening = 0.1
        self.smoothed_gain = 1.0
        self.prev_amp = 0.0

    def mix(self, notes, frames):
        #combine notes

        if not notes:
            return np.zeros(frames, dtype=np.float32)
            print("no notes")

        note_chunks = []
        note_gain = []

        for note in notes:
            if note.terminate:
                note.mark()
            
            notedata = note.get_note_data(frames)    
            note_chunks.append(notedata)
            note_gain.append(abs(notedata).max())
        
        audio_chunk = np.sum(note_chunks, axis=0)
        
        self.GainReduction(audio_chunk, note_gain)
        
        if current_filter[2]:
            audio_chunk = self.Filt(audio_chunk)
        
        F1.update()
        NoteGenerator.cleanup()
        
        return audio_chunk
        
        
    def GainReduction(self, signal, gains):
        MAmp = np.sum(gains)
        
        target_peak = max(MAmp, 1e-6)

        
        desired_gain = min(self.headroom / target_peak, 1.0)
        gain_diff = desired_gain - self.smoothed_gain
        
        if gain_diff < 0:
            factor = min(self.smoothing_factor * (1 + abs(gain_diff) * 10), 1.0)
        else:
            factor = self.smoothing_factor
        
        self.smoothed_gain += (desired_gain - self.smoothed_gain) * factor
        
        
        signal *= self.smoothed_gain
        self.prev_amp = signal.max()
        
    def Filt(self, signal):
        signal = F1.filtr2(signal)
        return signal


mixer = Mixer()
   
class NoteGenerator:
    GenInstances = []
    to_remove = []

    def __init__(self, message, name = "note"):        
        
        
        self.name = name + str(len(NoteGenerator.GenInstances))
        self.terminate = False
        self.waveform = current_waveform

        self.env = Envelope(name=name)
        self.sustain = sustain
        self.susq = False

        self.frq_interpreter(message)
        self.amp = message.velocity / 127 # Midi velocity range
        self.status = message.type

        self.phase = 0.0
        self.table = wavetable_library[self.waveform]
        self.phase_inc = self.frq * TableLen / samplerate

        if self.status == "note_off" or self.amp==0:
            if not self.sustain:  
                for note in NoteGenerator.GenInstances:
                    if note.frq == self.frq:
                        note.env.note_off()
            else:
                for note in NoteGenerator.GenInstances:
                    if note.frq == self.frq:
                        note.susq = True
            
        else:
            self.env.note_on()
            NoteGenerator.GenInstances.append(self)
            
    
    def get_note_data(self, frames):
        
        indices = (self.phase + self.phase_inc * np.arange(frames)) % TableLen
        self.phase = (self.phase + self.phase_inc * frames) % TableLen

        signal = np.interp(indices, Table_idxs, self.table)
        env_vals = self.env.process(frames)
        
        # Mark finished notes for removal
        if self.env.trig:
            self.terminate = True
    
        return self.amp * signal * env_vals
        
    def frq_interpreter(self, midi_msg):
        self.frq = fundamental * 2**((midi_msg.note - 69) / 12) # 12 Tone ET tuning, 69 = midi number for A4
    
    def mark(self):
        NoteGenerator.to_remove.append(self)
        
    def cleanup():
        for note in NoteGenerator.to_remove:
            note.erase()
        
        NoteGenerator.to_remove = []
        
    def erase(self):
        NoteGenerator.GenInstances.remove(self)
        del self
        
    def susupdate(self):
        self.sustain = sustain
        if self.susq and not self.sustain:
            self.env.note_off()
            


class Envelope:
    def __init__(self, name, fade_time=0.005):
        self.name = name + "Env"
        self.A = current_envelope[0]
        self.D = current_envelope[1]
        self.S = current_envelope[2]
        self.R = current_envelope[3]
        self.fade_samples = int(fade_time * samplerate)  # ~5ms fade to prevent clicks

        self.state = "idle"
        self.samples_since_on = 0
        self.samples_since_off = 0
        self.current_amp = 0.0
        self.trig = False
        self.release_start_amp = 0.0
        

    def note_on(self):
        self.state = "on"
        self.samples_since_on = 0
        self.samples_since_off = 0

    def note_off(self):
        if self.state != "idle":
            self.state = "release"
            self.samples_since_off = 0
            self.release_start_amp = self.current_amp

    def process(self, frames):
        env = np.zeros(frames, dtype=np.float32)

        if self.state in ("on", "decay", "sustain"):
            elapsed = (self.samples_since_on + np.arange(frames)) / samplerate

            # Attack
            attack_mask = elapsed <= self.A
            env[attack_mask] = elapsed[attack_mask] / self.A

            # Decay
            decay_mask = (elapsed > self.A) & (elapsed <= self.A + self.D)
            env[decay_mask] = 1 - (1 - self.S) * (elapsed[decay_mask] - self.A) / self.D

            # Sustain
            sustain_mask = elapsed > (self.A + self.D)
            env[sustain_mask] = self.S

            self.samples_since_on += frames
            self.current_amp = env[-1]

        elif self.state == "release":
            release_elapsed = (self.samples_since_off + np.arange(frames)) / samplerate
            release_mask = release_elapsed <= self.R
            env[release_mask] = self.release_start_amp * (1 - release_elapsed[release_mask] / self.R)

            if np.all(release_elapsed > self.R):
                self.state = "idle"
                self.current_amp = 0.0
                self.trig = True
            else:
                self.current_amp = env[release_mask][-1]

            self.samples_since_off += frames

        # Applies short fade at start/end of note to kill clicks
        if self.state == "on" and self.samples_since_on < self.fade_samples:
            fade = np.linspace(0, 1, min(self.fade_samples, frames))
            env[:len(fade)] *= fade
        elif self.state == "release" and self.samples_since_off < self.fade_samples:
            fade = np.linspace(1, 0, min(self.fade_samples, frames))
            env[:len(fade)] *= fade

        return env       
    
    
    
class Filter:
    
    def __init__(self, Lpass = True):
        
        self.type = Lpass
        self.cutoff = current_filter[0]
        self.order = current_filter[1]
        self.dn_1 = 0
        self.sos = signal.butter(self.order, self.cutoff, 'lowpass', fs=samplerate, output='sos')
        self.zi = np.zeros((self.sos.shape[0], 2))
        
    def update(self):
        # Only rebuild filter if parameters actually changed to avoid
        # resetting internal filter state each audio buffer (causes crackle).
        new_cutoff = current_filter[0]

        if new_cutoff != self.cutoff:
            
            self.cutoff = new_cutoff
            self.sos = signal.butter(self.order, self.cutoff, 'lowpass', fs=samplerate, output='sos')
    
    
    def filtr(self, data):
        out = np.zeros_like(data)
        
        
        #allpass cutoff inspired by Wolfsound
        for n in range(data.shape[0]):
            break_frq = self.cutoff
            tan = np.tan(np.pi * break_frq / samplerate)
            a1 = (tan - 1) / (tan + 1)
            
            out[n] = a1 * data[n] + self.dn_1
            self.dn_1 = data[n] - a1 * out[n]
        
        if self.type == False:
            out *= -1
            
        filtered_data = 0.5 * (out + data)
        return filtered_data
    
    def filtr2(self, data):
        # Ensure data is a 1-D float array
        arr = np.asarray(data, dtype=np.float32)

        fdata, zf = signal.sosfilt(self.sos, arr, zi=self.zi)
        self.zi = zf
        return fdata

F1 = Filter()
 
class LFO:
    
    def __init__(self):
        self.frq = "setting"
        self.amp = "setting"
        self.waveform = "setting"
        
        #modulating somthing ig, use wavetable?

class GUI(tk.Tk):
    def __init__(self):
        super().__init__()

        self.protocol("WM_DELETE_WINDOW", self.on_exit)
        self.geometry("1920x1080")
        self.title("Harmonic Oscillator")

        self.waveform = tk.StringVar(value="sine")
        self.frequency = tk.DoubleVar(value=440.0)
        self.attack = tk.DoubleVar(value=0.5)
        self.decay = tk.DoubleVar(value=0.5)
        self.sustain = tk.DoubleVar(value=0.5)
        self.release = tk.DoubleVar(value=0.5)
        self.lfo_rate = tk.DoubleVar(value=440.0)
        self.preset_name = tk.StringVar(value="Default")

        self.init_ui()

    def init_ui(self):
        # Containers
        main_frame = tk.Frame(self)
        main_frame.pack(fill=tk.BOTH, expand=True)

        control_frame = tk.Frame(main_frame)
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        plot_frame = tk.Frame(main_frame)
        plot_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        path = r"C:\Users\willi\.vscode\Python projects hub\Synth\Synth\Harmonic Oscillator.png"
        path = r"Synth\Synth\Harmonic Oscillator.png"

        print(os.path.exists(path)) # prints false if the file doesn't exist

        

        # Resize
        logo_pil = Image.open(path).convert("RGBA")
        logo_pil = logo_pil.resize((500, 200), Image.LANCZOS)

        # Bind explicitly to this Tk instance
        self.logo_img = ImageTk.PhotoImage(
            logo_pil,
            master=self
        )

        self.img_label = tk.Label(control_frame, image=self.logo_img)
        self.img_label.pack(pady=(0, 10))

        # --- Waveform Buttons ---
        tk.Label(control_frame, text="Waveform", font=("Arial", 12, "bold")).pack(pady=(0, 10))

        self.waveform_buttons = []
        for shape in ["sine", "square", "triangle", "saw", "custom"]:
            btn = tk.Radiobutton(
                control_frame,
                text=shape.capitalize(),
                variable=self.waveform,
                value=shape,
                indicatoron=False,
                width=10,
                padx=5,
                pady=5,
                relief=tk.RAISED,
                bg="lightgray",
                activebackground="gray80",
                command=lambda s=shape: self.on_waveform_change(s)

            )
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg="gray80"))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg="lightgray"))
            btn.pack(pady=2)
            self.waveform_buttons.append(btn)

        tk.Label(control_frame, text="Filter", font=("Arial", 12, "bold")).pack(pady=(0, 10))

        self.Filter_buttons = []
        for B in ["on", "off"]:
            btn = tk.Radiobutton(
                control_frame,
                text=B.capitalize(),
                variable=self.waveform,
                value=B,
                indicatoron=False,
                width=10,
                padx=5,
                pady=5,
                relief=tk.RAISED,
                bg="lightgray",
                activebackground="gray80",
                command=lambda s=B: self.on_filter_change(s)

            )
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg="gray80"))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg="lightgray"))
            btn.pack(pady=2)
            self.Filter_buttons.append(btn)

        # --- Cutoff Slider ---
        tk.Label(control_frame, text="Cutoff (Hz)", font=("Arial", 12, "bold")).pack(pady=(20, 5))

        freq_slider = tk.Scale(
            control_frame,
            from_=20,
            to=8000,
            orient=tk.HORIZONTAL,
            resolution=1,
            variable=self.frequency,
            length=500,
            command=self.on_freq_change
        )
        freq_slider.pack(pady=(0, 10))

        # Attack Slider
        tk.Label(control_frame, text="Attack (s)", font=("Arial", 12, "bold")).pack(pady=(20, 5))

        freq_slider = tk.Scale(
            control_frame,
            from_=0,
            to=5,
            orient=tk.HORIZONTAL,
            resolution=0.01,
            variable=self.attack,
            length=500,
            command=self.on_attack_change
        )
        freq_slider.pack(pady=(0, 10))

        # Decay Slider
        tk.Label(control_frame, text="Decay (s)", font=("Arial", 12, "bold")).pack(pady=(20, 5))

        freq_slider = tk.Scale(
            control_frame,
            from_=0,
            to=3,
            orient=tk.HORIZONTAL,
            resolution=0.01,
            variable=self.decay,
            length=500,
            command=self.on_decay_change
        )
        freq_slider.pack(pady=(0, 10))

        # Sustain Slider
        tk.Label(control_frame, text="Sustain (volume %)", font=("Arial", 12, "bold")).pack(pady=(20, 5))

        freq_slider = tk.Scale(
            control_frame,
            from_=0,
            to=1,
            orient=tk.HORIZONTAL,
            resolution=0.01,
            variable=self.sustain,
            length=500,
            command=self.on_sustain_change
        )
        freq_slider.pack(pady=(0, 10))

        # Release Slider
        tk.Label(control_frame, text="Release (s)", font=("Arial", 12, "bold")).pack(pady=(20, 5))

        freq_slider = tk.Scale(
            control_frame,
            from_=0,
            to=7,
            orient=tk.HORIZONTAL,
            resolution=0.01,
            variable=self.release,
            length=500,
            command=self.on_release_change
        )
        freq_slider.pack(pady=(0, 10))
        
        """
        # --- LFO Slider ---
        tk.Label(control_frame, text="LFO (Hz)", font=("Arial", 12, "bold")).pack(pady=(20, 5))

        lfo_slider = tk.Scale(
            control_frame,
            from_=20,
            to=2000,
            orient=tk.HORIZONTAL,
            resolution=1,
            variable=self.lfo_rate,
            length=200,
            command=self.on_lfo_change
        )
        lfo_slider.pack(pady=(0, 10))
        """

        # --- Preset Name Entry --- INCOMPLETE
        tk.Label(control_frame, text="Preset Name", font=("Arial", 12, "bold")).pack(pady=(20, 5))
        entry_frame = tk.Frame(control_frame)
        entry_frame.pack(pady=(0, 10))

        self.preset_entry = tk.Entry(entry_frame, textvariable=self.preset_name, width=18)
        self.preset_entry.pack(side=tk.LEFT, padx=(0, 5))

        save_btn = tk.Button(entry_frame, text="Save", command=self.on_save_preset)
        save_btn.pack(side=tk.LEFT)
        load_btn = tk.Button(entry_frame, text="Load", command=self.on_load_preset)
        load_btn.pack(side=tk.RIGHT)
        

        # --- matplotlib plot ---
        self.fig, self.ax = plt.subplots()
        self.line, = self.ax.plot([], [], lw=1, color='blue')
        self.ax.set_ylim(-1, 1)

        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # class methods

    def on_freq_change(self, value):
        global current_filter
        freq = int(value)
        current_filter = [freq, current_filter[1], current_filter[2]]
        
    def on_waveform_change(self, value):
        global current_waveform
        current_waveform = value
        print(current_waveform)

    def on_filter_change(self, value):
        global current_filter
        if value == "on":
            current_filter = [current_filter[0], current_filter[1], True]
        else:
            current_filter = [current_filter[0], current_filter[1], False]

    def on_attack_change(self, value):
        global current_envelope
        attack = float(value)
        current_envelope = [attack, current_envelope[1], current_envelope[2], current_envelope[3]]
    
    def on_decay_change(self, value):
        global current_envelope
        decay = float(value)
        current_envelope = [current_envelope[0], decay, current_envelope[2], current_envelope[3]]

    def on_sustain_change(self, value):
        global current_envelope
        sustain = float(value)
        current_envelope = [current_envelope[0], current_envelope[1], sustain, current_envelope[3]]

    def on_release_change(self, value):
        global current_envelope
        release = float(value)
        current_envelope = [current_envelope[0], current_envelope[1], current_envelope[2], release]

    def on_lfo_change(self, value):
        global current_filter
        freq = int(value)
        print(f"LFO changed to: {freq} Hz")  # replace with synth update logic as an extension to educational toolkit
        
    def on_save_preset(self):
        name = self.preset_name.get().strip()
        if not name:
            messagebox.showwarning("Preset", "Please enter a preset name.", parent=self)
            return
        Settings.SavePreset(name)
        
    def on_load_preset(self):
        name = self.preset_name.get().strip()
        if not name:
            messagebox.showwarning("Preset", "Please enter a preset name.", parent=self)
            return
        Settings.LoadPreset(name)

    def update_plot(self):
        try:
            t, data = plot_queue.get_nowait()
            self.line.set_data(t, data)
            self.ax.set_xlim(t[0], t[-1])
            self.canvas.draw()
        except queue.Empty:
            pass
        self.after(17, self.update_plot)

    def on_exit(self):
        if messagebox.askokcancel(self.title(), "Do you want to quit?", parent=self):
            self.quit()
            

    def em_shutdown(self):
        self.quit()
        

if __name__ == "__main__":

    APP = GUI()
    main()
    
