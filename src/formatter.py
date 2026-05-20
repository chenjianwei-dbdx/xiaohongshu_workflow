"""小红书工作流 - 格式转换器"""

import re


class Formatter:
    """格式转换器 - 将 Markdown 转换为小红书格式"""

    EMOJI_MAP = {
        "职场": ["💼", "👔", "📊"],
        "穿搭": ["👗", "🧥", "✨"],
        "美妆": ["💄", "✨", "🌸"],
        "护肤": ["🧴", "✨", "💆"],
        "美食": ["🍜", "🍰", "😋"],
        "旅行": ["✈️", "🌍", "📸"],
        "家居": ["🏠", "🛋️", "✨"],
        "健身": ["💪", "🏃", "🏋️"],
    }

    DEFAULT_EMOJIS = ["✨", "💡", "📌", "👀", "💫"]

    def convert(self, markdown: str) -> str:
        """将 Markdown 转换为小红书格式"""
        if not markdown:
            return ""

        lines = markdown.split("\n")
        result = []

        for i, line in enumerate(lines):
            line = line.strip()

            if not line:
                result.append("")
                continue

            if line.startswith("# "):
                title = line[2:].strip()
                emoji = self._get_context_emoji(title)
                result.append(f"{emoji} {title}")
            elif line.startswith("## "):
                result.append(f"📌 {line[3:].strip()}")
            elif line.startswith("### "):
                result.append(f"▫️ {line[4:].strip()}")
            elif line.startswith("-"):
                result.append(f"▪️ {line[1:].strip()}")
            elif line.startswith("1.") or line.startswith("1、"):
                result.append(f"① {line[2:].strip()}" if len(line) > 2 else line)
            elif line.startswith("```"):
                result.append(line)
            elif "#" in line and not line.startswith("-"):
                line = re.sub(r'(?<!#)#(\w+)', r'#\1', line)
                result.append(line)
            else:
                emoji = self._get_random_emoji() if i > 0 else ""
                result.append(f"{emoji} {line}" if emoji else line)

        output = "\n".join(result)

        output = self._ensure_tags(output)

        return output

    def _get_context_emoji(self, text: str) -> str:
        """根据文本内容获取合适的 emoji"""
        for key, emojis in self.EMOJI_MAP.items():
            if key in text:
                return emojis[0]
        return self.DEFAULT_EMOJIS[0]

    def _get_random_emoji(self) -> str:
        """获取随机 emoji"""
        import random
        return random.choice(self.DEFAULT_EMOJIS)

    def _ensure_tags(self, text: str) -> str:
        """确保包含标签"""
        if "#" not in text:
            tags = ["#小红书", "#分享", "#种草"]
            text = text.rstrip() + "\n\n" + " ".join(tags)
        return text