# Beep Beep, Ovi! Storyboard

## Overview

- Length: 60.0 s, 1440 frames at 24 fps, 120 BPM. One bar = 48 frames, one beat = 12 frames.
- 18 shots of 2 or 4 seconds. Every cut is on a bar line.
- Story: Ovi's little blue car wakes him up. They go out to the garden, where a duck asks to play and a bunny hops in. The sun rises, and everyone ends up dancing at the playground.
- Sets: bedroom 0-20 s, garden 20-44 s, playground 44-60 s.
- The choruses grow: Ovi and car in the bedroom, plus duck in the garden, then the whole cast at the playground.
- Look: soft, round, chubby shapes, bright pastel colours, warm light, gentle camera moves.
- Close and medium-close shots of Ovi for lip sync: S02, S04, S14 and S15 (S15 eases out to a medium shot). S03 and S06 are two-shots with his face at about 30% of frame height.
- `shots.json` is the build data. This file explains it.

## Placement conventions

- Metres, Z up. Characters stand on z = 0 and face -Y towards the camera.
- `rot_z_deg` is counter-clockwise seen from above. Positive turns a character towards screen right, negative towards screen left.
- `pos` is the resting mark. `roll_in` and `enter` end on that mark, coming from the screen side it sits on: car from the right, duck and bunny from the left.
- The sun's `pos` is its centre at the end of the rise, at y = 8, beyond the stage and hills. The framing assumes a radius of 0.8 m. Hills must stay below the sun's bottom edge there.
- Car positions assume its nose points to -Y at rotation 0.
- Interpolate the camera from `from`/`look_from` to `to`/`look_to` over the shot with a soft ease.

## Shots

### S01 | 0.0-2.0 s | frames 1-48 | bedroom

- **Lyric:** "Beep beep! Beep beep! Oh, hello!" (bar 1, car)
- **On screen:** car
- **Action:** car: roll_in 1-30, bounce 31-48
- **Direction:** Establishing. Car rolls in from screen right and stops by frame 30, blinks on 'hello'. Car sings.
- **Camera:** full framing, 35 mm, from (0, -3.1, 0.8) to (0.1, -2.6, 0.7), distance 3.1 to 2.6 m
- **Mood and light:** Early morning. Peach light through the window, soft shadows.
- **Transition out:** Cut
- **Subtitle:** 0-2 s: Beep beep! Beep beep! Oh, hello!
- **Learning cue:** Sound word: beep beep. Greeting: hello.

### S02 | 2.0-4.0 s | frames 49-96 | bedroom

- **Lyric:** "I am Ovi! Here we go!" (bar 2, boy)
- **On screen:** ovi
- **Action:** ovi: wave 49-96
- **Direction:** First sight of Ovi. Ovi sings to camera. Eyes to lens, brows up on 'Ovi'.
- **Camera:** medium-close framing, 50 mm, from (-0.1, -2.6, 0.85) to (-0.1, -2.4, 0.85), distance 2.6 to 2.4 m
- **Mood and light:** Same morning light, bright catchlights in the eyes.
- **Transition out:** Cut
- **Subtitle:** 2-4 s: I am Ovi! Here we go!
- **Learning cue:** Introducing yourself: 'I am...'

### S03 | 4.0-8.0 s | frames 97-192 | bedroom

- **Lyric:** "Beep beep, blue car! One big beep!" (bar 3, boy) / "Wake up, Ovi! No more sleep!" (bar 4, car)
- **On screen:** ovi, car
- **Action:** ovi: point_finger 97-144, stretch 145-192; car: idle_bounce 97-120, bounce 121-192
- **Direction:** Ovi sings bar 3 and shows ONE finger on 'One big beep' (frames 121-144). Car sings bar 4 and bounces Ovi awake.
- **Camera:** full framing, 40 mm, from (0.05, -2.9, 0.85) to (0.1, -2.82, 0.82), distance 2.9 to 2.8 m
- **Mood and light:** Morning light getting brighter.
- **Transition out:** Cut
- **Subtitle:** 4-6 s: Beep beep, blue car! One big beep! / 6-8 s: Wake up, Ovi! No more sleep!
- **Learning cue:** Colour: BLUE. Number: ONE (one finger, one beep). Pointing at a named thing.

