import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ROLES = ("writer", "spec_reviewer", "implementer", "code_reviewer", "acceptance")
PROMPT_AS_ARG = "arg"
PROMPT_ON_STDIN = "stdin"
DEFAULT_SPEC_DIR = "docs/specs"
RUN_KEYS = ("branch_prefix", "spec_dir")
GATE_KEYS = ("verify_spec_block", "slice", "full", "protected", "test_globs", "command_timeout_minutes")
DEFAULT_TEST_GLOBS = ("**/*.test.*", "**/*.spec.*", "**/test_*.py", "**/*_test.*", "tests/**", "test/**")


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Profile:
    name: str
    command: tuple[str, ...]
    model_args: tuple[str, ...] = ()
    prompt: str = PROMPT_AS_ARG
    prompt_flag: str = ""
    verified: bool = True


@dataclass(frozen=True)
class Caps:
    max_steps: int = 200
    max_hours: float = 12.0
    step_timeout_minutes: float = 45
    max_step_retries: int = 2
    max_fix_attempts: int = 3
    max_review_rounds: int = 3
    max_acceptance_rounds: int = 3


@dataclass(frozen=True)
class Gates:
    verify_spec_block: bool = True
    slice: tuple[str, ...] = ()
    full: tuple[str, ...] = ()
    protected: tuple[str, ...] = ()
    test_globs: tuple[str, ...] = DEFAULT_TEST_GLOBS
    command_timeout_minutes: float = 30


@dataclass(frozen=True)
class Settings:
    root: Path
    config_path: Path
    branch_prefix: str
    spec_dir: str
    caps: Caps
    gates: Gates
    role_profiles: dict[str, Profile]
    role_models: dict[str, str] = field(default_factory=dict)

    @property
    def autopilot_dir(self) -> Path:
        return self.root / "docs" / "autopilot"

    @property
    def queue_path(self) -> Path:
        return self.autopilot_dir / "queue.json"

    @property
    def runs_dir(self) -> Path:
        return self.root / ".autopilot" / "runs"


def load_settings(root: Path, config_path: Path, profiles_path: Path) -> Settings:
    config = _read_toml(config_path)
    profiles = _load_profiles(_read_toml(profiles_path) | config.get("profiles", {}))
    run = config.get("run", {})
    return Settings(
        root=root,
        config_path=config_path,
        branch_prefix=run.get("branch_prefix", "autopilot/"),
        spec_dir=run.get("spec_dir", DEFAULT_SPEC_DIR),
        caps=_load_caps(run),
        gates=_load_gates(config.get("gates", {})),
        role_profiles=_assign_roles(config.get("roles", {}), profiles),
        role_models=dict(config.get("models", {})),
    )


def _read_toml(path: Path) -> dict:
    if not path.is_file():
        raise ConfigError(f"missing config file: {path}")
    with path.open("rb") as handle:
        try:
            return tomllib.load(handle)
        except tomllib.TOMLDecodeError as invalid:
            raise ConfigError(f"{path} is not valid TOML: {invalid}") from invalid


def _load_profiles(raw: dict) -> dict[str, Profile]:
    profiles = {}
    for name, entry in raw.items():
        if not entry.get("command"):
            raise ConfigError(f"profile '{name}' has no command")
        prompt = entry.get("prompt", PROMPT_AS_ARG)
        if prompt not in (PROMPT_AS_ARG, PROMPT_ON_STDIN):
            raise ConfigError(f"profile '{name}' prompt must be '{PROMPT_AS_ARG}' or '{PROMPT_ON_STDIN}'")
        profiles[name] = Profile(
            name=name,
            command=tuple(entry["command"]),
            model_args=tuple(entry.get("model_args", ())),
            prompt=prompt,
            prompt_flag=entry.get("prompt_flag", ""),
            verified=entry.get("verified", True),
        )
    return profiles


def _assign_roles(roles: dict, profiles: dict[str, Profile]) -> dict[str, Profile]:
    assigned = {}
    for role in ROLES:
        name = roles.get(role)
        if name is None:
            raise ConfigError(f"[roles] is missing '{role}'")
        if name not in profiles:
            raise ConfigError(f"role '{role}' uses unknown profile '{name}'")
        assigned[role] = profiles[name]
    return assigned


def _load_caps(run: dict) -> Caps:
    known = Caps.__dataclass_fields__
    _reject_unknown("run", run, tuple(known) + RUN_KEYS)
    caps = {key: value for key, value in run.items() if key in known}
    for key, value in caps.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise ConfigError(f"[run] {key} must be a positive number, got {value!r}")
    return Caps(**caps)


def _load_gates(raw: dict) -> Gates:
    _reject_unknown("gates", raw, GATE_KEYS)
    return Gates(
        verify_spec_block=raw.get("verify_spec_block", True),
        slice=tuple(raw.get("slice", ())),
        full=tuple(raw.get("full", ())),
        protected=tuple(raw.get("protected", ())),
        test_globs=tuple(raw.get("test_globs", DEFAULT_TEST_GLOBS)),
        command_timeout_minutes=raw.get("command_timeout_minutes", 30),
    )


def _reject_unknown(table: str, raw: dict, known: tuple[str, ...]) -> None:
    unknown = sorted(set(raw) - set(known))
    if unknown:
        raise ConfigError(f"[{table}] has unknown keys: {', '.join(unknown)}")
