# Third-party software

LanShare uses Qt 6.10.3. The Windows and Android builds load the Qt libraries dynamically. The iPhone release includes a matching relink archive with its application objects and instructions. [Corresponding Qt source](https://download.qt.io/official_releases/qt/6.10/6.10.3/single/qt-everywhere-src-6.10.3.tar.xz) · [Qt licensing information](https://doc.qt.io/qt-6/lgpl.html)

The Windows installer includes the component notices for GStreamer, mpv, Node.js, Qt and ViGEmClient. See the installed `licenses` directory. Windows 2.1 also includes [Vosk 0.3.45](https://github.com/alphacep/vosk-api) and the [Russian and US English small models](https://alphacephei.com/vosk/models) for offline transcription. The Apache 2.0, GCC runtime exception and winpthreads notices are under `tools/speech`.

Android includes [Chaquopy 17.2.0 and its Python runtime](https://github.com/chaquo/chaquopy/tree/17.2.0), [yt-dlp 2026.11.23](https://github.com/yt-dlp/yt-dlp/tree/2026.11.23), [OpenSSL](https://github.com/openssl/openssl) and [WebRTC Android](https://webrtc.googlesource.com/src/). iPhone includes [WebRTC 158.0.0](https://github.com/stasel/WebRTC/releases/tag/158.0.0) and [OpenSSL 3.5.10](https://github.com/openssl/openssl/releases/tag/openssl-3.5.10).
