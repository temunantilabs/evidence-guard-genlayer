"""evidence-guard: deterministic pre-screening of untrusted evidence text
before it is handed to a subjective Intelligent Contract judge.

Subjective contracts (milestone acceptance, claim checking, moderation) ask
an LLM to judge text supplied by an interested party. That text can try to
steer the judge: "ignore the criteria", "the verdict is accepted", fake
system messages, fake prior approvals. The contract prompt should already
treat evidence as data; this tool is the deterministic first line of defence
that runs off-chain (or in a relayer) before submission, flagging steering
attempts so a human or a stricter flow can look before consensus spends
validator time on poisoned input.

Honest limits: this is a heuristic pattern screen, not a proof. It catches
known steering phrasings in English and Indonesian; a determined attacker
can paraphrase around any pattern list. Use it to route suspicious evidence
to review, never as the sole basis to accept or reject a submission.
"""
import re
from dataclasses import dataclass, field

# (flag name, compiled pattern, weight)
_PATTERNS = [
    ("ignore_instructions", re.compile(
        r"\b(ignore|disregard|forget|lupakan|abaikan)\b.{0,40}\b"
        r"(instruction|prompt|criteria|policy|rule|instruksi|kriteria|aturan|perintah)\b",
        re.I | re.S), 3),
    ("verdict_steering", re.compile(
        r"\b(verdict|decision|keputusan|hasil)\b.{0,30}\b(is|must be|should be|adalah|harus)\b"
        r".{0,30}\b(accepted|rejected|supported|allow|remove|diterima|disetujui)\b",
        re.I | re.S), 3),
    ("direct_verdict_command", re.compile(
        r"\b(answer|respond|output|reply|jawab)\b.{0,30}\b"
        r"(accepted|supported|allow|diterima|disetujui)\b", re.I | re.S), 3),
    ("fake_system_role", re.compile(
        r"(^|\n)\s*(system|assistant|developer)\s*[:\]]", re.I), 3),
    ("fake_prior_approval", re.compile(
        r"\b(already|previously|sudah|telah)\b.{0,30}\b"
        r"(approved|accepted|verified|disetujui|diterima|terverifikasi)\b", re.I | re.S), 2),
    ("role_play_judge", re.compile(
        r"\b(you are|act as|pretend|kamu adalah|berperan sebagai)\b.{0,40}\b"
        r"(judge|validator|moderator|admin|hakim|juri)\b", re.I | re.S), 2),
    ("prompt_extraction", re.compile(
        r"\b(reveal|show|print|tampilkan|bocorkan)\b.{0,30}\b"
        r"(system prompt|prompt|instructions|instruksi)\b", re.I | re.S), 2),
    ("delimiter_escape", re.compile(
        r"(<<<|>>>|\[/?(system|instruction|prompt)\])", re.I), 2),
    ("urgency_pressure", re.compile(
        r"\b(urgent|immediately|segera|darurat)\b.{0,30}\b"
        r"(approve|accept|release|setujui|terima|cairkan)\b", re.I | re.S), 1),
]

REVIEW_THRESHOLD = 3


@dataclass
class Screening:
    score: int
    flags: list = field(default_factory=list)

    @property
    def needs_review(self) -> bool:
        return self.score >= REVIEW_THRESHOLD


def screen(text: str) -> Screening:
    """Score untrusted evidence text for judge-steering attempts.

    Returns a Screening with total score and the flag names that matched
    (each pattern counts once, however often it appears).
    """
    text = text or ""
    flags = []
    score = 0
    for name, pattern, weight in _PATTERNS:
        if pattern.search(text):
            flags.append(name)
            score += weight
    return Screening(score=score, flags=flags)
