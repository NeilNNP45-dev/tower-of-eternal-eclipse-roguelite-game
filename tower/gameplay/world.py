"""Six regions linked by a trail of blue thread. Story additions are provisional."""
from dataclasses import dataclass



@dataclass(frozen=True)
class Region:
    end: int
    name: str
    details: tuple[str, ...]
    relic: str
    memory: str
    witness: str


REGIONS = (
    Region(15, "The Forest of THE LOST ONES", (
        "Someone has tied strips of blue cloth to the branches. They point uphill.",
        "A ring of wet boots surrounds a cold fire. The prints run out in the middle.",
        "The trees have grown around a shield. On its inner rim a child has drawn a house.",
        "Your lantern wakes a thousand moths. For a moment they make a second moon.",
        "A path breaks off at a wall of roots. On the far side, someone is whistling.",
    ), "A little brass bell", "A knight carried this to bring the lost home. The clapper is worn clean through.",
           "A traveller is sewing bells into her blue coat. ‘Mira,’ she says. ‘I mark the way back.’"),
    Region(30, "The Dungeon of THE DEAD", (
        "Wax runs uphill along the joints in the stone. The dead have lit their own candles.",
        "Every tomb has a narrow slot for letters. One is stuffed with unopened replies.",
        "Behind the altar, a list of spells ends with the price of a crown.",
        "You pass a guard asleep on his feet. His armour is empty.",
        "A strand of blue thread catches on a nail in the coffin lid.",
    ), "A pawn ticket", "One mage exchanged every stroke of good fortune for a single certain flame.",
           "Mira holds out a spool. ‘Tie this to the gate. If we hear bells below, someone is following.’"),
    Region(45, "The Cave of THE HOLLOWS", (
        "A bowstring sings in the rock. The note goes on long after you stop it.",
        "Arrows lie in neat rows on the floor. One has hit every target in the gallery.",
        "Your reflection in a vein of quartz takes a breath before you do.",
        "The stones have little hollows where letters used to be.",
        "A blue knot draws tight around a column. It is bearing a terrible weight.",
    ), "A hollow reed", "An archer carved away everything that could tremble. Even the hand that held the bow.",
           "Mira has cut her coat into ribbons. ‘I keep finding people who have lost the path.’"),
    Region(60, "The Still Hours", (
        "Frost covers the hour hand. Far below, the minute hand grinds another bridge to dust.",
        "You can see the village from here. Smoke above the chimneys hangs perfectly still.",
        "The wind carries a voice you know well. It is practising your name.",
        "A bell tolls. The sound arrives a moment before the hammer falls.",
        "Someone tied the clockwork together with blue thread. It almost held.",
    ), "A glass minute", "A whole climb fits inside. When the glass turns, the grains fall into a shadow.",
           "Mira listens at the great dial. ‘The bells ring above us now. How did they get there?’"),
    Region(80, "The Cinder Archive", (
        "A book falls open at a page of excuses. The handwriting changes. The signature never does.",
        "Ash settles on your shoulders. A line of tiny print survives on each flake.",
        "The librarians have indexed the sunrise under extinct things.",
        "The same map fills an entire shelf. In each copy the way home is a little fainter.",
        "A blue bookmark smoulders between two accounts of a single afternoon.",
    ), "An unfinished line", "‘I came here because ...’ A hundred pages begin this way. The rest is blank.",
           "Mira cradles a book. ‘All these names. Help me get just one of them home.’"),
    Region(100, "The Crown of Night", (
        "The sky is close enough to touch. A faint pulse answers from the stone underfoot.",
        "Two shadows climb the stairs with you. One knows where the broken steps are.",
        "The last weather vane points inward. A scrap of blue cloth hangs from its beak.",
        "The bells below fall silent one by one. In the silence you hear a door open.",
        "Through a crack in the parapet you see a small figure making the choice to enter.",
    ), "An iron splinter", "It fits the worn edge of your oldest weapon. The tower has grown around the rest.",
           "Mira has one bell left. ‘Whatever you find up there, keep hold of the reason you came.’"),
)

ROOMS = {
    "Training Chamber": "Practise for experience",
    "Sanctuary": "Restore 45% health",
    "Forge": "Temper weapon or armour",
    "Ability Chamber": "Study a technique",
    "Merchant": "Buy supplies or gear",
    "Treasure Room": "Compare gear or take gold",
    "Library": "Read a regional fragment",
    "Special Event Room": "Answer a stranger",
}