### S04 | 8.0-12.0 s | frames 193-288 | bedroom

- **Lyric:** "Hands go up and clap clap clap!" (bar 5, boy) / "Time to play now, no more nap!" (bar 6, boy)
- **On screen:** ovi
- **Action:** ovi: clap 193-240, shake_head 241-288
- **Direction:** Ovi sings. Claps on beats 2, 3, 4 of bar 5 (frames 205, 217, 229).
- **Camera:** medium-close framing, 50 mm, from (0.15, -2.95, 0.8) to (0.05, -2.75, 0.82), distance 3.0 to 2.8 m
- **Mood and light:** Sun patch on the wall behind Ovi.
- **Transition out:** Cut on the last beat
- **Subtitle:** 8-10 s: Hands go up and clap clap clap! / 10-12 s: Time to play now, no more nap!
- **Learning cue:** Action word: clap. Three claps to copy. 'No' with a head shake.

### S05 | 12.0-16.0 s | frames 289-384 | bedroom

- **Lyric:** "Beep beep, Ovi! Go go go!" (bar 7, all) / "Fast fast fast, then slow slow slow!" (bar 8, all)
- **On screen:** ovi, car
- **Action:** ovi: idle_bounce 289-336, run_fast_slow 337-384; car: idle_bounce 289-336, rev_fast_slow 337-384
- **Direction:** Chorus 1: cast of two, straight-on push-in. Fast for the first half of bar 8 (337-360), slow for the second (361-384).
- **Camera:** full framing, 42 mm, from (0, -3.7, 1) to (0, -3.3, 0.95), distance 3.7 to 3.3 m
- **Mood and light:** Bright and playful, full bedroom colour.
- **Transition out:** Cut
- **Subtitle:** 12-14 s: Beep beep, Ovi! Go go go! / 14-16 s: Fast fast fast, then slow slow slow!
- **Learning cue:** Opposites: FAST and SLOW.

### S06 | 16.0-20.0 s | frames 385-480 | bedroom

- **Lyric:** "Beep beep, Ovi! Hey hey hey!" (bar 9, all) / "Everybody, play play play!" (bar 10, all)
- **On screen:** ovi, car
- **Action:** ovi: hey_punch 385-432, arms_wide_dance 433-480; car: bounce 385-432, spin 433-480
- **Direction:** Chorus 1, second half: lower and closer, small drift to the right. Last frames cue the transition to the garden.
- **Camera:** full framing, 44 mm, from (-0.55, -3.2, 0.75) to (-0.3, -3.2, 0.75), distance 3.3 to 3.2 m
- **Mood and light:** Brightest bedroom look, warm rim light.
- **Transition out:** Round iris wipe or cloud wipe to the garden, 12 frames, centred on the cut
- **Subtitle:** 16-18 s: Beep beep, Ovi! Hey hey hey! / 18-20 s: Everybody, play play play!
- **Learning cue:** Arms wide: everybody can join in.

### S07 | 20.0-22.0 s | frames 481-528 | garden

- **Lyric:** "Quack quack, yellow duck! Yoo hoo!" (bar 11, boy)
- **On screen:** ovi, car, duck
- **Action:** ovi: wave 481-528; car: idle_bounce 481-528; duck: enter 481-516, idle_bounce 517-528
- **Direction:** Garden establishing. Duck waddles in from screen left and is on its mark by frame 516. Ovi sings and waves on 'Yoo hoo'.
- **Camera:** full framing, 42 mm, from (0, -3.9, 1.1) to (-0.1, -3.6, 1), distance 3.9 to 3.6 m
- **Mood and light:** Open blue sky, warm mid-morning sun from screen right, no sun character yet.
- **Transition out:** Cut
- **Subtitle:** 20-22 s: Quack quack, yellow duck! Yoo hoo!
- **Learning cue:** Colour: YELLOW. Animal sound: quack.

### S08 | 22.0-24.0 s | frames 529-576 | garden

