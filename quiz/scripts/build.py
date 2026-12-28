"""Validate a quiz bank and render its self-contained inline HTML fragment."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re


TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "quiz.html"


def require(condition, path, message):
    if not condition:
        raise ValueError(f"{path}: {message}")


def text(value, path):
    require(isinstance(value, str) and value.strip(), path, "需要非空字符串")


def array(value, path):
    require(isinstance(value, list) and value, path, "需要非空数组")
    return value


def strings(value, path):
    for i, s in enumerate(array(value, path)):
        text(s, f"{path}[{i}]")


def positive_int(value, path):
    require(type(value) is int and 0 < value < 2**53, path, "需要正整数")
    return value


def fields(obj, path, names):
    require(isinstance(obj, dict), path, "需要对象")
    unknown = obj.keys() - set(names.split())
    require(not unknown, path, "未知字段 " + ", ".join(sorted(unknown)))


def validate_table(table, path):
    fields(table, path, "title header rows")
    if "title" in table:
        text(table["title"], path + ".title")
    strings(table.get("header"), path + ".header")
    width = len(table["header"])
    for i, row in enumerate(array(table.get("rows"), path + ".rows")):
        loc = f"{path}.rows[{i}]"
        require(isinstance(row, list) and len(row) == width, loc, f"需要 {width} 列")
        for j, cell in enumerate(row):
            ok = isinstance(cell, str) or (
                type(cell) in (int, float) and math.isfinite(cell)
            )
            require(ok, f"{loc}[{j}]", "表格单元格需为字符串或有限数值")


def validate_question(q, path):
    fields(q, path, "q cn en key options rubric points source table")
    text(q.get("q"), path + ".q")
    require("cn" in q or "en" in q, path, "至少提供 cn 或 en 参考答案")
    for field in ("cn", "en", "source"):
        if field in q:
            text(q[field], path + "." + field)
    if "table" in q:
        validate_table(q["table"], path + ".table")
    if "key" not in q:
        require("options" not in q, path, "有选项时必须提供 key")
        strings(q.get("rubric"), path + ".rubric")
        n = len(q["rubric"])
        points = positive_int(q.setdefault("points", n), path + ".points")
        require(points == n, path + ".rubric", f"每项 1 分，需要 {points} 项")
        return

    require("rubric" not in q, path, "客观题不使用 rubric")
    positive_int(q.setdefault("points", 1), path + ".points")
    text(q["key"], path + ".key")
    key = q["key"].strip().upper()
    if "options" not in q:
        require(key in ("T", "F"), path + ".key", "判断题用 T 或 F，选择题需提供 options")
        q.update(options=["True", "False"], key=key, tf=True)
        return
    options = q["options"]
    strings(options, path + ".options")
    require(2 <= len(options) <= 12, path + ".options", "需要 2 至 12 个选项")
    require(len({s.strip() for s in options}) == len(options), path + ".options", "选项重复")
    allowed = "ABCDEFGHIJKL"[:len(options)]
    require(all(ch in allowed for ch in key) and len(set(key)) == len(key),
            path + ".key", f"答案需由 {allowed} 中不重复的字母组成，如 A 或 AB")
    q["key"] = "".join(sorted(key))


def normalize(data):
    fields(data, "$", "title mode sets groupSize questions")
    text(data.get("title"), "$.title")
    require(data.setdefault("mode", "drill") in ("drill", "exam"), "$.mode", "请用 drill 或 exam")
    if "sets" in data:
        require("groupSize" not in data and "questions" not in data, "$",
                "sets 与 groupSize + questions 两种格式请任选一种")
    else:
        n = positive_int(data.pop("groupSize", None), "$.groupSize")
        qs = array(data.pop("questions", None), "$.questions")
        data["sets"] = [
            {"name": f"第 {i // n + 1} 组", "sections": [
                {"name": "专项练习", "questions": qs[i:i+n]}
            ]} for i in range(0, len(qs), n)
        ]
    for i, paper in enumerate(array(data["sets"], "$.sets")):
        loc = f"$.sets[{i}]"
        fields(paper, loc, "name sections")
        text(paper.get("name"), loc + ".name")
        for j, sec in enumerate(array(paper.get("sections"), loc + ".sections")):
            path = f"{loc}.sections[{j}]"
            fields(sec, path, "name choose total questions")
            text(sec.get("name"), path + ".name")
            questions = array(sec.get("questions"), path + ".questions")
            for k, q in enumerate(questions):
                validate_question(q, f"{path}.questions[{k}]")
            count = positive_int(sec.setdefault("choose", len(questions)), path + ".choose")
            require(count <= len(questions), path + ".choose", "选答数超过题数")
            if count < len(questions):
                require(len({q["points"] for q in questions}) == 1, path, "选答题分值须一致")
            total = sec.setdefault("total", sum(q["points"] for q in questions[:count]))
            require(type(total) in (int, float) and 0 < total < 2**53, path + ".total",
                    "需要正的有限分值")
    return data


def unique_fields(pairs):
    obj = {}
    for key, val in pairs:
        require(key not in obj, key, "JSON 字段重复")
        obj[key] = val
    return obj


def build(source, output, force):
    require(output.suffix.lower() == ".html", output, "请使用 .html 扩展名")
    require(not output.is_symlink(), output, "输出不能是符号链接")
    require(output.resolve() not in {source.resolve(), TEMPLATE.resolve(), Path(__file__).resolve()},
            output, "不能覆盖输入、模板或脚本")
    if output.exists():
        require(force, output, "输出已存在，指定 --force 才可覆盖")
        require(not any(output.samefile(p) for p in (source, TEMPLATE, __file__)),
                output, "不能覆盖输入、模板或脚本的硬链接")
    data = normalize(json.loads(source.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields))
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    payload = re.sub(r"[<>&\u2028\u2029]", lambda m: "\\u%04x" % ord(m.group()), payload)
    uid = hashlib.sha256((str(output.resolve()) + "\0" + payload).encode()).hexdigest()[:16]
    template = TEMPLATE.read_text(encoding="utf-8")
    require(template.count("__QUIZ_DATA__") == 1 and "__QUIZ_ID__" in template,
            TEMPLATE, "模板需包含唯一的 __QUIZ_DATA__ 和至少一个 __QUIZ_ID__")
    html = template.replace("__QUIZ_ID__", "quiz-" + uid).replace("__QUIZ_DATA__", payload)
    encoded = html.encode("utf-8")
    require(len(encoded) < 1_000_000, output, "超过大小限制，请将题组分开生成")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb" if force else "xb") as handle:
        handle.write(encoded)
    count = sum(len(s["questions"]) for p in data["sets"] for s in p["sections"])
    print(f"{output.resolve()} | {len(data['sets'])} 组 | {count} 题 | {len(encoded)} bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    try:
        build(args.input, args.output, args.force)
    except (OSError, ValueError, OverflowError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