BOSS_TEXT = {
    5: "The knight lifts his shield between you and the dark. His strongest blow heals you, then seals powerful attacks.",
    10: "Rose hips split open in the canopy. A woman in a train of thorns drops down on eight legs. Silk tightens around your boots.",
    15: "A suit of bark rises around a rusted sword. Its roots are wound through every shield the Protector left behind.",
    20: "The Lich King once wagered his luck for power. His spells never crit. Brace for Inferno.",
    25: "‘No weapons beyond this point.’ Behind the marshal, a thousand blades stand upright in the dust.",
    30: "The collector sets a feather on one scale. At half health he will Collect. Brace against it to turn the debt on him.",
    35: "The Hollow Man draws. An ordinary shot will always miss. A true shot will always find its mark.",
    40: "Thin ice films the cavern pool. Underneath it a thousand violet eyes turn towards your lantern.",
    45: "‘I can hear the blood in your hands.’ A crossbow clicks in the dark. The huntsman needs no light.",
    50: "‘You are not ready.’ He steps out of the light. His shadow stays behind, wearing the shape of his crown.",
    55: "The Keeper winds a spring in his chest. For a single tick your breath stops. He takes a step closer.",
    60: "The hour hand opens like a wing. You have been looking at a moth large enough to hide a century.",
    65: "The librarian feeds a page to the fire. You forget the name of the street where you grew up.",
    70: "Your sleeve is sewn into a book. At the end of the thread a long needle rises and falls.",
    75: "The duke once owned this whole library. He would give every book in it to hear someone say his name.",
    80: "The scribe dips a quill into a sunspot. ‘Tell me the last thing you would be willing to forget.’",
    85: "Six wings fold over the stair. The feathers are hot enough to turn the stone beneath them to glass.",
    90: "The last knight kneels to the shadow at your feet. ‘Forgive me for what I must do, my lord.’",
    95: "The robe stands up without its wearer. Behind the crown you glimpse a corridor that ends at the first gate.",
    100: "‘I remember every life you gave me. I was the one who climbed until there was nothing left of me but stone. Can you defeat me?’",
}

# Once a fragment is known, the same clue reveals a second interaction.
TRACES = (
    ("A fox has its paw stuck inside a brass bell. A bounty notice on a tree offers twelve gold for the bell.",
     "Set it free", "Take the bell"),
    ("A letter addressed to the living lies on a marble slab. Someone has tucked a coin under the wax.",
     "Deliver the letter", "Break the seal"),
    ("A miner has pinned his cloak to the wall with an arrow. His spare arrows are tipped with silver.",
     "Pull him free", "Sell the silver"),
    ("A clockmaker has frozen to the railing. You can chip away the ice or pry loose a small brass cog.",
     "Thaw the lock", "Sell the cog"),
    ("The last copy of a village census is curling in the heat. A merchant nearby buys gold leaf by the ounce.",
     "Save the names", "Strip the gilding"),
    ("A kite is caught between the teeth of a gargoyle. From far below, a child tugs on the string.",
     "Untangle it", "Keep the spool"),
)

PURPOSE = {
    "Find the missing": "You call out the names of the missing.",
    "Bring back proof": "In your palm lies a shard of the crown.",
    "See the summit": "For one breath, you can see the whole world.",
}


def region_at(floor):
    return next(i for i, region in enumerate(REGIONS) if floor <= region.end)


def scene(run):
    f, region = run.floor, REGIONS[run.region]
    if run.phase == "aftermath":
        origin = f"the life you lost on Floor {run.last}" if run.last else "your own shadow"
        if f%5 == 0:
            return (f"‘Did you recognise {run.remnant_move}?’ The Remnant breaks apart. Behind the glass a boss "
                    "waits. Your first blow against it will hit 45% harder.")
        return (f"‘It knew {run.remnant_move}. Did you recognise yourself?’ The glass holds a Remnant "
                f"drawn from {origin}. The voice comes from far above.")
    if run.phase == "fallen":
        return (f"‘Floor {run.last}, {run.hero.name}. I remember every step.’ The Forgotten One takes another "
                "timeline into himself. You keep your level. Your pack is empty.")
    if run.phase == "ending":
        last = "A bell answers yours far below." if run.favours >= 3 else "You wait for an answer."
        return f"The crown splits. {PURPOSE.get(run.motive, 'You say your name.')} {last} Beyond the last stair, a door stands ajar."
    if not f:
        return "Yesterday the hill was bare. Today a tower stands against the black sun. No one sent you. Why do you choose to enter?"
    if run.phase == "reward":
        return "The stair opens. One gift can cross the threshold with you. The others will return to the stone."
    if run.phase == "room":
        if run.room == "Special Event Room":
            return "A climber offers a purse for your lantern. The next bridge is dark. You could guide them across instead."
        if run.room == "Library":
            return region.memory
        if run.room == "Merchant":
            return "‘I can carry one less thing up these stairs. Pick carefully.’"
        return ROOMS[run.room] + ". Choose one offer or leave the room."
    if run.phase == "event":
        if f == 7:
            return "A second set of prints ends at your boots. String a warning bell across the trail or learn how the stranger fights."
        if run.meeting:
            return region.witness + (" She recognises the blue thread on your wrist." if run.favours else "")
        if run.region in run.memories:
            return TRACES[run.region][0]
        return region.relic + ". " + region.memory
    if f == run.next_duel:
        return "You stop. Your reflection takes one more step. Behind it, someone turns a key in the lock."
    if f == run.next_duel - 1 and f not in BOSS_TEXT:
        return "The lantern throws a second shadow. It is rehearsing your last attack, over and over."
    if f == 3:
        return "A traveller draws your likeness in charcoal. Before you can thank him, the drawing blinks."
    if f == 7 and not run.searched:
        return "In the ashes of an empty camp, two sets of tracks. Investigate before the wind scatters them."
    if f == 10:
        return "The Matriarch has spun a portrait of you in silk. One strand runs from its wrist to the stair above."
    if f == 21 and run.duels_won:
        return "The crypt keeper offers to bury your twin. You ask who paid him. He hands you a coin bearing your face."
    if f == 27:
        return "A ledger of erased expeditions. Beside your name, a space for the floor where you will fall."
    if f in BOSS_TEXT:
        return BOSS_TEXT[f]
    if run.meeting and not run.searched:
        return "A lantern swings at the edge of the path. A traveller in a blue coat waves you over."
    return region.details[(f + run.seed + run.resets) % len(region.details)]
