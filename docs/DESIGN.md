# Count to a Thousand: design notes

Working notes for the first playable. They say what the build does, where it deviates from the original concept and why,
and where it is still weak.

## Shape of the game

About forty-five minutes, first person. Story beats alternate with free search phases. Four days and nights in a Dutch terraced house, two playable memories of the
Saturday market, one ending and one hidden alternative.

| Chapter | What you do | What it sets up |
| --- | --- | --- |
| Opening | Black screen, three lines. | The premise, stated as fact. |
| Day One | Cook, serve her the mushrooms, clear the table. She is on the stairs when you turn round. | Proof 1 and 2. |
| Night One | Open her door. She lies in the dark with her eyes open. | Proof 3. |
| Day Two | Grandmother and the rabbit. Her folded laundry. "Mama?" The psychologist, and inside that session the market as the newspapers told it. Take her toothbrush. | Proof 4 and 5. The official story. |
| Day Three | The envelope: 99.99 %. Burn it in the sink. Peter finds the ash and sleeps on the couch. Then the market as it happened: put her on the bench, say the line, walk to the car, drive. | Proof 6. The truth, and the test that follows from it. |
| Day Four | Peter leaves. Sit down opposite her and ask. She gives the oranges answer. | Proof 7. Relief. |
| Night Four | You wake and cannot move. She tells you. Lift her, carry her, lay her down, and then one switch. | Everything. |

## Second pass: longer, with search phases and Lisa's doubt

The first playable ran about twenty minutes and was fully guided. The second pass adds roughly as much again, on three principles
taken from games that do this well (Gone Home: every object tells you something about now; What Remains of Edith Finch: you advance
by doing the thing yourself, and each chapter plays differently):

- **Story, then play.** After a story beat the game lets go: "Find proof that she is not Layla 0/3" on Day Two (six clues across both
  floors, any three), "Search her room 0/3" on Day Three. The objective text is Lisa's voice, not the game's. The player is recruited
  into her project, which is what makes the last night land on them too.
- **Every clue is true twice.** Each thing Lisa writes down has a second reading that the ending supplies: the scarf under the pillow,
  the school essay ("My mama is always there"), the girl sitting by the front door at night, pages of tally marks in rows of
  twenty-nine. The tally pages are the riskiest plant; they are found before the market memory, when the number means nothing.
- **The doubt is played, not narrated.** Lisa is certain and appalled at herself in the same breath. She finds the scar she was looking
  for and is disappointed. At her daughter's door at night you choose whether to go in. At three in the morning at the kitchen table
  you choose, three times, between her certainty and her doubt; either way the other voice answers. That scene is why she needs the
  test: she cannot live in between.

New scenes: the box of missing-child flyers and the height marks (Day One), the photo album (Day Two search), brushing her hair
(Day Two evening), Night Two on the stairs, searching her room and the inspector's phone call (Day Three), Night Three at the
kitchen table. The inspector's call ("she claims she found her alone, on a bench") is new plot, placed just before the truth.

## Where the build follows the concept

- Days gather "proof" in a notebook (Tab). Nights confront.
- The letter is burned by hand: lighter from the drawer, letter in the sink, run the tap.
- She is in the corner of your eye, and looks away when you look at her.
- Two playable market memories: the lie with the camera forced onto the oranges, the truth where you perform every step yourself.
- The house gets colder and less saturated with each proof, and turns warm after the confession.
- The last interaction is a single prompt on the landing light switch.

## Where it deviates, and why

**The order of the second flashback stays as in the concept.** It is tempting to think the truth about the market should be
held back until the last night. It should not. The story itself tells the reader what Lisa did before she sets the trap,
and it has to: without knowing the real version, "you were buying oranges" is just a correct answer and the scene on Day
Four means nothing. The twist is not what Lisa did. It is that the girl knows, and lied for her. What must stay hidden
is the girl's motive, and nothing before Night Four shows it.

**The 22 minutes are compressed to about a minute of driving.** A dashboard clock runs from 10:41 to 11:03 while you hold
the accelerator; let go and the car slows. Making someone hold a key for 22 real minutes is a defensible art-game gesture
but most players would quit, and the game would lose its ending.

**The counting is a clock, not a child's voice.** The concept asks for a background tick that is really a child counting
"twenty-seven, twenty-eight, twenty-nine, one, two". A whispering child in the walls is a horror cliché and it gives the
ending away to anyone listening. Instead the house clock ticks twenty-nine times, skips two beats, and starts again. Nobody
notices on a first play. After "I could only count to twenty-nine" it is hard to un-hear. It stops when she says it.

**The denial ending is the same gesture reversed, and it is not signposted.** The concept has you refuse to listen during
the confession, which contradicts the sleep paralysis in the same scene. Here you always hear her out and carry her to
bed. Then the landing offers two things: the light switch, and her door. Closing the door is the denial ending. Night One
tells you that Layla slept with the door open and the light on, so an attentive player knows what closing it means.
My view: this ending weakens the piece and could be cut. The story works because Lisa cannot get out of it.

**The notebook is struck through at the end.** While you carry her, each line of proof is crossed out and replaced with
what it really was. That is the story's last paragraph ("everything I had collected as proof, she had done for me")
turned into something the game does rather than says.

**"Heartbeat through the controller" is audio only.** No gamepad support yet.

## Things added that are not in the story

Flagged so they can be removed if unwanted.

- While you burn the letter, the girl is standing in the kitchen doorway. Nobody mentions it.
- Peter says "I saw the envelope. I know what it was." In the story he only finds the ash.
- A short exchange about her drawing on Day Four ("A house." "Whose house?" "Ours.").
- Grandmother's lines about the rabbit, the psychologist's opening question, and the line Peter reads aloud are written
  for the game; the story only reports those scenes.

## Translation choices

British English. The girl says "Mama" throughout, because the story hangs a whole proof on how she says that one word;
Lisa calls herself "Mummy". Subtitles name the girl as "The girl" until Night Four, and as "Layla" from her first
whispered line. That is the only place the game tells you before Lisa does.

## Known weaknesses

- **The voices are synthetic.** They are consistent and intelligible, but the girl is an adult voice pitched up, and the
  last five minutes rest entirely on her. For anything beyond a prototype, record at least Layla and Lisa with actors.
  Nobody has listened to these files critically yet.
- **The visuals are a blockout.** Faceless figures and flat-shaded boxes. It reads as a deliberate style up to a point,
  but the house does not yet feel like a specific Dutch terraced house in autumn.
- **No human has played it.** An automated player completes both endings without errors, but it teleports, so pacing,
  whether objectives are clear, and whether the camera moments land are untested.
- Desktop keyboard and mouse only. No save; use the chapter links on the title screen.
