# Final demo, December 1, 2026: photos and what they show

These are photos of the drawings the plotter made **during the Deliverable D demo** and of the jig and board we used. They were taken with the code that was on `main` that day (commit `3f680a4`), **before** the fixes in PR #55. We keep them here as the on-jig record of the demo, including what went wrong, as the deliverable asks for every past error to be documented.

## The drawings (demo Part A: the rectangle with the knobs)

| Photo | What it shows |
|---|---|
| ![](drawing-1-labelled-corners.jpg) | Our attempt at the rectangle, with the corners we were aiming for written on: (0,0), X max, Y max, and the base of the arm. Every stroke is a long arc. |
| ![](drawing-2-full-page.jpg) | The whole page: arcs along the bottom and left, and only faint lines towards the top-right corner. The sides don't join into a rectangle. |
| ![](drawing-3.jpg) | Another attempt: overlapping arcs from the bottom-left. |
| ![](drawing-4.jpg) | Another attempt: overlapping arcs and stray lines. |
| ![](drawing-5-close-up.jpg) | Close-up of the arcs next to the arm. |

**Why the lines are arcs.** The program started in joint mode (`START_MODE = MODE_JOINT`), where the X knob turns only the shoulder arm and the Y knob only the elbow arm. Turning one arm moves the pen around a circle, so every stroke was an arc and the X and Y knobs did not move the pen along X and Y. On top of that, the servo limits we had copied from the Lab 7 G-code limited drawing mode to a 100 × 110 mm area, only 18% of the page, and the servo offsets had never been measured on this jig (#20).

**What we changed afterwards (PR #55).** The plotter now starts in drawing mode, the area is 145 × 250 mm (60% of the page), a knob at its end stop lands exactly on the edge, and `calibrate.py` measures the servo offsets on the jig. These changes pass the laptop tests (66/66), including one that turns the knobs end to end and checks that all four sides are straight within 0.5 mm. **They have not yet been run on the jig, so none of these photos show the fixed code.**

## The jig

| Photo | What it shows |
|---|---|
| ![](jig-arm-on-paper.jpg) | The arm over the paper (portrait letter page), with the shoulder pivot to the left of the page |
| ![](jig-pen-holder.jpg) | The pen in its holder on the pen servo |
| ![](jig-shoulder-servo.jpg) | The shoulder servo (FEETECH FS5115M) at the base |

## The accessory board

| Photo | What it shows |
|---|---|
| ![](board-pin-config.jpg) | The board's pin table: knobs R1 = GP26 and R2 = GP27, buttons SW1 = GP10 and SW2 = GP11. These match `config.py`. |
| ![](board-buttons.jpg) | The buttons (SW1 to SW5) and knob R1 |
| ![](board-servo-headers.jpg) | The servo cables and the servo-feedback header |
| ![](board-overview.jpg) | The whole board with the Pico W |
