<!--meta
{"title": "How a robot keeps its balance", "subject": "robotics", "order": 10, "updated": "2026-12-10",
 "summary": "Standing still is an unstable act. A walking robot is a falling machine that keeps catching itself, guided by a few simple physical models and very fast feedback.",
 "related": ["gear-ratios"],
 "sources": [
  {"title": "Underactuated Robotics, ch. 3: Acrobots, Cart-Poles, and Quadrotors (R. Tedrake)", "publisher": "Massachusetts Institute of Technology", "url": "https://underactuated.mit.edu/acrobot.html"},
  {"title": "Zero-Moment Point — Thirty Five Years of Its Life (M. Vukobratović & B. Borovac), International Journal of Humanoid Robotics 1(1), 157–173, 2004", "publisher": "World Scientific", "url": "https://doi.org/10.1142/S0219843604000083"},
  {"title": "Study of Dynamic Walk Control of a Biped Robot on Rugged Terrain: Derivation and Application of the Linear Inverted Pendulum Mode (S. Kajita & K. Tani), Transactions of SICE 27(2), 177–184, 1991", "publisher": "SICE / J-STAGE", "url": "https://doi.org/10.9746/sicetr1965.27.177"},
  {"title": "The 3D Linear Inverted Pendulum Mode: A simple modeling for a biped walking pattern generation (S. Kajita et al.), Proc. IEEE/RSJ IROS 2001, 239–246", "publisher": "IEEE", "url": "https://doi.org/10.1109/IROS.2001.973365"},
  {"title": "Biped walking pattern generation by using preview control of zero-moment point (S. Kajita et al.), Proc. IEEE ICRA 2003, 1620–1626", "publisher": "IEEE", "url": "https://doi.org/10.1109/ROBOT.2003.1241826"}
 ]}
-->
<p>Balance a broom upright on your palm and you will find yourself constantly moving your hand to keep it there. That broom is the classic model of a standing robot, and of you. Both are <strong>inverted pendulums</strong>: a heavy mass balanced above a small point of support.</p>

<h2>Unstable by nature</h2>
<p>A hanging pendulum is stable: push it and it swings back. An inverted pendulum is the opposite. Its upright position is an <em>unstable equilibrium</em>: the slightest tilt produces a turning force that increases the tilt. Left alone it falls, and it falls faster the further it leans. It can stay up only through <strong>feedback</strong>: continuously sensing the lean and moving the support to correct it, just as your hand chases the broom. Control engineers use the cart-pole, a pendulum balanced on a moving cart, as a standard test problem for exactly this reason.</p>

<h2>The support polygon</h2>
<p>The ground pushes on a standing robot only where its feet touch it. On level ground, the combined pressure of those contact patches can act as if it came from anywhere inside the outline enclosing them, including the gap between the feet: the <strong>support polygon</strong>. Grip limits the sideways force. If a planned motion would need that combined push to come from a point outside the outline, the assumed contact cannot hold. The motion or the contact must change, for example by stepping, and a controller can make that change before a foot starts to roll onto its edge.</p>

<h2>The zero-moment point</h2>
<p>For a walking robot, gravity is not the only thing at work: accelerating the body's heavy parts creates inertial forces as well. In the late 1960s Miomir Vukobratović introduced the <strong>zero-moment point</strong> (ZMP), the point on the ground where the combined effect of gravity and inertia produces no tipping moment. For flat contacts on level ground, keeping the ZMP inside the support polygon satisfies one condition for not tipping. The feet also need enough grip, and each loaded foot must sustain its share of the contact forces. For decades, walking robots have planned their motion around this rule.</p>

<h2>Walking as controlled falling</h2>
<p>Modelling every joint of a humanoid in real time is hard, so engineers often simplify the whole robot to a single mass on a massless, telescoping leg, with the mass kept at a constant height as the leg changes length (in the level-ground version): the <strong>linear inverted pendulum model</strong>. Shuuji Kajita and Kazuo Tani described a planar version in 1991. In 2001 Kajita and colleagues published a 3D formulation for generating walking patterns. It turns the dynamics into equations simple enough to solve fast. A controller can then plan where the body's centre of mass should go, and where each foot should land, so that the ZMP stays safely inside the current support polygon as the robot shifts its weight from one to the other. In this picture, each step is a fall that the next footstep catches.</p>

<h2>Recovering from a push</h2>
<p>When a robot is shoved, it has three main options, much as a person does. It can shift the pressure under its feet (an ankle strategy), swing its upper body to absorb momentum (a hip strategy), or, if the push is too big, take a step to put a new foot under its falling centre of mass. The controller uses estimates of the body's tilt and motion from inertial sensors, and of the forces under the feet, to choose between them. How much time it has depends on the push, the robot and how quickly its actuators can respond.</p>

<h2>Where it is heading</h2>
<p>The ZMP and linear-pendulum models are still the textbook foundation, but many modern robots also use optimisation-based controllers that plan whole-body motion many times a second, and some increasingly use controllers trained in simulation. The underlying physics has not changed: a standing robot is still balancing a broom.</p>