- **Lyric:** "May I please come play with you?" (bar 12, duck)
- **On screen:** duck
- **Action:** duck: idle_bounce 529-552, flap 553-576
- **Direction:** Duck sings. Tilt of the head on 'please' to sell the manners cue. Ovi and the car are just out of frame.
- **Camera:** close framing, 50 mm, from (-0.85, -1.95, 0.4) to (-0.9, -1.8, 0.38), distance 1.8 to 1.6 m
- **Mood and light:** Soft light, blurred flowers behind the duck.
- **Transition out:** Cut
- **Subtitle:** 22-24 s: May I please come play with you?
- **Learning cue:** Manners: asking with PLEASE.

### S09 | 24.0-28.0 s | frames 577-672 | garden

- **Lyric:** "Two feet jump now, jump jump jump!" (bar 13, boy) / "On our bottoms, bump bump bump!" (bar 14, all)
- **On screen:** ovi, car, duck
- **Action:** ovi: jump 577-624, bump_sit 625-672; car: bounce 577-672; duck: jump 577-624, bump_sit 625-672
- **Direction:** Ovi sings bar 13, all sing bar 14. Show TWO fingers at the start of bar 13 if the jump action allows. Jumps land on beats 2, 3, 4 (589, 601, 613). Camera tilts down slightly for the sit.
- **Camera:** full framing, 44 mm, from (0.1, -3.7, 0.9) to (0.05, -3.6, 0.8), distance 3.7 to 3.6 m
- **Mood and light:** Clear and sunny.
- **Transition out:** Cut
- **Subtitle:** 24-26 s: Two feet jump now, jump jump jump! / 26-28 s: On our bottoms, bump bump bump!
- **Learning cue:** Number: TWO (two feet). Action word: jump. Body word: bottom.

### S10 | 28.0-32.0 s | frames 673-768 | garden

- **Lyric:** "Beep beep, Ovi! Go go go!" (bar 15, all) / "Fast fast fast, then slow slow slow!" (bar 16, all)
- **On screen:** ovi, car, duck
- **Action:** ovi: idle_bounce 673-720, run_fast_slow 721-768; car: idle_bounce 673-720, rev_fast_slow 721-768; duck: idle_bounce 673-720, flap 721-768
- **Direction:** Chorus 2: cast of three, low camera trucking left to right. Fast 721-744, slow 745-768.
- **Camera:** full framing, 43 mm, from (-0.7, -3.9, 0.7) to (0.3, -3.9, 0.7), distance 4.0 to 3.9 m
- **Mood and light:** Sunny, clouds drifting.
- **Transition out:** Cut
- **Subtitle:** 28-30 s: Beep beep, Ovi! Go go go! / 30-32 s: Fast fast fast, then slow slow slow!
- **Learning cue:** FAST and SLOW again.

### S11 | 32.0-36.0 s | frames 769-864 | garden

- **Lyric:** "Beep beep, Ovi! Hey hey hey!" (bar 17, all) / "Everybody, play play play!" (bar 18, all)
- **On screen:** ovi, car, duck
- **Action:** ovi: hey_punch 769-816, arms_wide_dance 817-864; car: bounce 769-816, spin 817-864; duck: jump 769-816, spin 817-864
- **Direction:** Chorus 2, second half: three-quarter angle from screen right, gentle push-in.
- **Camera:** full framing, 43 mm, from (0.6, -3.7, 0.85) to (0.35, -3.5, 0.8), distance 3.7 to 3.5 m
- **Mood and light:** Sunny, a few petals in the air.
- **Transition out:** Cut, or a 6-frame soft dissolve
- **Subtitle:** 32-34 s: Beep beep, Ovi! Hey hey hey! / 34-36 s: Everybody, play play play!
- **Learning cue:** Taking turns and playing together.

### S12 | 36.0-40.0 s | frames 865-960 | garden

- **Lyric:** "Boing boing, bunny, soft and white!" (bar 19, boy) / "Sun is up and shining bright!" (bar 20, boy)
- **On screen:** ovi, bunny, sun
- **Action:** ovi: wave 865-912, arms_wide_dance 913-960; bunny: enter 865-900, jump 901-960; sun: rise 865-948, idle_bounce 949-960
- **Direction:** Ovi sings. Bunny bounces in from screen left, on its mark by frame 900. Ease the sun so only its top edge shows before frame 913, then it clears the hill on 'Sun is up'.
- **Camera:** full framing, 34 mm, from (-0.1, -3.3, 0.75) to (0, -3.7, 0.75), distance 3.3 to 3.7 m
- **Mood and light:** Begins a little cooler, then warms as the sun character clears the hill.
- **Transition out:** Cut
- **Subtitle:** 36-38 s: Boing boing, bunny, soft and white! / 38-40 s: Sun is up and shining bright!
- **Learning cue:** Colour: WHITE. Texture word: soft. Weather word: sun.

