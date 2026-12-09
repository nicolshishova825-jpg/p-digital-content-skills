#!/usr/bin/env python3
"""Prepare a portable HTML editor from a two-card expert brief."""

import argparse
import base64
import html
import json
from pathlib import Path
import re


SKILL = Path(__file__).resolve().parents[1]
FIELD = re.compile(
    r'(<(?P<tag>[a-z][a-z0-9]*)\b[^<>]*\bdata-field="(?P<key>[a-z0-9-]+)"[^<>]*>)'
    r'[^<]*(</(?P=tag)>)'
)


def prepare(brief: dict) -> str:
    post_id = brief["post_id"]
    channel = brief["channel"]
    fields = brief["fields"]
    if not isinstance(post_id, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}", post_id):
        raise ValueError("post_id должен быть коротким ID на латинице, например RU-funnel-v1")
    if channel not in ("RU", "EN"):
        raise ValueError("channel должен быть RU или EN")

    template = (SKILL / "assets" / "expert-pair.html").read_text(encoding="utf-8")
    expected = {match.group("key") for match in FIELD.finditer(template)}
    if not isinstance(fields, dict) or set(fields) != expected:
        raise ValueError("Поля в fields должны совпадать с редактором: " + ", ".join(sorted(expected)))
    if any(not isinstance(value, str) or not value.strip() for value in fields.values()):
        raise ValueError("Для каждого поля нужен готовый текст")

    def replace_field(match: re.Match[str]) -> str:
        return match[1] + html.escape(fields[match["key"]]) + match[4]

    result = FIELD.sub(replace_field, template)
    result = result.replace('data-draft="pestov-expert-pair-demo"', f'data-draft="{post_id}"', 1)

    if channel == "EN":
        identity = {
            "Экспертный пост": "Expert post",
            "Что внутри": "IN THIS POST",
            "Пример": "EXAMPLE",
            "@digital_lesha": "@tgads_expert",
            "Трафик и клиенты": "Followers &amp; Leads on Telegram",
        }
        for russian, english in identity.items():
            result = result.replace(f">{russian}<", f">{english}<")
        avatar = SKILL / "assets" / "channel-en.jpg"
        data_url = "data:image/jpeg;base64," + base64.b64encode(avatar.read_bytes()).decode("ascii")
        result = re.sub(r'data:image/jpeg;base64,[A-Za-z0-9+/=]+', data_url, result, count=2)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        brief = json.loads(args.brief.read_text(encoding="utf-8"))
        result = prepare(brief)
        with args.output.open("x", encoding="utf-8") as file:
            file.write(result)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"{error}\n")
    print(args.output.resolve())


if __name__ == "__main__":
    main()
