# MicUplink Virtual Audio · x64 development build

**XMON4U** · 1.1.0.0 · Unsigned development files only

This source targets Windows 10 build 19041 or later. It has not been loaded into the Windows kernel. A local build produces a CAB that includes symbols for a future Microsoft submission. It is not an installer. Keep debug symbols private because they can contain local source paths.

## Implementation

The Windows driver pairs a render endpoint with a microphone capture endpoint. Audio travels through a 60 ms maximum FIFO in memory. It uses stereo 48 kHz PCM16. The MicUplink development client duplicates its mono signal onto both channels. Underflow yields silence. The oldest data expires on overflow and queued audio is cleared when a stream starts or stops. Only select the render device for the MicUplink sender. Other sound sent to the same endpoint would also be audible on the virtual microphone.

The driver is based on Microsoft's [SimpleAudioSample](https://github.com/microsoft/Windows-driver-samples/tree/bc620750290b6bd463a8168ade5e54255ab9cac7/audio/simpleaudiosample). The sources under [driver/](driver/) use the [Microsoft Public License](driver/LICENSE). XMON4U adapted the sample for 16-bit capture, replaced the test tone and disk writer with a memory queue, and added the MicUplink device names and build scripts. The app retains its [original license](LICENSE).

## Local checks

- Built the native x64 SYS, INF, PDB and unsigned CAT. INFVerif /w, ApiValidator and Inf2Cat passed. CAB round-trip hash checks passed.
- Verified imported names against the host Windows 10 build 19045 system modules. This checks symbol availability only.
- The host test uses the driver's bridge.h with simulated timestamps and locks. It covers 20,000 randomized buffer operations plus rollover, timing out and silence. It does not test kernel scheduling, hardware or concurrent calls.
- No live device was available. Kernel load, actual audio latency, NVIDIA Broadcast routing, sleep/resume and HLK remain unverified.

## Developer workflow

Build on x64 Windows with PowerShell 7.4+, Visual Studio 2022 C++ x64 tools, Windows SDK 10.0.26100.0 and Python 3. The following steps run the buffer and package checks without installing a device. Start in a fresh checkout.

~~~powershell
python -m pip install pefile==2024.8.26
$version = '10.0.26100.2161'
$feed = 'https://api.nuget.org/v3-flatcontainer/microsoft.windows.wdk.x64'
Invoke-WebRequest "$feed/$version/microsoft.windows.wdk.x64.$version.nupkg" -OutFile wdk.zip
if ((Get-FileHash wdk.zip).Hash -ne '66DEF7A3EC39918464CC8955BBC1965FE0C2404755FE5D476E9A6BB953832F9F') { throw 'WDK hash mismatch' }
Expand-Archive wdk.zip -DestinationPath wdk
./driver-build.ps1
~~~

The output is **dist/MicUplink-Unsigned.cab**. Keep it local. See the [signing requirements](https://learn.microsoft.com/windows-hardware/drivers/dashboard/code-signing-reqs) and [attestation submission instructions](https://learn.microsoft.com/windows-hardware/drivers/dashboard/code-signing-attestation). The CAB is unsigned and has not been submitted. A registered EV certificate and Hardware Partner Center access are required for the submission path.

## Remaining validation

After receiving an approved Microsoft-signed package, verify it with ./driver-check.ps1 -DriverPath "path-to-signed-folder". The optional -Install switch requires an administrator console. It would create or update ROOT\\MicUplink on an isolated test PC. The installation path is untested. Keep Windows security settings enabled.

With the sender closed and no live recording or meeting active, run python driver-loopback.py with numpy and sounddevice installed. It sends a quiet 997 Hz test tone followed by silence to the MicUplink device pair only. To test a phone, use the matching development client with MicUplink virtual microphone enabled. Select MicUplink as the input in NVIDIA Broadcast. Verify a speech recording there with Record off in MicUplink. Do not distribute this build as a working driver.
