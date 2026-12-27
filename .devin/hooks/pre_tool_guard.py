#!/usr/bin/env python3
"""Portable pre-tool guard for the unified developer workspace.

This file is generated/copied byte-for-byte into owned projects. It uses only the
Python standard library and must never print secret values, token-bearing URLs,
command lines, or file contents in its output.
"""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

UNITY_DEFAULT_EXTENSIONS = [
    ".unity", ".prefab", ".asset", ".mat", ".meta", ".controller",
    ".anim", ".overrideController", ".playable", ".mask",
]

LOCAL_SECRET_FILES = {
    ".mcp.json", ".mcp.json.bak", "config.local.json", "mcp_config.local.json",
}
PRIVATE_KEY_EXTENSIONS = {".pem", ".key", ".p12", ".pfx", ".crt", ".cer", ".der"}
HIGH_RISK_BASENAMES = {
    "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "credentials", ".netrc", "_netrc",
}
SECRET_DIR_RE = re.compile(r"(^|[\\/])(?:\.?secrets?)([\\/]|$)", re.IGNORECASE)

TOKEN_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"),
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"dop_v1_[A-Za-z0-9]{20,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{20,}"),
    re.compile(r"sk_live_[A-Za-z0-9]{16,}"),
    re.compile(r"rk_live_[A-Za-z0-9]{16,}"),
    re.compile(r"SG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}"),
    re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    re.compile(r"/p/[A-Za-z0-9_-]+/t/[A-Za-z0-9._~-]+"),
    re.compile(r"[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@", re.IGNORECASE),
]

SECRET_ASSIGNMENT_RE = re.compile(
    r"(?im)^\s*(?:export\s+)?[A-Za-z_][A-Za-z0-9_]*"
    r"(?:KEY|TOKEN|SECRET|PASSWORD|PASS|PWD|AUTH|CREDENTIAL|COOKIE)[A-Za-z0-9_]*"
    r"\s*[:=]\s*[\"']?([^\s\"'`#]{8,})"
)
PLACEHOLDER_RE = re.compile(
    r"(?i)(your[-_ ]?(?:key|token|secret|password)|change[-_ ]?me|example|sample|placeholder|"
    r"dummy|test|fake|redacted|xxx+|\*+|<[^>]+>|\$\{[^}]+\})"
)


def project_root():
    configured = os.environ.get("DEVIN_PROJECT_DIR")
    if configured:
        return Path(configured).resolve()
    return Path.cwd().resolve()


def normalize_path(raw):
    if not raw:
        return ""
    value = str(raw).replace("/", "\\")
    try:
        path = Path(raw)
        if path.is_absolute():
            value = str(path.resolve()).replace("/", "\\")
    except Exception:
        pass
    return value.lower()


def path_is_relative_to(path, root):
    try:
        Path(path).resolve().relative_to(Path(root).resolve())
        return True
    except Exception:
        return False


def load_policy_file(path):
    try:
        if Path(path).exists():
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def load_policy(root):
    return load_policy_file(Path(root) / ".devin" / "guard-policy.json")


def extensions_from_policy(policy):
    values = policy.get("protectedWriteExtensions") if isinstance(policy, dict) else None
    if not isinstance(values, list):
        values = UNITY_DEFAULT_EXTENSIONS if isinstance(policy, dict) and policy.get("unitySerializedYaml") else []
    return {str(v).lower() for v in values}


def protected_unity_extensions(root):
    return extensions_from_policy(load_policy(root))


def resolve_target_path(raw, root):
    path = Path(str(raw))
    if not path.is_absolute():
        path = Path(root) / path
    try:
        return path.resolve()
    except Exception:
        return path.absolute()


def find_nearest_policy(raw, root):
    candidate = resolve_target_path(raw, root)
    try:
        start = candidate if candidate.exists() and candidate.is_dir() else candidate.parent
    except Exception:
        start = candidate.parent
    for current in [start, *start.parents]:
        policy_path = current / ".devin" / "guard-policy.json"
        if policy_path.exists():
            return load_policy_file(policy_path)
    return {}


def extensions_for_path(raw, root):
    return extensions_from_policy(find_nearest_policy(raw, root))


