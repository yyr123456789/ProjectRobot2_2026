# Product vision - FaceGate

## One sentence

> For lab demonstrators and small offices that already use a micro:bit kit,
> FaceGate is a face-recognition mini-car that greets the people it knows by
> showing their number on its LED matrix and refuses anyone else, because a
> robot that only *looks* clever is not the point - it has to be safe enough
> to leave on a desk.

## The problem

A face-recognition demo usually stops at "the box on screen says Alice".
That is a classifier, not a product. The interesting part starts when the
output of the classifier moves a physical object: what happens when it is
wrong, when the lighting changes, when the person in front of the camera
walks away, and when someone steals the laptop that holds the face data.

## Who it is for

**Persona 1 - the lab demonstrator (primary).** Runs open days. Needs a
30-second demo that works on the first try, in a room with bad lighting, on
a laptop that may not have OpenCV. Success: the car shows the right number
and stops for strangers, without a technician standing next to it.

**Persona 2 - the enrolled user (secondary).** A student who agreed to be
enrolled. Cares about one thing: their face is not sitting in a folder
somewhere. Success: they can be shown the vault and see only hashes.

**Persona 3 - the marker (tertiary).** Has ten minutes, no hardware, and a
rubric. Success: `python -m facegate demo` runs from a clean checkout and
prints evidence that matches the report.

## What "done" means

| Goal | Measure |
|------|---------|
| Recognise enrolled people | 80%+ frame accuracy on unseen frames |
| Reject strangers | zero false accepts on the 24-frame impostor set |
| Do not repeat-trigger | one grant per 2.5 s per person |
| Survive a bad cable | no wrong LED state after 30% frame loss |
| Leak nothing | no image file written at any point |
| Run without hardware | full demo on a machine with Python + Pillow only |

## Non-goals

- No cloud service, no account system, no mobile app.
- No liveness detection (a photo of Alice will pass). This is listed as the
  top risk in the socio-technical report and as future work, not hidden.
- No multi-camera tracking, no age or emotion inference.

## Out of scope but worth saying out loud

Face recognition is a biometric technology. Even a classroom demo collects
data about people who did not build it. The project therefore starts from a
data-minimisation position - descriptors only, hashes at rest - rather than
bolting privacy on at the end, and the socio-technical report argues why that
choice is a design constraint and not a feature.
