import json
from dataclasses import dataclass, field
from typing import Callable


@dataclass
class Tool:
    name: str
    description: str
    run: Callable[..., object]
    params: dict = field(default_factory=dict)
    risk: Callable[[dict], str | None] = lambda args: None

    def schema(self):
        return {
            "type": "object",
            "properties": self.params,
            "required": list(self.params),
        }


@dataclass
class Call:
    name: str
    args: dict
    id: str | None = None


@dataclass
class Reply:
    text: str = ""
    calls: list[Call] = field(default_factory=list)
    raw: object = None


@dataclass
class Result:
    text: str
    steps: int
    stopped: str


def ask_human(question):
    try:
        return input(f"\n  APPROVE? {question} [y/N] ").strip().lower() == "y"
    except EOFError:
        return False


def execute(call, tools, approve):
    tool = tools.get(call.name)
    if tool is None:
        return {"error": f"Unknown tool: {call.name}"}
    try:
        reason = tool.risk(call.args)
        if reason and not approve(reason):
            return {"error": f"The human said no to: {reason}. Do not retry it."}
        return {"result": tool.run(**call.args)}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {str(e)[:500]}"}


def run_agent(llm, system, goal, tools=(), max_steps=20, approve=ask_human, log=print, one_at_a_time=False):
    by_name = {t.name: t for t in tools}
    history = [{"role": "user", "text": goal}]
    seen = {}

    for step in range(1, max_steps + 1):
        try:
            reply = llm.generate(system, history, list(tools))
        except Exception as e:
            if step == 1:
                raise
            return Result(f"Stopped: the AI call failed ({str(e)[:200]}).", step, "error")
        history.append({"role": "model", "reply": reply})

        if not reply.calls:
            return Result(reply.text, step, "done")

        results = []
        for n, call in enumerate(reply.calls):
            if one_at_a_time and n:
                results.append((call, {"error": "Skipped. Do one action at a time, then read the new page."}))
                continue
            key = json.dumps([call.name, call.args], sort_keys=True, default=str)
            log(f"  [{step}] {call.name} {json.dumps(call.args, ensure_ascii=False, default=str)[:160]}")
            output = execute(call, by_name, approve)
            if "error" in output:
                log(f"      ! {output['error']}")
            fingerprint = json.dumps(output, sort_keys=True, default=str)
            last, count = seen.get(key, (None, 0))
            count = count + 1 if last == fingerprint else 1
            seen[key] = (fingerprint, count)
            if count >= 3:
                return Result("Stopped: the agent kept repeating the same step.", step, "stuck")
            results.append((call, output))
        history.append({"role": "tool", "results": results})

    return Result("Stopped: ran out of steps.", max_steps, "max_steps")