def is_placeholder_example_path(norm):
    base = norm.rsplit("\\", 1)[-1]
    return base in {".env.example", ".env.sample", ".env.template"} or base.endswith((".example", ".sample", ".template"))


def is_high_risk_path(path):
    norm = normalize_path(path)
    if not norm:
        return False
    base = norm.rsplit("\\", 1)[-1]
    if is_placeholder_example_path(norm):
        return False
    if base in LOCAL_SECRET_FILES or base in HIGH_RISK_BASENAMES:
        return True
    if base == ".env" or base.startswith(".env."):
        return True
    if Path(base).suffix.lower() in PRIVATE_KEY_EXTENSIONS:
        return True
    if SECRET_DIR_RE.search(norm):
        return True
    return False


def scan_secret_content(text):
    if not isinstance(text, str) or not text:
        return False
    for pattern in TOKEN_PATTERNS:
        if pattern.search(text):
            return True
    for match in SECRET_ASSIGNMENT_RE.finditer(text):
        value = match.group(1).strip()
        if not PLACEHOLDER_RE.search(value):
            return True
    return False


def extension_write_target(command, extensions):
    if not extensions:
        return False
    if not re.search(r"[\w./\\-]+\.(?:" + "|".join(re.escape(x.lstrip('.')) for x in extensions) + r")\b", command, re.IGNORECASE):
        return False
    writer = re.compile(
        r"(?:>>?|2>|tee\b|sed\b[^\r\n]*(?:-i|--in-place)|perl\b[^\r\n]*-pi|"
        r"\b(?:copy|cp|move|mv|xcopy|robocopy)\b|Set-Content\b|Out-File\b|Add-Content\b)",
        re.IGNORECASE,
    )
    return bool(writer.search(command))


def extract_extension_paths(command, extensions):
    if not extensions:
        return []
    alternatives = sorted((re.escape(str(ext).lstrip('.')) for ext in extensions), key=len, reverse=True)
    ext_pattern = "(?:" + "|".join(alternatives) + ")"
    pattern = re.compile(
        r'"(?P<dq>[^"]+?\.(?:' + ext_pattern + r')\b)"'
        + r"|'(?P<sq>[^']+?\.(?:" + ext_pattern + r")\b)'"
        + r'|(?P<bare>[^\s"\'<>|;&]+?\.(?:' + ext_pattern + r')\b)',
        re.IGNORECASE,
    )
    results = []
    for match in pattern.finditer(command):
        value = match.group("dq") or match.group("sq") or match.group("bare")
        if value:
            results.append(value)
    return results


COMMAND_START = (
    r"(?:^|[;&|\n({`]|\s-exec\s)\s*"
    r"(?:(?:sudo|xargs|env|time|nohup|do|then|else|\w+=[^\s;&|]*|cmd(?:\.exe)?\s+/[ck]|(?:ba|z)?sh\s+-c|"
    r"(?:pwsh|powershell)(?:\.exe)?(?:\s+-\w+)*?\s+-c(?:ommand)?)\s+[\"']?)*"
    r"(?:[^\s\"';&|]*[\\/])?"
)


def destructive_command(command):
    patterns = [
        r"\brm\b[^\r\n]*\s-(?:[^\s]*r)[^\s]*",
        r"\brm\b[^\r\n]*\s--recursive\b",
        r"\brmdir\b[^\r\n]*(?:/s|.+-r)",
        r"\b(?:del|erase)\b[^\r\n]*/s",
        r"\bRemove-Item\b[^\r\n]*-Recurse\b",
        r"\bgit\b[^\r\n]*\bpush\b[^\r\n]*(?:--force|-f)\b",
        r"\bgit\b[^\r\n]*\breset\s+--hard\b",
        r"\bgit\b[^\r\n]*\bclean\b[^\r\n]*(?:-[a-zA-Z]*f|--force)",
        r"\b(?:terraform|tofu)\b[^\r\n]*\bdestroy\b",
        r"\bkubectl\b[^\r\n]*\bdelete\b",
        COMMAND_START + r"(?:format(?:\.com|\.exe)?[\"']?\s+(?:/\S+\s+)*[A-Za-z]:|"
        r"diskpart(?:\.exe)?(?=\s*$|\s*[;&|<\n)]|\s+/)|fdisk\s+[-/]|mkfs(?:\.\w+)?\s|dd\s[^;&|\r\n]*\bof=)",
        r"\bClear-Disk\b|\bRemove-Disk\b|\bInitialize-Disk\b|\bFormat-Volume\b",
        r"\brd\b[^\r\n]*/s[^\r\n]*/q|\brd\b[^\r\n]*/q[^\r\n]*/s",
        r"\brm\b[^\r\n]*(?:-rf|-fr)\s+(?:/|[A-Za-z]:[/\\])\s*(?:[;&|]|$)",
    ]
    return any(re.search(pattern, command, re.IGNORECASE) for pattern in patterns)


