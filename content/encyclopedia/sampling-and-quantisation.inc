<!--meta
{"title": "Sampling and quantisation: how sound becomes numbers", "subject": "electronics", "order": 2, "updated": "2026-12-10",
 "summary": "An analogue-to-digital converter measures a voltage tens of thousands of times a second and rounds each measurement to one of a fixed set of levels. Two numbers, sample rate and bit depth, decide what survives.",
 "image": "films/how-your-phone-plays-music/sampling", "image_alt": "A smooth glowing waveform measured by evenly spaced vertical stems topped with bright points.",
 "image_note": "From How Your Phone Plays Music. Illustrative: sampling drawn as stems on a wave, with far fewer levels than real audio.",
 "film": "how-your-phone-plays-music", "related": ["perceptual-audio-compression", "class-d-amplifiers", "sound-is-a-pressure-wave"],
 "sources": [
  {"title": "MT-002: What the Nyquist Criterion Means to Your Sampled Data System Design", "publisher": "Analog Devices", "url": "https://www.analog.com/media/en/training-seminars/tutorials/MT-002.pdf"},
  {"title": "MT-001: Taking the Mystery out of the Infamous Formula, \"SNR = 6.02N + 1.76dB\"", "publisher": "Analog Devices", "url": "https://www.analog.com/media/en/training-seminars/tutorials/MT-001.pdf"},
  {"title": "Sample rate conversion", "publisher": "Android Open Source Project", "url": "https://source.android.com/docs/core/audio/src"},
  {"title": "Tutorial for MEMS microphones (AN4426)", "publisher": "STMicroelectronics", "url": "https://www.st.com/resource/en/application_note/an4426-tutorial-for-mems-microphones-stmicroelectronics.pdf"}
 ]}
-->
<p>A microphone turns sound into a voltage that rises and falls in the same shape as the pressure wave: an <em>analogue</em> of it. Computers cannot store a continuously varying shape. They store numbers. An <strong>analogue-to-digital converter</strong> (ADC) bridges the gap by doing two things over and over: it measures the voltage at regular instants (<strong>sampling</strong>) and rounds each measurement to the nearest available level (<strong>quantisation</strong>).</p>

<h2>How often: the Nyquist limit</h2>
<p>The key result, usually credited to Harry Nyquist and Claude Shannon, is that a signal containing frequencies up to some limit can be captured completely if it is sampled at <strong>more than twice</strong> that limit. Human hearing tops out around 20 kHz, so audio needs a sample rate above 40 kHz.</p>
<p>The standard rates are 44,100 samples per second (CD audio) and 48,000 (video, professional audio, and the internal rate of most phone audio systems). The odd-looking 44.1 kHz is a historical accident: early digital recordings were stored on video tape, and 44,100 was a rate that fitted both the American and European television formats.</p>

<h2>What goes wrong if you sample too slowly</h2>
<p>Sample a frequency above half the sample rate and it does not simply vanish. It masquerades as a lower frequency that was never there, an effect called <strong>aliasing</strong>. It is the audio equivalent of a car wheel appearing to spin backwards on film. To prevent it, converters put a low-pass <em>anti-aliasing</em> filter in front of the sampler to remove anything too high before it is measured.</p>

<h2>How finely: bit depth</h2>
<p>Each sample is stored as a whole number. With 16 bits there are 2<sup>16</sup> = <strong>65,536</strong> possible levels; with 24 bits, more than 16.7 million. The difference between the true voltage and the level it is rounded to is <strong>quantisation error</strong>, which can sound like noise or distortion. For a full-scale sine wave in an ideal uniform N-bit converter, counting quantisation noise across the full band up to half the sample rate, the signal-to-noise ratio is:</p>
<div class="eq">SNR ≈ 6.02 × N + 1.76 dB &nbsp;→&nbsp; 16-bit ≈ 98 dB &nbsp;·&nbsp; 24-bit ≈ 146 dB</div>
<p>When audio is reduced to a lower bit depth, engineers add a tiny amount of random noise called <strong>dither</strong>. It sounds counterintuitive, but it turns harsh distortion that tracks the music into a gentle, constant hiss that the ear ignores far more easily.</p>

<h2>The numbers add up quickly</h2>
<div class="eq">44,100 samples/s × 16 bits × 2 channels = 1,411,200 bits per second</div>
<p>That is about 10.6 megabytes for every minute of uncompressed CD-quality stereo. A three-and-a-half-minute song is roughly 18.5 million individual measurements. This is why streaming services compress audio; see <a href="{{root}}encyclopedia/computing/perceptual-audio-compression/">perceptual audio compression</a>.</p>

<h2>How real converters actually work</h2>
<p>Textbooks, and our film, draw sampling as measuring the height of a wave at evenly spaced ticks. Modern audio converters are cleverer. Most are <strong>delta-sigma</strong> designs: they sample a very coarse (often one-bit) signal millions of times a second, shape the resulting noise up and out of the audible band, and then filter and decimate the result down to 44.1 or 48 kHz. The digital microphones inside phones often do this inside the microphone package itself.</p>
<p>The same process runs in reverse on playback: a digital-to-analogue converter rebuilds the voltage, and a reconstruction filter smooths away the steps. In many phones that converter shares a chip with the amplifier; see <a href="{{root}}encyclopedia/electronics/class-d-amplifiers/">class-D amplifiers</a>.</p>
