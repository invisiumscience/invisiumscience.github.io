<!--meta
{"title": "Gear ratios: trading speed for torque", "subject": "robotics", "order": 8, "updated": "2026-12-10",
 "summary": "A gearbox cannot create power. It exchanges speed for torque. That trade is why many robot joints use reduction gears, and why some designers choose a smaller reduction when a joint must yield easily to an outside force.",
 "image": "demos/gear-ratio", "image_alt": "Two meshing metal spur gears on a dark stage, a small gold-rimmed driver and a larger driven gear.",
 "image_note": "From the Invisium interactive demo. Two idealised spur gears, not a specific product.",
 "demo": "gear-ratio", "related": ["how-robots-balance", "inside-a-lithium-ion-cell"],
 "sources": [
  {"title": "10.8 Work and Power for Rotational Motion, University Physics Volume 1", "publisher": "OpenStax, Rice University", "url": "https://openstax.org/books/university-physics-volume-1/pages/10-8-work-and-power-for-rotational-motion"},
  {"title": "MAE 3: Gear Ratios", "publisher": "UC San Diego, Department of Mechanical and Aerospace Engineering", "url": "https://mae3.eng.ucsd.edu/machine-design/gear-ratios"}
 ]}
-->
<p>Electric motors are good at spinning fast and bad at pushing hard. A small motor might turn several thousand times a minute while producing only a fraction of a newton-metre of torque. A robot's elbow needs almost the opposite: slow, controlled movement with enough force to lift something. Gears reconcile the two.</p>

<h2>Teeth set the ratio</h2>
<p>When two gears mesh, each tooth on the driver advances the driven gear by one tooth. Their imaginary <strong>pitch circles</strong> roll together at the same tangential speed, so a gear with three times as many teeth must turn three times more slowly. The <strong>gear ratio</strong> is the number of teeth on the driven gear divided by the number on the driving gear:</p>
<div class="eq">ratio = N<sub>driven</sub> / N<sub>driver</sub> &nbsp;·&nbsp; ω<sub>out</sub> = ω<sub>in</sub> / ratio</div>
<p>Two external gears turn in opposite directions, which is why the driven gear in our demo spins the other way. (An internal gear, with teeth on the inside of a ring, keeps the same direction.)</p>

<h2>Power is conserved, so torque rises</h2>
<p>The mechanical power carried by a rotating shaft is its torque multiplied by its angular speed:</p>
<div class="eq">P = τ × ω</div>
<p>An ideal gear pair cannot add or remove power, so if the speed falls by a factor of three, the torque must rise by the same factor. Real gears lose a little energy to friction in the mesh and the bearings, so in practice:</p>
<div class="eq">τ<sub>out</sub> ≈ τ<sub>in</sub> × ratio × efficiency</div>
<p>A well-made spur gear pair can be very efficient, but losses add up as stages multiply, and some compact high-ratio designs are noticeably less efficient than a simple pair.</p>

<h2>When a large reduction helps</h2>
<p>Many electric motors reach their best efficiency and power density at relatively high speed, depending on the motor and its operating point, and making a motor stronger at low speed mostly means making it heavier. One common design choice is therefore to pair a small, fast motor with a large reduction, often in several stages or in compact designs such as planetary, harmonic (strain-wave) or cycloidal gearboxes. Linear joints use screw mechanisms such as ball screws and roller screws, which convert rotation into a slow, forceful push by the same trade.</p>

<h2>The price of a big ratio</h2>
<p>Reduction is not free. High ratios multiply the motor's own inertia as felt at the joint, making the limb harder to move quickly and less forgiving if it hits something. Friction and backlash, the small play between teeth, make precise force control harder. This is why some robots deliberately use low ratios and larger motors ("quasi-direct drive") to keep their joints back-drivable and sensitive to contact. Choosing a gear ratio is choosing a compromise between strength, speed, efficiency and how gently a machine can touch the world.</p>

<h2>Try it</h2>
<p>In the <a href="{{root}}interactive/gear-ratio/">gear ratio demo</a>, change the number of teeth on the driven gear and watch output speed and torque move in opposite directions while the power stays almost unchanged.</p>