def command_touches_secret_file(command):
    sensitive = re.compile(
        r"(?:^|[\s\"'`])(?:[^\s\"'`]*[\\/])?(?:\.env(?:\.[^\s\"'`]+)?|id_rsa|id_dsa|id_ecdsa|id_ed25519|"
        r"[^\s\"'`]+\.(?:pem|key|p12|pfx)|\.mcp\.json(?:\.bak)?|config\.local\.json|mcp_config\.local\.json)\b",
        re.IGNORECASE,
    )
    readers = re.compile(
        COMMAND_START + r"(?:cat|type|more|less|head|tail|Get-Content|copy|cp|xcopy|robocopy|openssl|ssh|scp)\b",
        re.IGNORECASE,
    )
    for segment in re.split(r"[;&|\n]", command):
        reader = readers.search(segment)
        if reader and sensitive.search(segment[reader.start():]):
            return True
    return False


def patch_paths_and_content(keys):
    values = keys.values() if isinstance(keys, dict) else [keys]
    text = "\n".join(value for value in values if isinstance(value, str)).replace("\r\n", "\n")
    paths = re.findall(r"(?m)^(?:\*\*\* (?:Add File|Update File|Delete File|Move to):|\+\+\+) (?:b/)?(.+?)\s*$", text)
    added = "\n".join(line[1:] for line in text.split("\n") if line.startswith("+"))
    return paths, [added if paths else text]


def extract_paths_and_content(payload):
    paths = []
    content_parts = []
    if not isinstance(payload, dict):
        return paths, content_parts
    keys = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else payload
    for key in ("file_path", "notebook_path", "path"):
        if isinstance(keys.get(key), str):
            paths.append(keys[key])
    for key in ("content", "new_string", "new_source", "source", "command"):
        if isinstance(keys.get(key), str):
            content_parts.append(keys[key])
    if isinstance(keys.get("edits"), list):
        for item in keys["edits"]:
            if isinstance(item, dict) and isinstance(item.get("new_string"), str):
                content_parts.append(item["new_string"])
    return paths, content_parts


def mcp_tool_parts(tool_name):
    if not isinstance(tool_name, str) or not tool_name.startswith("mcp__"):
        return None, None
    parts = tool_name.split("__", 2)
    if len(parts) != 3 or not parts[1] or not parts[2]:
        return None, None
    return parts[1], parts[2]


def nested_tool_names(value):
    names = []
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith("{"):
            try:
                names.extend(nested_tool_names(json.loads(stripped)))
            except Exception:
                pass
    elif isinstance(value, list):
        for item in value:
            names.extend(nested_tool_names(item))
    elif isinstance(value, dict):
        for key in ("tool", "tool_name", "toolName", "name", "operation"):
            item = value.get(key)
            if isinstance(item, str):
                names.append(item)
        for item in value.values():
            if isinstance(item, (dict, list)):
                names.extend(nested_tool_names(item))
    return names


def check_mcp_payload(tool_name, keys, root):
    server, operation = mcp_tool_parts(tool_name)
    if not server:
        return None
    policy = load_policy(root)
    integrations = policy.get("integrations") if isinstance(policy, dict) else None
    server_policy = integrations.get(server) if isinstance(integrations, dict) else None
    if not isinstance(server_policy, dict):
        return None
    blocked = {str(item).lower() for item in server_policy.get("blockedTools", []) if isinstance(item, str)}
    if operation.lower() in blocked:
        return "Blocked MCP operation denied by this project's integration policy."
    executors = {str(item).lower() for item in server_policy.get("executorTools", []) if isinstance(item, str)}
    if operation.lower() in executors and blocked:
        nested = {str(item).lower() for item in nested_tool_names(keys)}
        if nested & blocked:
            return "Blocked nested MCP executor operation denied by this project's integration policy."
    repository_scope = server_policy.get("repositoryScope")
    if repository_scope and isinstance(keys, dict):
        owner = keys.get("owner")
        repo = keys.get("repo") or keys.get("repository")
        if isinstance(owner, str) and isinstance(repo, str):
            actual = owner.strip("/") + "/" + repo.strip("/")
            scopes = repository_scope if isinstance(repository_scope, list) else [repository_scope]
            if actual.lower() not in {str(item).lower() for item in scopes}:
                return "Blocked MCP operation targeting a repository outside this project's configured scope."
    return None


