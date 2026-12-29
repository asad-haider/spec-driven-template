from pathlib import Path
from string import Template

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
AUTONOMOUS_MODE = "autonomous-mode"

PromptValues = dict[str, str]


def render(step: str, values: PromptValues) -> str:
    header = "\n".join(f"{key.upper()}: {value}" for key, value in values.items())
    body = [_template(AUTONOMOUS_MODE), _template(step)]
    return "\n\n".join([f"AUTONOMOUS RUN\nSTEP: {step}\n{header}", *(part.safe_substitute(values) for part in body)])


def _template(name: str) -> Template:
    return Template((PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8"))
