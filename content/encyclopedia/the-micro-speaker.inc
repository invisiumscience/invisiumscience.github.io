<!--meta
{"title": "The micro-speaker", "subject": "electronics", "order": 5, "updated": "2026-12-10",
 "summary": "A moving-coil phone speaker module is a coil, a magnet and a diaphragm, often with a small sealed chamber behind it (one patented design specifies under a cubic centimetre). The same physics as a concert loudspeaker, squeezed to the size of a fingernail, with predictable consequences for bass.",
 "image": "films/how-your-phone-plays-music/speaker", "image_alt": "A cut-away rectangular micro-speaker module glowing amber inside its housing.",
 "image_note": "From How Your Phone Plays Music. A generic micro-speaker, cut away; diaphragm movement is exaggerated many times over.",
 "film": "how-your-phone-plays-music", "related": ["class-d-amplifiers", "sound-is-a-pressure-wave"],
 "og_image": "films/how-your-phone-plays-music/speaker-og.jpg",
 "sources": [
  {"title": "Magnetic force on a current-carrying wire", "publisher": "HyperPhysics, Georgia State University", "url": "http://hyperphysics.gsu.edu/hbase/magnetic/magfor.html"},
  {"title": "US Patent 9,961,447 (micro-speaker enclosure and back volume)", "publisher": "USPTO", "url": "https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9961447"},
  {"title": "US Patent 10,667,028 (micro-speaker module)", "publisher": "USPTO", "url": "https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10667028"},
  {"title": "TAS2563 smart amplifier: speaker protection", "publisher": "Texas Instruments", "url": "https://www.ti.com/product/TAS2563"}
 ]}
-->
<p>Strip a phone speaker module down and you find the same three parts as in any moving-coil loudspeaker: a <strong>voice coil</strong> of fine wire, a <strong>permanent magnet</strong> (usually neodymium-iron-boron) with steel pieces that concentrate its field into a narrow gap, and a light <strong>diaphragm</strong> attached to the coil and held by a flexible surround.</p>

<h2>Electricity becomes motion</h2>
<p>A wire carrying current in a magnetic field feels a force. For the coil sitting in the magnet's gap:</p>
<div class="eq">F = B × I × L</div>
<p>Here B is the magnetic flux density, I the current and L the length of wire inside the gap. As an illustration (not a measured device): 1 tesla, 0.3 amps and a metre of wire in the gap give a force of 0.3 newtons. When the amplifier's current alternates, the force alternates, and the coil and diaphragm push and pull the air in step with the music. A dynamic microphone is the same machine run backwards.</p>

<h2>The box matters as much as the driver</h2>
<p>In a typical design, the diaphragm radiates through an opening and compresses the air in a sealed chamber behind it, the <strong>back volume</strong>; one patented design specifies a back chamber below one cubic centimetre. A small trapped volume acts as a stiff spring, which raises the speaker's natural resonance. Patent literature describes conventional micro-speaker resonances from several hundred hertz to around a kilohertz. In a simple sealed-box model at constant drive voltage, output falls about 12 decibels for every halving of frequency well below resonance; ports, equalisation and protection can change the measured response.</p>

<h2>Why phones sound thin</h2>
<p>There is a deeper limit too. For a fixed-area, acoustically small diaphragm in a baffle (behaving like a simple point source), producing the same sound pressure at a fixed far-field point at half the frequency takes about four times the excursion (movement grows with one over the frequency squared). A diaphragm the size of a fingernail, able to travel only a fraction of a millimetre, simply cannot displace enough air to make deep bass loudly. Designers lean on the smart amplifier to push the driver right up to its safe limits, and on signal processing that emphasises the upper harmonics of bass notes so the brain infers the fundamental.</p>

<h2>What the film simplifies</h2>
<p>The film shows a generic cut-away module with its movement greatly exaggerated. Real phone speaker modules are often rectangular and may use acoustic ports; their shapes, sizes and excursion limits vary by design, and we do not quote dimensions for any specific part.</p>
