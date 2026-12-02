"""Friendly health tips shown when the desk switches position.

Icons: Microsoft Fluent Emoji (3D), MIT license, see assets/tips/LICENSE-fluentui-emoji.txt.
"""
from __future__ import annotations

import random
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from .scheduler import SIT, STAND

UP, DOWN, ANY = "up", "down", "any"
AWAY = "away"  # movement breaks without the standing desk: you're sitting, so they all start by getting up


def _assets_dir() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / "deskflow" / "assets" / "tips"


ASSETS = _assets_dir()


@dataclass(frozen=True)
class Category:
    name: str
    bg_light: str
    text_light: str
    bg_dark: str
    text_dark: str
    accent: str


CATEGORIES = {
    "eyes": Category("Eyes", "#EEEDFE", "#3C3489", "#3C3489", "#EEEDFE", "#7F77DD"),
    "water": Category("Water", "#E6F1FB", "#0C447C", "#0C447C", "#E6F1FB", "#378ADD"),
    "move": Category("Move", "#FAECE7", "#712B13", "#712B13", "#FAECE7", "#D85A30"),
    "stretch": Category("Stretch", "#EAF3DE", "#27500A", "#27500A", "#EAF3DE", "#639922"),
    "posture": Category("Posture", "#E1F5EE", "#085041", "#085041", "#E1F5EE", "#1D9E75"),
    "breathe": Category("Breathe", "#FBEAF0", "#72243E", "#72243E", "#FBEAF0", "#D4537E"),
}


@dataclass(frozen=True)
class Tip:
    category: str
    direction: str  # UP = going to standing, DOWN = going to sitting, ANY
    icon: str
    text: str

    @property
    def cat(self) -> Category:
        return CATEGORIES[self.category]

    @property
    def icon_path(self) -> Path:
        return ASSETS / f"{self.icon}.png"


