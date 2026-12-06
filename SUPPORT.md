# LanShare troubleshooting

This guide covers LanShare with voice calls and Watch Together, distributed by `aaaasss18` for Windows, Android and iPhone. The similarly named LAN Share by `abdularis` is a separate file-transfer application. [LAN Share by abdularis](https://github.com/abdularis/LAN-Share)

## The device or room does not appear

Put both devices on the same local network. Guest Wi-Fi and client isolation can block devices from reaching each other. On iPhone, check that LanShare has Local Network permission. A LanShare invitation can also identify an address when discovery is unavailable.

## Voice or shared playback

Joining voice, ending a call and leaving Watch Together are separate actions. Ending playback on your device leaves the other viewer's playback running. Ending the call closes the direct connection.

## Android cannot install the APK

The download is for ARM64. To update an existing installation, Android requires the same package identity and signing key. [Android update requirements](https://developer.android.com/google/play/app-updates)

## iPhone cannot install the IPA

The public IPA is unsigned. Use your own signing identity and a provisioning profile that allows the installation on your device. [Apple Ad Hoc profiles](https://developer.apple.com/help/account/provisioning-profiles/create-an-ad-hoc-provisioning-profile/)

For a public issue, include the platform, app version and reproduction steps. Remove personal names, IP addresses, invitation codes and any unrelated messages from shared logs.
