<!--meta
{"title": "Inside a lithium-ion cell", "subject": "energy", "order": 9, "updated": "2026-12-10",
 "summary": "Charging a lithium-ion battery stores energy by moving lithium ions from one electrode material into the other. During discharge the ions move back through the electrolyte, while the electrons that balance them travel through your device. This example pairs graphite with a layered metal oxide; other cells use different electrode structures.",
 "image": "demos/battery-cell", "image_alt": "Schematic cross-section of a battery cell with graphite layers, a separator, an oxide cathode and glowing ions.",
 "image_note": "From the Invisium interactive demo. A schematic cross-section, not to scale.",
 "demo": "battery-cell", "related": ["gear-ratios"],
 "sources": [
  {"title": "The Nobel Prize in Chemistry 2019: Popular information", "publisher": "NobelPrize.org", "url": "https://www.nobelprize.org/prizes/chemistry/2019/popular-information/"},
  {"title": "The Li-Ion Rechargeable Battery: A Perspective (Goodenough & Park, J. Am. Chem. Soc. 135, 1167–1176, 2013)", "publisher": "American Chemical Society", "url": "https://doi.org/10.1021/ja3091438"},
  {"title": "How Lithium-ion Batteries Work (archived copy)", "publisher": "US Department of Energy, Office of Energy Efficiency and Renewable Energy", "url": "http://web.archive.org/web/20230228220113/https://www.energy.gov/eere/articles/how-does-lithium-ion-battery-work"},
  {"title": "Lithium-Ion Battery", "publisher": "Clean Energy Institute, University of Washington", "url": "https://www.cei.washington.edu/research/energy-storage/lithium-ion-battery/"}
 ]}
-->
<p>Phones, laptops, power tools and electric cars all run on the same basic idea, recognised by the 2019 Nobel Prize in Chemistry awarded to John Goodenough, Stanley Whittingham and Akira Yoshino: store energy by moving lithium ions from one material into another, and make the electrons take the long way round.</p>

<h2>The four parts</h2>
<ul>
<li><strong>Anode</strong> (negative electrode during discharge): usually graphite, a form of carbon built from stacked sheets. Lithium can slip between the sheets, a process called <em>intercalation</em>.</li>
<li><strong>Cathode</strong> (positive electrode): a lithium metal oxide or phosphate with its own layered or tunnelled structure, such as lithium cobalt oxide, nickel-manganese-cobalt oxides or lithium iron phosphate.</li>
<li><strong>Electrolyte</strong>: a lithium salt dissolved in organic solvents. It carries lithium ions but does not conduct electrons.</li>
<li><strong>Separator</strong>: a thin porous polymer film that keeps the electrodes from touching. Ions pass through its pores; electrons cannot.</li>
</ul>
<p>Thin metal foils, copper on the anode side and aluminium on the cathode side, collect the current and connect to the outside world.</p>

<h2>Discharging: the downhill journey</h2>
<p>A charged cell has much of its lithium packed into the graphite. Lithium is more stable in the cathode material, so when a circuit is connected, lithium ions leave the graphite, cross the electrolyte and the separator, and settle into the cathode. Each one leaves an electron behind. The separator blocks those electrons, so they flow out through the external circuit, through your phone, and into the cathode, where they reduce the oxide host and balance the charge as lithium enters its structure. That flow of electrons is the current that powers the device.</p>

<h2>Charging: pushing it back uphill</h2>
<p>A charger applies a higher voltage that drives the process in reverse: electrons are pushed back to the anode and lithium ions are pulled out of the cathode and back between the graphite sheets. The energy is stored in that less stable arrangement, ready to be released.</p>

<h2>The layer that makes it work</h2>
<p>On the very first charge, a little electrolyte reacts at the graphite surface and forms a thin film called the <strong>solid electrolyte interphase</strong> (SEI). It sounds like a defect, but it is essential: it lets lithium ions through while stopping the electrolyte from continuing to break down. Much of battery engineering is about keeping this layer stable over thousands of cycles. Goodenough and Park describe why an electrolyte must stay stable across the cell's operating voltage, and how such passivating layers extend that range.</p>

<h2>Why fast charging is hard</h2>
<p>Ions must not only cross the electrolyte but also squeeze into the graphite. At high charging currents, especially in a cold or nearly full cell, lithium can arrive faster than the graphite can accept it. Lithium can then deposit as metal on the anode surface, called <strong>lithium plating</strong>. Some plated lithium can return to circulation, but lithium that reacts with the electrolyte or loses electrical contact reduces usable capacity permanently, and extensive deposits can threaten the separator. Battery management systems therefore limit charging current depending on temperature and state of charge, which is why charging slows as a battery fills.</p>

<h2>Try it</h2>
<p>In the <a href="{{root}}interactive/battery-cell/">battery cell demo</a>, switch between charging and discharging and turn up the current to see when the warning about plating appears.</p>
