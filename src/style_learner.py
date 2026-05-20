"""小红书工作流 - 风格学习器"""

import json
import re
from pathlib import Path
from typing import List, Dict, Optional


class StyleLearner:
    """风格学习器 - 从爆款帖子提取风格和内容特征"""

    def __init__(self, output_dir: Path):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def extract_features(self, post: str) -> dict:
        """提取帖子风格特征"""
        lines = post.split("\n")
        title = ""
        body = []

        for line in lines:
            line = line.strip()
            if not line:
                continue
            if line.startswith("# "):
                title = line[2:].strip()
                continue
            if not title:
                title = line[:50]
            body.append(line)

        title_features = self._extract_title_features(title)
        body_structure = self._extract_body_structure("\n".join(body))
        tag_patterns = self._extract_tag_patterns(post)
        emoji_ratio = self._calculate_emoji_ratio(post)
        expressions = self._extract_expressions("\n".join(body))

        return {
            "title_pattern": title_features.get("pattern", ""),
            "title_has_number": title_features.get("has_number", False),
            "emoji_ratio": emoji_ratio,
            "tags": tag_patterns,
            "structure": body_structure.get("pattern", ""),
            "tone": body_structure.get("tone", "亲和"),
            "expressions": expressions,
        }

    def extract_content(self, post: str) -> dict:
        """提取帖子内容特征"""
        lines = post.split("\n")
        title = ""
        body_lines = []
        tags = []

        for line in lines:
            line = line.strip()
            if not line:
                continue
            if line.startswith("# "):
                title = line[2:].strip()
            elif line.startswith("#"):
                tags.append(line.strip())
            else:
                body_lines.append(line)

        content_patterns = self._extract_content_patterns("\n".join(body_lines))

        return {
            "title": title,
            "body_lines": body_lines,
            "tags": tags,
            "paragraph_count": len([l for l in body_lines if l]),
            "content_patterns": content_patterns,
            "raw_text": post,
        }

    def _extract_title_features(self, title: str) -> dict:
        """提取标题特征"""
        has_number = bool(re.search(r"\d", title))
        has_emoji = any(ord(c) > 0x1F300 for c in title)
        has_punctuation = "！" in title or "？" in title

        patterns = []
        if has_number:
            patterns.append("数字")
        if has_emoji:
            patterns.append("emoji")
        if has_punctuation:
            patterns.append("感叹")

        return {
            "pattern": "+".join(patterns) if patterns else "普通",
            "has_number": has_number,
            "has_emoji": has_emoji,
        }

    def _extract_body_structure(self, body: str) -> dict:
        """提取正文结构"""
        lines = [l for l in body.split("\n") if l.strip()]

        has_intro = any("今天" in l or "分享" in l or "来" in l for l in lines[:2])
        has_list = any(re.match(r"^\d[.、]", l) or l.startswith("✨") for l in lines)
        has_summary = any("总结" in l or "以上就是" in l or "希望" in l for l in lines[-2:])

        patterns = []
        if has_intro:
            patterns.append("总")
        if has_list:
            patterns.append("分")
        if has_summary:
            patterns.append("总")

        return {
            "pattern": "总分总" if len(patterns) >= 2 else "自由",
            "tone": "亲和" if has_intro else "专业",
            "line_count": len(lines),
        }

    def _extract_tag_patterns(self, text: str) -> list:
        """提取标签模式"""
        tags = re.findall(r"#(\w+)", text)
        return list(set(tags)) if tags else []

    def _extract_expressions(self, text: str) -> list:
        """提取常用表达"""
        expressions = []

        intro_patterns = [
            r"今天.*分享",
            r"最近.*问",
            r"来聊聊",
            r"教你",
            r"千万别",
        ]
        for p in intro_patterns:
            match = re.search(p, text)
            if match:
                expressions.append(match.group()[:30])

        sentence_endings = re.findall(r"[。！？]['\"]?", text)
        if len(sentence_endings) >= 3:
            expressions.append(f"平均句长: {len(text) // max(len(sentence_endings), 1)}字")

        return expressions[:10]

    def _extract_content_patterns(self, text: str) -> dict:
        """提取内容结构模式"""
        lines = [l for l in text.split("\n") if l.strip()]

        paragraphs = []
        current = []
        for line in lines:
            if len(line) > 50:
                if current:
                    paragraphs.append(" ".join(current))
                    current = []
                paragraphs.append(line[:100])
            else:
                current.append(line)

        return {
            "paragraph_count": len(paragraphs),
            "avg_line_length": sum(len(l) for l in lines) // max(len(lines), 1),
            "has_lists": any(re.match(r"^\d[.、]", l) or l.startswith("-") for l in lines),
        }

    def _calculate_emoji_ratio(self, text: str) -> float:
        """计算 emoji 比例"""
        emoji_count = sum(1 for c in text if ord(c) > 0x1F300)
        char_count = len(text) or 1
        return round(emoji_count / char_count, 3)

    def learn(self, post: str, name: str) -> str:
        """学习帖子（风格 + 内容）"""
        style_features = self.extract_features(post)
        content_features = self.extract_content(post)

        style_data = {
            "name": name,
            **style_features,
            "content": content_features,
            "learned_at": self._get_timestamp(),
        }

        return self.save_style(name, style_data)

    def learn_from_multiple(self, posts: List[str], name: str) -> str:
        """从多个帖子学习"""
        all_style_features = []
        all_content = []

        for post in posts:
            style_features = self.extract_features(post)
            content_features = self.extract_content(post)
            all_style_features.append(style_features)
            all_content.append(content_features)

        emoji_ratios = [f["emoji_ratio"] for f in all_style_features]
        all_tags = []
        for f in all_style_features:
            all_tags.extend(f.get("tags", []))

        merged = {
            "name": name,
            "title_pattern": all_style_features[0].get("title_pattern", ""),
            "emoji_ratio": sum(emoji_ratios) / len(emoji_ratios) if emoji_ratios else 0,
            "tags": list(set(all_tags))[:20],
            "structure": "总分总",
            "expressions": all_style_features[0].get("expressions", []),
            "source_count": len(posts),
            "samples": all_content[:5],
            "learned_at": self._get_timestamp(),
        }
        return self.save_style(name, merged)

    def save_style(self, name: str, style_data: dict) -> str:
        """保存风格（含内容）"""
        style_path = self.output_dir / f"{name}.json"
        with open(style_path, "w", encoding="utf-8") as f:
            json.dump(style_data, f, ensure_ascii=False, indent=2)
        return name

    def load_style(self, name: str) -> dict | None:
        """加载风格"""
        style_path = self.output_dir / f"{name}.json"
        if not style_path.exists():
            return None
        with open(style_path, encoding="utf-8") as f:
            return json.load(f)

    def list_styles(self) -> list:
        """列出所有风格"""
        styles = []
        for path in self.output_dir.glob("*.json"):
            with open(path, encoding="utf-8") as f:
                style_data = json.load(f)
                style_data["name"] = path.stem
                styles.append(style_data)
        return styles

    def apply_style_to_prompt(self, base: str, style: dict) -> str:
        """应用风格到 prompt"""
        result = base

        if "emoji_ratio" in style:
            emoji_level = "高" if style["emoji_ratio"] > 0.1 else "低"
            result += f"，需要{emoji_level}密度 emoji"

        if "tags" in style and style["tags"]:
            tags_hint = "，".join(style["tags"][:3])
            result += f"，使用标签：{tags_hint}"

        if "structure" in style:
            result += f"，结构采用：{style['structure']}"

        if "expressions" in style and style["expressions"]:
            result += f"，参考表达：{style['expressions'][0] if style['expressions'] else ''}"

        return result

    def get_style_params(self, name: str) -> dict:
        """获取风格参数"""
        style = self.load_style(name)
        if not style:
            return {}

        return {
            "emoji_level": "high" if style.get("emoji_ratio", 0) > 0.1 else "medium",
            "tags": style.get("tags", []),
            "structure": style.get("structure", "总分总"),
            "title_pattern": style.get("title_pattern", ""),
            "expressions": style.get("expressions", []),
        }

    def get_style_content(self, name: str) -> dict | None:
        """获取风格对应的内容样本"""
        style = self.load_style(name)
        if not style:
            return None
        return style.get("content") or style.get("samples", [])

    def _get_timestamp(self) -> str:
        """获取时间戳"""
        from datetime import datetime
        return datetime.now().isoformat()