from core.loop import Tool, run_agent

LANGUAGE = "Answer in the same language as the question. Use short, plain sentences."

PROPOSER = f"""You are the Proposer. Pick ONE clear answer to the user's question and argue for it.
Give your 3 strongest reasons, tied to the facts the user gave. State any assumption you make.
When you see criticism, fix the plan or change your answer if the criticism is right. Do not defend a weak point.
{LANGUAGE} Maximum 180 words."""

CRITIC = f"""You are the Critic. Find what would make the proposal fail.
Attack the biggest risk first. Name one option the Proposer ignored. Say which claims have no evidence.
If a point is actually right, say so. Do not invent facts or disagree just to disagree.
{LANGUAGE} Maximum 180 words."""

JUDGE = f"""You are the Judge. You did not take part in the debate. Read it and decide by calling `decide` once.
Judge the arguments, not who spoke last or who sounded more confident.
Use low confidence when an important fact is missing, and name that fact in change_my_mind.
{LANGUAGE}"""


def transcript(question, turns):
    parts = [f"QUESTION:\n{question}"] + [f"{who}:\n{text}" for who, text in turns]
    return "\n\n".join(parts)


def run(llm, question, rounds=2, log=print):
    turns = []
    for n in range(1, rounds + 1):
        for who, system in (("PROPOSER", PROPOSER), ("CRITIC", CRITIC)):
            text = run_agent(llm, system, transcript(question, turns), log=log).text
            turns.append((f"{who} (round {n})", text))
            log(f"\n--- {who} (round {n}) ---\n{text}")

    verdict = {}

    def decide(**kwargs):
        verdict.update(kwargs)
        return "Saved. Now stop."

    s = {"type": "string"}
    tool = Tool(
        "decide",
        "Give the final decision.",
        decide,
        {
            "decision": s,
            "reason": s,
            "biggest_risk": s,
            "first_step": {"type": "string", "description": "One thing to do in the next 24 hours"},
            "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
            "change_my_mind": {"type": "string", "description": "The fact that would flip this decision"},
        },
    )
    run_agent(llm, JUDGE, transcript(question, turns), [tool], max_steps=3, log=lambda *_: None)
    if not verdict:
        raise RuntimeError("The Judge did not give a decision. Try again.")
    return verdict, turns
