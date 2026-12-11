<!--meta
{"title": "Perceptual audio compression", "subject": "computing", "order": 3, "updated": "2026-12-10",
 "summary": "Lossy streaming codecs such as AAC and Opus reduce the audio bitrate by discarding detail their encoder judges unlikely to be heard, using a model of human hearing.",
 "image": "films/how-your-phone-plays-music/compression", "image_alt": "A landscape of tall translucent columns representing frequencies, with smaller columns dissolving away.",
 "image_note": "From How Your Phone Plays Music. A metaphor based on one transform-coding example: many music encoders work on short blocks and many frequency bands; Opus can also use linear prediction and frames up to 60 ms.",
 "film": "how-your-phone-plays-music", "related": ["sampling-and-quantisation", "bluetooth-audio", "how-the-ear-hears"],
 "sources": [
  {"title": "RFC 6716: Definition of the Opus Audio Codec", "publisher": "IETF", "url": "https://www.rfc-editor.org/rfc/rfc6716"},
  {"title": "Audio quality", "publisher": "Spotify Support", "url": "https://support.spotify.com/us/article/audio-quality/"},
  {"title": "Change your audio quality settings", "publisher": "YouTube Music Help", "url": "https://support.google.com/youtubemusic/answer/9076559"},
  {"title": "About lossless audio in Apple Music", "publisher": "Apple Support", "url": "https://support.apple.com/en-us/118295"},
  {"title": "HLS Authoring Specification for Apple Devices", "publisher": "Apple Developer", "url": "https://developer.apple.com/documentation/http-live-streaming/hls-authoring-specification-for-apple-devices"},
  {"title": "Psychoacoustics: Facts and Models, 3rd ed. (Fastl & Zwicker, 2007)", "publisher": "Springer", "url": "https://doi.org/10.1007/978-3-540-68888-4"}
 ]}
-->
<p>Uncompressed CD-quality stereo needs 1,411 kilobits every second. Streaming music typically arrives at somewhere between about 96 and 320 kilobits per second. At 256 kbit/s, a common high-quality tier, the stream carries about 18%, roughly <strong>one fifth</strong>, of the audio data of 16-bit, 44.1 kHz stereo. Whether someone can hear a difference depends on the encoder, the passage, the listener and the playback conditions. So how can so much be discarded?</p>

<h2>Two kinds of compression</h2>
<p><strong>Lossless</strong> codecs such as FLAC and ALAC work like a zip file for audio. They find redundancy and pack it more efficiently, and on playback they unpack to exactly the original numbers, bit for bit. They usually shrink music to around half its size.</p>
<p><strong>Lossy</strong> codecs, such as MP3, AAC, Vorbis and Opus, go much further by throwing information away permanently. The trick is choosing what to throw away.</p>

<h2>Listening with a model of the ear</h2>
<p>Many music encoders chop the audio into short, overlapping blocks, a few milliseconds to a few tens of milliseconds long, and convert each one into its component frequencies, usually with a transform called the <strong>modified discrete cosine transform</strong> (MDCT). (Opus can also use linear prediction for speech, or combine both approaches.) The encoder then consults a <strong>psychoacoustic model</strong>, a mathematical description of what human hearing can and cannot pick out:</p>
<ul>
<li><strong>The threshold of hearing.</strong> Some components are simply too quiet to hear at their frequency.</li>
<li><strong>Simultaneous masking.</strong> A loud sound makes nearby, quieter frequencies much harder to hear. A quiet tone sitting inside louder noise near the same pitch can become almost impossible to pick out.</li>
<li><strong>Temporal masking.</strong> A loud sound also hides quieter sounds that occur just after it, and even very briefly before it.</li>
</ul>
<p>Bits are then spent where the model says the ear will notice, and withheld where it says the ear will not. The result is not a perfect copy. It is a copy designed to <em>sound</em> the same.</p>

<h2>When it fails</h2>
<p>Push the bitrate low enough and the model runs out of room. The typical damage is a swirly, watery quality in cymbals and reverb, smeared attacks on percussion, and a loss of high-frequency air. In our film, a phrase encoded at 32 kbit/s demonstrates the kind of damage that heavy compression causes; the exact artefacts depend on the encoder and the music.</p>

<h2>Delivering it</h2>
<p>Streaming apps typically download audio in chunks a few seconds long. Apple, for example, recommends six-second segments for its HTTP Live Streaming format. Each chunk travels as many much smaller network packets. Players that support adaptive streaming can switch to a smaller version of the next chunk when the connection weakens. Which services use which codecs and segment lengths varies and is not always documented, so treat specific claims about a given app with care.</p>

<h2>A second round of loss</h2>
<p>If you listen on wireless earbuds, the phone commonly decodes the stream and then <em>re-encodes</em> it with a Bluetooth codec before transmitting it. If the source was lossy and the Bluetooth codec is lossy, that is a second lossy step. See <a href="{{root}}encyclopedia/computing/bluetooth-audio/">Bluetooth audio</a>.</p>
