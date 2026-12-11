<!--meta
{"title": "Bluetooth audio: cutting the cord", "subject": "computing", "order": 7, "updated": "2026-12-10",
 "summary": "Wireless earbuds usually do not receive the stream your phone downloaded. The phone commonly decodes it, re-encodes it with a Bluetooth codec, and sends it by radio to a converter and amplifier inside each earbud.",
 "image": "films/how-your-phone-plays-music/bluetooth", "image_alt": "Glowing data capsules travelling through darkness towards an earbud.",
 "image_note": "From How Your Phone Plays Music. Illustrative: the radio link drawn as travelling capsules.",
 "film": "how-your-phone-plays-music", "related": ["perceptual-audio-compression", "class-d-amplifiers"],
 "sources": [
  {"title": "Bluetooth technology overview", "publisher": "Bluetooth SIG", "url": "https://www.bluetooth.com/learn-about-bluetooth/tech-overview/"},
  {"title": "A Technical Overview of LC3", "publisher": "Bluetooth SIG", "url": "https://www.bluetooth.com/blog/a-technical-overview-of-lc3/"},
  {"title": "LDAC", "publisher": "Sony", "url": "https://www.sony.co.jp/en/Products/LDAC/"},
  {"title": "About lossless audio in Apple Music", "publisher": "Apple Support", "url": "https://support.apple.com/en-us/118295"},
  {"title": "Qualcomm adds Bluetooth lossless audio technology to Snapdragon Sound", "publisher": "Qualcomm", "url": "https://www.qualcomm.com/news/releases/2021/09/qualcomm-adds-bluetooth-lossless-audio-technology-snapdragon-sound"},
  {"title": "Headphone latency measurements", "publisher": "RTINGS.com", "url": "https://www.rtings.com/headphones/learn/latency"},
  {"title": "Android Bluetooth latency tests", "publisher": "SoundGuys", "url": "https://soundguys.com/android-bluetooth-latency-22732"}
 ]}
-->
<p>With wired headphones, the phone (or a small USB-C adapter) does all the work: it converts the digital audio to a voltage, amplifies it, and copper carries that voltage to the earpieces. Wireless earbuds move most of that job into your ear.</p>

<h2>Decode, mix, re-encode</h2>
<p>On a common playback path, when you stream a song to earbuds, the phone first decodes the compressed stream back into raw samples, mixes in any system sounds, and sets the volume. Then it encodes the audio <em>again</em> with a Bluetooth codec and transmits it on the 2.4 GHz radio band. Each earbud contains its own radio, decoder, digital-to-analogue converter, amplifier and tiny driver.</p>

<h2>Codecs and bitrates</h2>
<table>
<thead><tr><th>Codec</th><th>Typical bitrate</th><th>Notes</th></tr></thead>
<tbody>
<tr><td>SBC</td><td>≈ 328 kbit/s (44.1 kHz)</td><td>Required baseline codec for Classic Bluetooth A2DP; about 328 kbit/s is one high-quality 44.1 kHz joint-stereo setting</td></tr>
<tr><td>AAC</td><td>≈ 256 kbit/s</td><td>Device-dependent; widely used by Apple devices</td></tr>
<tr><td>LDAC</td><td>330 / 660 / 990 kbit/s at 48 or 96 kHz; 303 / 606 / 909 kbit/s at 44.1 or 88.2 kHz</td><td>Sony's higher-bitrate codec</td></tr>
<tr><td>LC3</td><td>varies</td><td>LE Audio codec; Bluetooth SIG tests found it at 160 kbit/s rated above SBC at 345 kbit/s</td></tr>
</tbody></table>
<p>Figures are typical published values, not guarantees for any given phone or pair of earbuds.</p>

<h2>Often lossy, twice</h2>
<p>When the source stream is lossy already and the Bluetooth codec is lossy too, the link adds a second lossy encode on top. SBC and Apple's AAC Bluetooth path are lossy even with a lossless source. Some compatible device pairs support a lossless mode when the source format and radio conditions permit it.</p>

<h2>The delay you sometimes notice</h2>
<p>Encoding, transmitting, buffering against radio dropouts and decoding all take time. Measurements of classic Bluetooth audio commonly find delays of a tenth to a third of a second, varying widely by device and codec. That is longer than sound takes to cross a large concert hall, and it is why video apps deliberately delay the picture to keep lips in sync. Newer LE Audio and gaming modes are designed to reduce it.</p>
