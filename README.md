# Reflector Listener

Windows D-STAR reflector voice, text and picture client. Download the EXE from Releases; Python and a GPU are not required.

**Get started fast**

Click on "Releases" download the latest giant executable. Only for Windows PC for now.  Download the dstar hosts json file from pistar's download page and put it in the same folder as the EXE. Thanks to the PiStar folks, please don't get mad at me. 

**The optional ML decoder remains experimental; its enhancement only helps the upper bands.** It now uses the accepted 473,130-step model; expect artifacts and uneven quality, not a finished voice model.

**Settings → Audio → ML Enhanced 48kHz Decoder** defaults on and applies to the next reception or replay. Full360 step 473,130 uses 360 ms future context (about 520 ms buffering plus processing). The standard decoder remains available, with automatic fallback on ML failure.

Download `DStar_Hosts.json` from [Pi-Star Downloads](https://www.pistar.uk/downloads/) and place it beside the EXE. Use the star to save a reflector and module under **Favorites**. Right-click a completed replay recording to save it as WAV.

Use your own licensed callsign. Settings and logs are stored locally beside the application; none are supplied in this repository.

**Settings → Audio** selects a microphone and playback device, with automatic Windows-default fallback if absent. Microphone gain and a live meter help set levels. Device choices and gains are saved; Packet Loss Concealment defaults on and AMBE FEC remains enabled.

## Dashboard and PTT

The Nihon Ham Shack dashboard is the default interface. Open **Settings →
Transmission** for keyboard and Bluetooth PTT.

- **Keyboard:** Enable the global hotkey to hold **Ctrl+Shift+Space** from any
  app. To change it, choose **Custom → Record…**, press and release your shortcut,
  then save. PTT pauses while the recorder is open.
- **Bluetooth:** Select **Scan**, choose the button device, enable Bluetooth PTT,
  and save. This experimental profile uses BLE service FFE0 and FFE1 press and
  release notifications. It releases PTT if the link drops and retries the
  selected device. Choose the microphone and speakers separately under Audio.

![Reflector Listener dashboard with simulated traffic](docs/screenshots/dashboard.png)

![Transmission settings with a simulated BLE device](docs/screenshots/transmission.png)

![PTT shortcut recording prompt](docs/screenshots/shortcut-recording.png)

## Build

Windows x64, Python 3.11:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt -r requirements-bluetooth.txt pyinstaller==6.22.3
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm reflectorListen.spec
```

Bleak and the Windows Bluetooth backend, CPU PyTorch, NumPy, model weights and both native codecs are bundled in the EXE. Training data, training tools and optimizer state are excluded. Third-party notices and corresponding codec sources are under `native/vendor/`; ML provenance is under `native/ml_decoder/`.
