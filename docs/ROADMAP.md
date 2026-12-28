# PataPlug Wi-Fi roadmap

## Native sharing foundation
- [x] Windows desktop app with live adapter and internet diagnostics.
- [x] Windows hotspot start/stop requests through the native Windows tethering API.
- [x] Windows hotspot state and connected-client count when Windows exposes them.
- [x] Android live network validation, transport and local-address diagnostics.
- [x] Android shortcut to the official system hotspot controls.
- [x] Automated Windows and Android release builds.

## Advanced capabilities in development
- [ ] QR-based Wi-Fi join cards with secure handling of hotspot credentials.
- [ ] Per-device live usage and pause/block controls where the OS exposes supported APIs.
- [ ] Session history, traffic charts, data caps and alerts.
- [ ] Network quality tests, adapter compatibility checks and troubleshooting.
- [ ] Windows/Android cross-device remote dashboard and secure device pairing.
- [ ] Signed Windows installer and signed Android release APK.

## Platform truth
Windows hotspot control uses the supported Windows tethering API and may be unavailable because of adapter, driver, Windows policy or upstream connection limitations. Android restricts direct hotspot activation and client controls to system/privileged apps on many devices, so PataPlug opens Android's official controls instead of claiming to control features the app is not permitted to access.

## Network and user safety
PataPlug shares only connections the user is authorized to use and where tethering is permitted. It does not crack Wi-Fi passwords, capture credentials, bypass captive portals or paid access, evade provider limits, or spoof device identities.