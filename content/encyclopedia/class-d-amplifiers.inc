<!--meta
{"title": "Class-D amplifiers: music from a very fast switch", "subject": "electronics", "order": 4, "updated": "2026-12-10",
 "summary": "Many phones drive their built-in speaker with a class-D amplifier, which does not smoothly track the music. It switches its output hundreds of thousands of times a second and lets the speaker respond to the average.",
 "image": "films/how-your-phone-plays-music/amplifier", "image_alt": "A glowing amber waveform leading towards a speaker cone in the dark.",
 "image_note": "From How Your Phone Plays Music. Illustrative: switching is slowed for visibility.",
 "film": "how-your-phone-plays-music", "related": ["the-micro-speaker", "sampling-and-quantisation"],
 "sources": [
  {"title": "TAS2563 digital-input class-D smart amplifier with I/V sense", "publisher": "Texas Instruments", "url": "https://www.ti.com/product/TAS2563"},
  {"title": "LM48312 filterless class-D audio amplifier datasheet", "publisher": "Texas Instruments", "url": "https://ti.com/lit/gpn/LM48312"},
  {"title": "AN-1497: Filterless class D amplifiers (application note)", "publisher": "Texas Instruments", "url": "https://ti.com/lit/pdf/snaa034"},
  {"title": "CS35L41/42 boosted class-D amplifiers with DSP", "publisher": "Cirrus Logic", "url": "https://www.cirrus.com/products/cs35l41/"}
 ]}
-->
<p>A phone's speaker needs an amplifier that draws power from the battery without wasting it as heat in a sealed glass-and-metal slab. Some speaker amplifiers take an analogue input, while others accept digital audio directly. Many phones solve this for their built-in speaker with a <strong>class-D</strong> amplifier.</p>

<h2>Why not just amplify smoothly?</h2>
<p>Traditional linear amplifiers (class A, B and AB) make their output transistors behave like smoothly adjustable valves. That is simple and clean, but a transistor that is half-open, with both current flowing through it and voltage across it, turns a large share of the energy into heat. Class-AB amplifiers typically manage around half to two-thirds efficiency at high output.</p>

<h2>The switching trick</h2>
<p>A class-D amplifier's transistors spend most of each cycle fully on (current flows, almost no voltage across them) or fully off (voltage across them, no current), and in both states very little power is lost. The output therefore flips rapidly between high and low. In a bridged pulse-width-modulation (PWM) amplifier such as the LM48312, the music is encoded in <em>how long</em> each output stays high in each tiny cycle. A positive audio swing lengthens the pulses on one output and shortens them on the other; a negative swing reverses the pattern. The difference between the two outputs drives the speaker.</p>
<p>The switching is fast. Classic phone class-D chips switch at around 300 kHz, and modern designs reach the low megahertz, far above anything audible. Efficiencies above 80 per cent are typical at useful output levels.</p>

<h2>Letting the speaker do the smoothing</h2>
<p>Why does the speaker not simply click in time with the switching? Two reasons. Its voice coil is an inductor, which resists rapid changes in current, and its moving parts have mass, so they cannot reverse hundreds of thousands of times a second. The speaker effectively responds only to the <em>average</em> of the pulses, which follows the music. Many phone amplifiers are therefore <strong>filterless</strong>: they rely on the speaker itself instead of a separate smoothing filter.</p>

<h2>Smart amplifiers</h2>
<p>Phone speakers are tiny and easily damaged, yet people want them loud. Some phone speaker amplifiers are <strong>smart amplifiers</strong>: they estimate the coil's temperature and how far the diaphragm is moving from the voltage and current at the speaker, and limit the drive just enough to stay safe. Texas Instruments' TAS2563 is one example. It accepts digital audio directly and runs an internal boost converter; in its January 2024 datasheet, TI's headline figure is 5 watts into 8 ohms from a 3.6-volt supply at 1% THD+N, and a detailed table gives 5 W at 0.03% THD+N with the internal boost, a 1 kHz tone and an 8-ohm plus 33 µH load. Average power while playing music depends on the programme and the volume.</p>
<p>Because chips like this accept digital audio, the digital-to-analogue conversion and the amplifier often share one package. Phones differ in exactly where these functions live.</p>
