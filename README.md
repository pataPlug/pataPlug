# PataPlug Wi-Fi

PataPlug Wi-Fi is a cross-platform, permission-respecting internet-sharing toolkit for Windows and Android. It helps people manage a hotspot, inspect connected devices, monitor usage, create QR join cards, and understand the capabilities and restrictions of their hardware and network provider.

## Project status

This repository is the new Wi-Fi-only product. The first implementation establishes native Windows and Android app foundations plus automated release builds. Features are reported as available only when the platform confirms support. The Android app uses the system tethering settings because ordinary third-party apps cannot silently enable or control every hotspot feature on all Android versions. Windows support is being implemented against supported Windows networking APIs; it does not fake a successful start.

## Apps

- `windows/`: .NET 8 Windows desktop app.
- `android/`: Kotlin Android app.
- `.github/workflows/`: Windows and Android build pipelines.

## Build

### Windows
Install .NET 8 SDK and build on Windows:
```powershell
dotnet build windows/PataPlug.WiFi.sln -c Release
```

### Android
Install JDK 17 and Android SDK:
```bash
cd android
./gradlew assembleDebug
```

GitHub Actions builds Windows and Android artifacts on pushes and tags.

## Network and legal boundaries

PataPlug Wi-Fi shares only connections the user is authorized to use, and only when the operating system, device hardware, subscription and network provider permit tethering. It does not crack Wi-Fi passwords, capture credentials, bypass captive portals or paid access, evade device limits, or spoof device identities. For paid/guest Wi-Fi, sign in through the provider's official portal first and follow its sharing rules.

## Platform limitations

- Android hotspot control is restricted by Android version, manufacturer firmware and privileged permissions. On ordinary phones, PataPlug opens the system hotspot panel and guides the user; it never claims that the hotspot started unless the platform confirms it.
- Windows hotspot availability depends on supported adapters, drivers, Windows version and system policy.
- Wi-Fi client + hotspot concurrency is hardware/driver dependent.