### S13 | 40.0-42.0 s | frames 961-1008 | garden

- **Lyric:** "Three times round now, spin spin spin!" (bar 21, boy)
- **On screen:** ovi, bunny, sun
- **Action:** ovi: spin 961-1008; bunny: spin 961-1008; sun: idle_bounce 961-1008
- **Direction:** Ovi sings. Three turns, 16 frames each, ending face-on at frame 1008. Show THREE fingers at the start if the spin action allows.
- **Camera:** full framing, 38 mm, from (-0.4, -3.5, 0.9) to (-0.4, -3.3, 0.9), distance 3.5 to 3.3 m
- **Mood and light:** Golden and warm.
- **Transition out:** Cut on the face-on end of the spin
- **Subtitle:** 40-42 s: Three times round now, spin spin spin!
- **Learning cue:** Number: THREE (three turns). Action word: spin.

### S14 | 42.0-44.0 s | frames 1009-1056 | garden

- **Lyric:** "Big big smile and big big grin!" (bar 22, all)
- **On screen:** ovi
- **Action:** ovi: idle_bounce 1009-1056
- **Direction:** Close-up of the biggest smile in the film. Small dizzy sway, then hold the grin from frame 1045. Ovi's mouth sings the 'all' line.
- **Camera:** close framing, 65 mm, from (0, -2.7, 0.8) to (0, -2.45, 0.8), distance 2.7 to 2.5 m
- **Mood and light:** Glowing golden light, soft blurred background.
- **Transition out:** Balloon wipe to the playground, 12 frames, centred on the cut
- **Subtitle:** 42-44 s: Big big smile and big big grin!
- **Learning cue:** Feelings: a happy smile. Children copy the face.

### S15 | 44.0-48.0 s | frames 1057-1152 | playground

- **Lyric:** "One, two, three! One, two, three!" (bar 23, all) / "Clap and jump and spin with me!" (bar 24, boy)
- **On screen:** ovi
- **Action:** ovi: count_123 1057-1104, clap_jump_spin 1105-1152
- **Direction:** Ovi's mouth sings both bars. Fingers 1-2-3 on frames 1057, 1063, 1069 and again 1081, 1087, 1093. Starts medium-close for the count, then a slow pull-back gives room for the jump.
- **Camera:** medium-close framing, 45 mm, from (0, -2.65, 0.82) to (0, -3.35, 0.88), distance 2.7 to 3.4 m
- **Mood and light:** Full colour, rainbow behind.
- **Transition out:** Cut
- **Subtitle:** 44-46 s: One, two, three! One, two, three! / 46-48 s: Clap and jump and spin with me!
- **Learning cue:** Counting 1-2-3 twice. Recap of clap, jump, spin.

### S16 | 48.0-52.0 s | frames 1153-1248 | playground

- **Lyric:** "Beep beep, Ovi! Go go go!" (bar 25, all) / "Fast fast fast, then slow slow slow!" (bar 26, all)
- **On screen:** ovi, car, duck, bunny, sun
- **Action:** ovi: idle_bounce 1153-1200, run_fast_slow 1201-1248; car: idle_bounce 1153-1200, rev_fast_slow 1201-1248; duck: idle_bounce 1153-1200, flap 1201-1248; bunny: idle_bounce 1153-1200, jump 1201-1248; sun: idle_bounce 1153-1248
- **Direction:** Final chorus: whole cast, widest frame, slow rise and pull-back to show the rainbow. Fast 1201-1224, slow 1225-1248.
- **Camera:** full framing, 36 mm, from (-0.15, -3.7, 1) to (-0.15, -4.1, 1.15), distance 3.7 to 4.1 m
- **Mood and light:** Most colourful frame of the film, sunny.
- **Transition out:** Cut
- **Subtitle:** 48-50 s: Beep beep, Ovi! Go go go! / 50-52 s: Fast fast fast, then slow slow slow!
- **Learning cue:** Everyone is included. FAST and SLOW, third time.

