<p align="center"><img src="MicUplink.png" width="88" alt="MicUplink microphone logo"></p>

# MicUplink · Android microphone for Windows

Record voiceovers on your PC using your Android phone as a wireless microphone. MicUplink streams 48 kHz, 16-bit mono PCM over your local network and saves WAV files on Windows. No account, subscription or recording time limit.

**Developed by [XMON4U](https://github.com/Xmon4u)** · [Latest release](https://github.com/Xmon4u/MicUplink/releases/latest) · [Report an issue](https://github.com/Xmon4u/MicUplink/issues)

> [!IMPORTANT]
> **Experimental driver source · driver-dev**
> The Windows virtual microphone is unsigned and has not been tested in Discord or NVIDIA Broadcast. The downloads below provide the stable WAV recorder. See [driver development and test results](DRIVER.md).

## Stable recorder downloads

| Device | Choose a download |
| --- | --- |
| Android 10+ | [Signed APK](https://github.com/Xmon4u/MicUplink/releases/latest/download/MicUplink.apk) |
| Windows 10/11 x64 | [Setup EXE](https://github.com/Xmon4u/MicUplink/releases/latest/download/MicUplink-Setup.exe) or [standalone EXE](https://github.com/Xmon4u/MicUplink/releases/latest/download/MicUplink.exe) |

Install the APK and choose one Windows download. Windows binaries are unsigned. Compare the SHA-256 hashes against the release checksums. The installer adds a Start menu shortcut and an optional desktop shortcut.

Use Wi-Fi or USB tethering for narration, podcasts and YouTube movie recaps. Pair by QR or enter the IP and key manually. Import the saved WAV into Audacity for editing. MicUplink does not install a virtual microphone driver.

## Recordings and credit

New files start at MicUplink Record 001.wav and follow the highest remaining number. Play last also recognizes legacy Take files.

The Windows driver sources in [driver/](driver/) are covered by the [Microsoft Public License](driver/LICENSE). The following terms apply to the MicUplink app.

Use and modify MicUplink for free. Keep visible credit to XMON4U and include the [MicUplink Attribution License](LICENSE) with copies. This is a custom license. Recordings require no credit.

## Record
1. Connect both devices to the same trusted network. On Windows choose Pair → Show QR code. On Android choose Pair → Scan PC QR code. Verify the PC address and confirm Pair & start. Camera access is optional for manual setup. QR codes expire after two minutes. Keep the code private. If you have multiple network adapters, select the address reachable from the phone.
2. Alternatively, start the Android microphone, tap Pair → Manual and enter the phone IPv4 and key in the Windows Pair dialog. Keep your key private. Windows remembers it for your account.
3. Set gain while speaking. Aim for peaks around −12 to −6 dBFS. Press Record, then Stop. Space also toggles recording. Use the arrow keys to change gain.
4. Play last previews the WAV. Recordings opens the Music/MicUplink folder in your Windows user profile. Stop the phone microphone when finished.

### Recording controls
Pause or resume the same file with P or the Pause button. The Windows timer counts saved sound. The Android timer counts the whole live connection, including pauses. Pause does not disable your phone microphone.
Settings offers an optional 80 Hz low cut for rumble. Monitoring is off on launch. Use headphones, select your playback device and start at low volume. Choose 40, 80, 160 or 240 ms of monitor buffering. Total delay also includes transport and sound hardware. The monitor volume and queue never affect the saved take. Turn monitoring off before unplugging headphones.
Gain and filter preferences persist on this PC. The dot on Settings indicates low cut or monitoring is active.
Run python checks.py after installing the requirements to check filter response, bypass and monitor buffering.

### Connections
Wi-Fi and wired Ethernet can share a router. USB tethering or Bluetooth PAN can also provide a local IP network. Use the address of the active interface. Bluetooth performance depends on available bandwidth. Tethering can use mobile data. No ADB is needed.

The recorder writes 48 kHz mono PCM at 16 bits. A network interruption closes the current take. Start a new recording after reconnecting. Ten-hour takes roll over to a new file. Allow about 346 MB per hour. This is a recorder, not a system virtual microphone driver.

### Build on Windows
After building the Windows EXE, compile Setup.iss with Inno Setup 6.7 for the installer.
Run commands in this directory with PowerShell 7. Use a clean working copy.
- Windows: Python with Tk. Run python -m pip install -r requirements.txt then ./windows.ps1. Output is dist/MicUplink.exe.
- Android: JDK 21, Android SDK platform 36, build tools 36.0.0. Set ANDROID_HOME to the SDK root. Run ./build.ps1. Output is MicUplink.apk. A personal signing key is generated under your Windows profile. Back it up privately. Never commit signing keys or pairing credentials.
- Existing ClearTake users keep the same Android application ID and signing identity for upgrades. Windows reads the prior pairing if available. Earlier recordings stay in Music/ClearTake.
- Icons are included. Run python brand.py on Windows with Segoe UI installed to regenerate the assets.


### Reconnecting
After the first connection start the phone microphone and open the receiver. Windows retries the saved IP automatically. Pair again if the IP changes. Keep the microphone service running when minimizing. Force-stop and reboot require a manual start. If inbound QR pairing is blocked use Manual. Audio requires TCP port 38462 on the phone.
### QR dependencies
ZXing core 3.5.3, Copyright ZXing authors (Apache 2.0, see ZXing-LICENSE.txt). Python qrcode 8.3.1 (see qrcode-LICENSE.txt). Camera frames are decoded on the phone.

### Screen-off streaming on Android 1.0.1
Start the microphone while unlocked. Wait for Live before locking. The service holds CPU and Wi-Fi locks while enabled and closes stalled links to let Windows reconnect. Stop the microphone when finished to conserve battery. If the phone suspends streaming, allow unrestricted battery usage for MicUplink in Android app settings. Device policies can still interrupt audio. This setting is specific to each installation.