TIPS: list[Tip] = [
    # Eyes
    Tip("eyes", ANY, "window", "Look out the window for 20 seconds. Your eyes have been staring at pixels all hour."),
    Tip("eyes", ANY, "telescope", "20-20-20: look at something 6 meters away for 20 seconds. The far wall counts."),
    Tip("eyes", ANY, "eyes", "Blink 10 times, slowly. Screens make us forget to blink."),
    Tip("eyes", DOWN, "droplet", "Eyes feeling dry? Time for those eye drops you keep forgetting."),
    Tip("eyes", ANY, "sleepy", "Close your eyes for 10 seconds. No, you're not sleeping. Probably."),
    Tip("eyes", DOWN, "relieved", "Rub your hands warm and cup them over your closed eyes for 15 seconds."),
    # Water
    Tip("water", ANY, "milk", "Drink a glass of water. Your brain is about 75% water, so give it a refill."),
    Tip("water", UP, "tap", "You're up anyway. Go fill your water bottle."),
    Tip("water", ANY, "coffee", "Coffee number three? How about a glass of water instead?"),
    Tip("water", DOWN, "ice", "Sitting down? Bring a glass of water with you."),
    # Move
    Tip("move", UP, "lifter", "5 squats. Nobody is watching. Probably."),
    Tip("move", UP, "ballet", "10 calf raises. Up on your toes, slowly down. Ballet career unlocked."),
    Tip("move", UP, "dance", "Shake it out: arms, legs, shoulders. Pretend you just won something."),
    Tip("move", UP, "weather", "Walk to the window and back. Bonus points if you check the weather."),
    Tip("move", UP, "drum", "March in place for 30 seconds. Your desk is now a parade."),
    Tip("move", UP, "flamingo", "Balance on one leg for 15 seconds, then switch. Flamingo mode."),
    Tip("move", UP, "wave", "Go say hi to a colleague instead of sending a message."),
    Tip("move", ANY, "ladder", "Take the stairs on your next errand. Your future knees say thanks."),
    Tip("move", UP, "muscle", "Stand tall and squeeze your glutes for 10 seconds. Yes, really."),
    # Stretch
    Tip("stretch", ANY, "sparkles", "Roll your shoulders back 5 times. They've been creeping up to your ears."),
    Tip("stretch", UP, "raise", "Reach for the ceiling, then touch your toes (or your knees, no judgement)."),
    Tip("stretch", ANY, "brain", "Slowly tilt your head ear-to-shoulder, left and right. Gently."),
    Tip("stretch", ANY, "pinch", "Interlace your fingers and push your palms forward. Your wrists say thanks."),
    Tip("stretch", UP, "cartwheel", "Hands on your lower back, gently lean back. Undo the hunch."),
    Tip("stretch", ANY, "lotus", "Twist gently left and right. Your spine likes a little wiggle."),
    # Posture
    Tip("posture", DOWN, "chair", "Feet flat, back against the chair, shoulders down. Sit like you mean it."),
    Tip("posture", ANY, "monitor", "Top of the screen at eye level? If you're looking down, your neck is paying."),
    Tip("posture", UP, "leg", "Standing tip: soft knees, weight on both feet. No leaning on one hip."),
    Tip("posture", UP, "ruler", "Elbows at about 90° while standing. Is the desk at the right height?"),
    Tip("posture", DOWN, "shoe", "Kick off your shoes under the desk. Your feet deserve a break too."),
    # Breathe and reset
    Tip("breathe", ANY, "wind", "Three deep breaths: in for 4, hold for 4, out for 6. Ahh."),
    Tip("breathe", DOWN, "teeth", "Unclench your jaw. Drop your shoulders. Yes, you were tense."),
    Tip("breathe", ANY, "target", "What's the one thing you want done before the next switch?"),
    Tip("breathe", ANY, "smile", "Smile. It's weird, but it works."),
    Tip("breathe", DOWN, "exhale", "Long exhale, like you just finished a big task. You probably did."),

    # Away from the standing desk (e.g. at the office): you've been sitting, so every task starts by getting up.
    Tip("move", AWAY, "lifter", "Stand up and do 10 squats. Your chair will still be there."),
    Tip("move", AWAY, "ballet", "Stand up and do 15 calf raises: up on your toes, slowly down."),
    Tip("move", AWAY, "flamingo", "Stand up and balance on one leg for 15 seconds, then switch. Flamingo mode."),
    Tip("move", AWAY, "drum", "Stand up and march in place for 30 seconds. Quietly, it's an office."),
    Tip("move", AWAY, "dance", "Stand up and shake out your arms and legs. 10 seconds of nonsense, then back to work."),
    Tip("move", AWAY, "wave", "Get up and walk over to a colleague instead of sending that message."),
    Tip("move", AWAY, "ladder", "Get up and take one flight of stairs, up and back down."),
    Tip("move", AWAY, "muscle", "Stand up tall and squeeze your glutes for 10 seconds. Nobody will know."),
    Tip("stretch", AWAY, "raise", "Stand up, reach for the ceiling, then let your arms hang loose."),
    Tip("stretch", AWAY, "cartwheel", "Stand up, hands on your lower back, and gently lean back. Undo the hunch."),
    Tip("stretch", AWAY, "lotus", "Stand up and gently twist left and right, five times each way."),
    Tip("stretch", AWAY, "sparkles", "Stand up and roll your shoulders back 10 times. Sitting pulled them forward."),
    Tip("eyes", AWAY, "weather", "Get up, walk to the window and look outside for 20 seconds. Legs and eyes both win."),
    Tip("eyes", AWAY, "telescope", "Stand up and look at the farthest thing you can see for 20 seconds."),
    Tip("water", AWAY, "tap", "Get up and refill your water. Bonus points for taking the long way."),
    Tip("water", AWAY, "milk", "Stand up and drink a full glass of water. Standing, yes."),
    Tip("water", AWAY, "coffee", "Going for a coffee? Walk to the farthest machine and drink it standing."),
    Tip("breathe", AWAY, "wind", "Stand up, take three slow, deep breaths, and stretch before you sit back down."),
    # Legs
    Tip("move", AWAY, "leg", "Stand up and do 10 knee raises, left and right, like a slow march."),
    Tip("move", AWAY, "leg", "Stand up, hold the back of your chair and swing each leg forward and back 10 times."),
    Tip("move", AWAY, "standing", "Stand up and lift each leg out to the side 10 times. Hold the desk if you like."),
    Tip("move", AWAY, "chair", "Chair squats: stand up and sit back down 10 times, without using your hands."),
    Tip("stretch", AWAY, "shoe", "Stand up, step one foot back and press the heel down. Calf stretch, 15 seconds a side."),
    Tip("stretch", AWAY, "standing",
        "Stand up, hold your chair and pull one heel towards your bottom for 15 seconds, then switch."),
    # Stretches, twists and bends
    Tip("stretch", AWAY, "sparkles", "Stand up, clasp your hands behind your back and open your chest for 15 seconds."),
    Tip("stretch", AWAY, "brain", "Stand up and slowly tilt your head ear to shoulder, left and right, 5 times."),
    Tip("stretch", AWAY, "dance", "Stand up, cross your arms on your chest and turn your upper body left and right 10 times."),
    Tip("stretch", AWAY, "raise", "Stand up, one arm over your head, and lean gently to the other side. 5 times each way."),
    Tip("stretch", AWAY, "bowing", "Stand up and slowly roll down towards your toes, then back up. Knees soft, no bouncing."),
    Tip("stretch", AWAY, "bowing", "Stand up, hands on your thighs, and slowly round and arch your back 5 times."),
    # Water, window, walking
    Tip("water", AWAY, "ice", "Get up and fetch a fresh glass of water from the kitchen, not the bottle on your desk."),
    Tip("eyes", AWAY, "window", "Get up and stare out the window for a minute. Find the farthest roof, tree or cloud."),
    Tip("move", AWAY, "walking", "Get up and walk around for a minute: the office, the corridor, the building."),
    Tip("move", AWAY, "walking", "Take your next call standing up, or even better, walking."),
]


class TipPicker:
    """Random tips matching the switch direction, without repeating recent ones."""

    def __init__(self, memory: int = 10):
        self._recent: deque[Tip] = deque(maxlen=memory)

    def pick(self, target: str) -> Tip:
        want = UP if target == STAND else DOWN
        return self._pick([t for t in TIPS if t.direction in (want, ANY)])

    def pick_away(self) -> Tip:
        """A stand-up task for a movement break without the standing desk."""
        return self._pick([t for t in TIPS if t.direction == AWAY])

    def _pick(self, candidates: list[Tip]) -> Tip:
        pool = [t for t in candidates if t.icon_path.exists()]
        fresh = [t for t in pool if t not in self._recent] or pool
        tip = random.choice(fresh)
        self._recent.append(tip)
        return tip


__all__ = ["Tip", "TipPicker", "TIPS", "CATEGORIES", "SIT", "STAND"]