def check_payload(payload, root=None):
    root = root or project_root()
    tool_name = str(payload.get("tool_name") or payload.get("tool") or "") if isinstance(payload, dict) else ""
    keys = payload.get("tool_input") if isinstance(payload, dict) and isinstance(payload.get("tool_input"), dict) else payload
    paths, content_parts = extract_paths_and_content(payload)
    session_unity_extensions = protected_unity_extensions(root)

    mcp_reason = check_mcp_payload(tool_name, keys, root)
    if mcp_reason:
        return mcp_reason

    if tool_name == "apply_patch":
        paths, content_parts = patch_paths_and_content(keys)

    if tool_name in {"write", "edit", "notebook_edit", "apply_patch"}:
        for path in paths:
            if is_high_risk_path(path):
                return "Blocked write to a high-risk secret or machine-local configuration path."
            suffix = Path(str(path)).suffix.lower()
            target_unity_extensions = set(session_unity_extensions) | extensions_for_path(path, root)
            if suffix in target_unity_extensions:
                return "Blocked direct write to Unity-serialized YAML; use Unity APIs/KitWright instead."
        if scan_secret_content("\n".join(content_parts)):
            return "Blocked content that appears to contain a private key, token, credential, or tokenized endpoint."

    if tool_name in {"exec", "write_to_process"} or (
        tool_name != "apply_patch" and isinstance(keys, dict) and isinstance(keys.get("command"), str)
    ):
        command = keys.get("command", "") if isinstance(keys, dict) else ""
        if tool_name == "write_to_process" and isinstance(keys, dict):
            typed = "".join(str(keys.get(key) or "") for key in ("text_input", "bytes_input"))
            command = re.sub(r"<(?:CR|LF)>", "\n", typed, flags=re.IGNORECASE)
        if scan_secret_content(command):
            return "Blocked shell command because it appears to embed secret-like material."
        if destructive_command(command):
            return "Blocked potentially destructive filesystem, git, cloud, or infrastructure operation."
        if command_touches_secret_file(command):
            return "Blocked shell operation that reads or copies a high-risk secret file."
        command_unity_extensions = set(session_unity_extensions)
        for candidate in extract_extension_paths(command, UNITY_DEFAULT_EXTENSIONS):
            command_unity_extensions.update(extensions_for_path(candidate, root))
        if extension_write_target(command, command_unity_extensions):
            return "Blocked shell command that appears to write Unity-serialized YAML; use Unity APIs/KitWright instead."
    return None


def emit_block(reason):
    print(json.dumps({"decision": "block", "reason": reason}))


