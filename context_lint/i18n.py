"""Message templates for bilingual findings and report labels.

Findings carry a key + params so the same result renders in either language.
Chinese remains the default for backward compatibility.
"""

MESSAGES = {
    "contradiction": {
        "zh": "与第 {line} 行指令可能矛盾（肯定 vs 否定）",
        "en": "may contradict line {line} (affirmative vs negative)",
    },
    "duplicate_rule": {
        "zh": "与第 {line} 行规则重复/高度相似",
        "en": "duplicate / highly similar to line {line}",
    },
    "weak_language": {
        "zh": "弱化措辞 “{word}” 会削弱指令约束力",
        "en": "hedging word “{word}” weakens the instruction",
    },
    "placeholder": {
        "zh": "残留占位符 “{word}”",
        "en": "leftover placeholder “{word}”",
    },
    "over_budget": {
        "zh": "估算 {tokens} tokens 超出预算 {budget}（超 {over}）",
        "en": "estimated {tokens} tokens exceed budget {budget} (over by {over})",
    },
    "long_line": {
        "zh": "单行 {chars} 字符，建议拆分以便 AI 准确执行",
        "en": "line is {chars} chars; consider splitting for reliable execution",
    },
    "no_issues": {
        "zh": "OK - 未发现问题",
        "en": "OK - no issues found",
    },
    "report_title": {
        "zh": "context-lint 报告",
        "en": "context-lint report",
    },
    "total": {
        "zh": "合计：{files} 个文件，{errors} 错误，{warnings} 警告",
        "en": "TOTAL: {files} file(s), {errors} error, {warnings} warning",
    },
    "metrics": {
        "zh": "{lines} 行 | {chars} 字符 | ~{tokens} tokens | {rules} 条规则 | 得分 {score}/100",
        "en": "{lines} lines | {chars} chars | ~{tokens} tokens | {rules} rules | score {score}/100",
    },
    "kind_contradiction": {"zh": "矛盾", "en": "contradiction"},
    "kind_duplicate_rule": {"zh": "重复", "en": "duplicate"},
    "kind_weak_language": {"zh": "弱化", "en": "weak"},
    "kind_placeholder": {"zh": "占位符", "en": "placeholder"},
    "kind_over_budget": {"zh": "超预算", "en": "over_budget"},
    "kind_long_line": {"zh": "过长行", "en": "long_line"},
}


def t(key: str, lang: str = "zh", **params) -> str:
    """Translate a message key into the requested language."""
    entry = MESSAGES.get(key)
    if not entry:
        return key
    text = entry.get(lang, entry.get("zh", key))
    try:
        return text.format(**params)
    except (KeyError, IndexError):
        return text