### S17 | 52.0-56.0 s | frames 1249-1344 | playground

- **Lyric:** "Beep beep, Ovi! Hey hey hey!" (bar 27, all) / "Everybody, play play play!" (bar 28, all)
- **On screen:** ovi, car, duck, bunny, sun
- **Action:** ovi: hey_punch 1249-1296, arms_wide_dance 1297-1344; car: bounce 1249-1296, spin 1297-1344; duck: jump 1249-1296, spin 1297-1344; bunny: jump 1249-1296, spin 1297-1344; sun: idle_bounce 1249-1344
- **Direction:** Final chorus, second half: closer and lower, drift from screen left towards centre. Balloons float up behind the cast.
- **Camera:** full framing, 38 mm, from (-0.8, -3.8, 0.75) to (-0.35, -3.8, 0.75), distance 3.9 to 3.8 m
- **Mood and light:** Sunny, balloons rising.
- **Transition out:** Cut
- **Subtitle:** 52-54 s: Beep beep, Ovi! Hey hey hey! / 54-56 s: Everybody, play play play!
- **Learning cue:** Moving together with friends.

### S18 | 56.0-60.0 s | frames 1345-1440 | playground

- **Lyric:** "Wave your hands now, wave bye bye!" (bar 29, boy) / "Beep beep, quack quack! Bye bye bye!" (bar 30, all)
- **On screen:** ovi, car, duck, bunny, sun
- **Action:** ovi: wave_both 1345-1440; car: idle_bounce 1345-1392, bounce 1393-1440; duck: wave 1345-1392, flap 1393-1440; bunny: wave 1345-1440; sun: idle_bounce 1345-1440
- **Direction:** Ovi sings bar 29, all sing bar 30. Slow pull-back. Settle into the final smiling pose for frames 1429-1440.
- **Camera:** full framing, 39 mm, from (-0.15, -3.6, 0.95) to (-0.15, -4.1, 1.05), distance 3.6 to 4.1 m
- **Mood and light:** Warm late glow, slightly softer contrast.
- **Transition out:** Hold, then 12-frame fade to warm cream within the last frames if wanted
- **Subtitle:** 56-58 s: Wave your hands now, wave bye bye! / 58-60 s: Beep beep, quack quack! Bye bye bye!
- **Learning cue:** Saying goodbye by waving.

## Editing notes

1. **Song timing comes first.** These frames assume the song is exactly 120 BPM with bar 1 at 0.0 s and no added intro. Generated songs often drift or add bars. Check the real audio first, then trim or time-stretch it to this grid, or re-time the shots.
2. **Beat accents.** Within each bar, beats fall on frames 1, 13, 25 and 37. Claps and jumps are placed on beats 2, 3 and 4 so small children can follow. Move them if the sung words land elsewhere.
3. **Fast and slow.** The change comes halfway through the bar: frames 361, 745 and 1225.
4. **Subtitles.** Keep them in the bottom 14% of the frame: one line, large rounded font, white with a dark outline. Feet may pass behind the text in some shots, faces do not. Highlighting each word as it is sung helps early readers.
5. **Wipes.** Lay the iris, cloud and balloon wipes over the cuts at frames 481 and 1057 as overlay graphics. They need no extra rendered frames and must not shift the timing.
6. **Lip sync.** When the singer is "all", every visible character moves its mouth. Otherwise only the named singer does, and the others smile and blink. The singer changes inside three shots: S03 at frame 145 (Ovi to car), S09 at 625 (Ovi to all) and S18 at 1393 (Ovi to all).
7. **Sound effects.** Two toy beeps at frames 1 and 13, quack at 481, boing at 865, chime as the sun clears the hill at 913, soft plops at 637, 649 and 661. Keep them under the vocal.
8. **Comfort.** No flashes, no camera shake and no fast zooms.
9. **Bedroom size.** If the back wall is at y = 2, the cameras see it from about x = -2.7 to 3.2. Make it at least 7 m wide, or bring in no side wall closer than 3.4 m. The camera reaches y = -3.7, so leave that side open.
10. **Clear stage.** Keep props out of the space between the camera and the characters, and out of x = -2 to 2, y = -1 to 0.6.