def self_test(root=None):
    root = root or Path.cwd().resolve()
    write_payload = {"tool_name": "write", "tool_input": {"file_path": ".env", "content": "example"}}
    assert check_payload(write_payload, root) is not None
    secret_payload = {"tool_name": "write", "tool_input": {"file_path": "x.txt", "content": "token = ghp_" + "a" * 30}}
    assert check_payload(secret_payload, root) is not None
    example_payload = {"tool_name": "write", "tool_input": {"file_path": ".env.example", "content": "TOKEN=<your-token>"}}
    assert check_payload(example_payload, root) is None
    exec_payload = {"tool_name": "exec", "tool_input": {"command": "rm -rf node_modules"}}
    assert check_payload(exec_payload, root) is not None
    windows_exec_payload = {"tool_name": "exec", "tool_input": {"command": "del /s build-cache"}}
    assert check_payload(windows_exec_payload, root) is not None
    benign_exec = {"tool_name": "exec", "tool_input": {"command": "python --version"}}
    assert check_payload(benign_exec, root) is None

    for command in (
        "git log --format=%h", "npm run format", "dotnet format", "grep -E 'format|diskpart' notes.txt",
        "git ls-files | grep -E '\\.env' | head -5", "git rev-parse HEAD && ls .env.example",
    ):
        assert check_payload({"tool_name": "exec", "tool_input": {"command": command}}, root) is None, command
    for command in (
        "format D: /q", "cmd /c format /q D:", "echo ok && sudo dd if=a of=/dev/sda", "diskpart /s wipe.txt",
        "Format-Volume -DriveLetter D", "cat .env", "echo hi; Get-Content .env", "bash -c 'cat .env'",
        "echo $(cat .env)", "Copy-Item .env backup",
    ):
        assert check_payload({"tool_name": "exec", "tool_input": {"command": command}}, root) is not None, command

    typed_delete = {"tool_name": "write_to_process", "tool_input": {"shell_id": "a", "text_input": "rm -rf build"}}
    assert check_payload(typed_delete, root) is not None
    typed_answer = {"tool_name": "write_to_process", "tool_input": {"shell_id": "a", "bytes_input": "y<CR>"}}
    assert check_payload(typed_answer, root) is None
    patches = (
        ("*** Begin Patch\n*** Add File: .env\n+x=1\n*** End Patch", True),
        ("*** Begin Patch\n*** Add File: notes.txt\n+ghp_" + "a" * 30 + "\n*** End Patch", True),
        ("*** Begin Patch\n*** Update File: notes.txt\n-ghp_" + "a" * 30 + "\n+removed\n*** End Patch", False),
    )
    for patch, blocked in patches:
        result = check_payload({"tool_name": "apply_patch", "tool_input": {"input": patch}}, root)
        assert (result is not None) == blocked, "apply_patch self-test"

    with tempfile.TemporaryDirectory() as tmp:
        policy_root = Path(tmp)
        (policy_root / ".devin").mkdir()
        (policy_root / ".devin" / "guard-policy.json").write_text(json.dumps({
            "version": 1,
            "integrations": {
                "github-mcp-server": {
                    "blockedTools": ["delete_repository"],
                    "repositoryScope": "a-popp/example",
                },
                "namecheap-connector": {
                    "blockedTools": ["dns_records_delete"],
                    "executorTools": ["catalog_execute_sensitive_write"],
                },
            },
        }), encoding="utf-8")
        delete_repo = {"tool_name": "mcp__github-mcp-server__delete_repository", "tool_input": {"owner": "a-popp", "repo": "example"}}
        assert check_payload(delete_repo, policy_root) is not None
        nested_delete = {"tool_name": "mcp__namecheap-connector__catalog_execute_sensitive_write", "tool_input": {"tool": "dns_records_delete", "arguments": {}}}
        assert check_payload(nested_delete, policy_root) is not None
        cross_repo = {"tool_name": "mcp__github-mcp-server__push_files", "tool_input": {"owner": "other", "repo": "example"}}
        assert check_payload(cross_repo, policy_root) is not None
        scoped_repo = {"tool_name": "mcp__github-mcp-server__push_files", "tool_input": {"owner": "a-popp", "repo": "example"}}
        assert check_payload(scoped_repo, policy_root) is None
        (policy_root / ".devin" / "guard-policy.json").write_text(json.dumps({
            "version": 1,
            "integrations": {"github-mcp-server": {"repositoryScope": ["a-popp/example", "a-popp/second"]}},
        }), encoding="utf-8")
        second_repo = {"tool_name": "mcp__github-mcp-server__push_files", "tool_input": {"owner": "a-popp", "repo": "second"}}
        assert check_payload(second_repo, policy_root) is None
        assert check_payload(cross_repo, policy_root) is not None
        benign_read = {"tool_name": "mcp__github-mcp-server__get_file_contents", "tool_input": {"owner": "a-popp", "repo": "example"}}
        assert check_payload(benign_read, policy_root) is None
    print("guard self-tests passed")


def main():
    if "--self-test" in sys.argv:
        self_test()
        return 0
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        reason = check_payload(payload)
    except Exception:
        print("Guard could not evaluate this tool call.", file=sys.stderr)
        return 2
    if reason:
        emit_block(reason)
    return 0


if __name__ == "__main__":
    sys.exit(main())
