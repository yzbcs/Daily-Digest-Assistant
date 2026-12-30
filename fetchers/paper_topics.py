"""标题和完整摘要的本地主题匹配。"""

import re

ALIASES = {
    "rl": r"RL|reinforcement learning|RLHF|RLVR|RLAIF|GRPO|PPO",
    "sft": r"SFT|supervised fine tuning|supervised finetuning",
    "llm agent": r"LLM (?:based )?agents?|language model agents?|agentic LLMs?",
    "llm post-training": r"post training|posttraining",
    "data synthesis": r"data synthesis|synthetic data|data generation",
    "data construction": r"data construction|dataset construction|data curation",
}
LANGUAGE = re.compile(
    r"\b(?:LLMs?|(?:large |small )?language models?|language modeling|"
    r"GPT(?: [345])?|Qwen\d*|Llama\d*|DeepSeek)\b", re.I)
PHYSICAL = re.compile(
    r"\b(?:embodied|robots?|robotic\w*|humanoids?|autonomous (?:driving|vehicles?|cars?)|"
    r"self driving|driverless|driving (?:agents?|polic(?:y|ies)|scenarios?)|"
    r"vision language action|VLAs?|autonomous navigation|motion planning|manipulators?|locomotion|drones?|UAVs?)\b", re.I)


def matched_topics(title, abstract, keywords, llm_only):
    text = re.sub(r"[\s‐‑–—-]+", " ", title + " " + abstract)
    if llm_only and (not LANGUAGE.search(text) or PHYSICAL.search(text)):
        return []
    matched = []
    for kw in keywords:
        literal = re.escape(kw.replace("-", " "))
        pattern = ALIASES.get(kw.lower(), literal) if llm_only else literal
        if re.search(rf"(?<!\w)(?:{pattern})(?!\w)", text, re.I):
            matched.append(kw)
    return matched
