"""解析并保存自动剪辑方案回填。文件按用户和任务隔离，不改现有业务表。"""
from __future__ import annotations

import json
from pathlib import Path
from typing import List

from schemas.auto_edit import PlanBackfill, PlanDrop, PlanLine
from utils.exceptions import BadRequestException, NotFoundException

# 回填文件放在后端 data 目录，避免为此新增数据库迁移
_DATA_ROOT = Path(__file__).resolve().parents[2] / "data" / "auto_edit_backfill"


def _source_kind(label: str) -> str:
    if "事实" in label:
        return "fact"
    if "经验" in label:
        return "experience"
    return "summary"


def _section(raw: str, title: str, next_titles: List[str]) -> str:
    start = raw.find(title)
    if start < 0:
        return ""
    begin = start + len(title)
    end = len(raw)
    for next_title in next_titles:
        index = raw.find(next_title, begin)
        if 0 <= index < end:
            end = index
    return raw[begin:end].strip()


def _field(block: str, label: str) -> str:
    for line in block.splitlines():
        text = line.strip()
        if text.startswith(label):
            return text[len(label):].strip()
    return ""


def _copy_of(raw: str) -> str:
    start = raw.find("文案：")
    if start < 0:
        return ""
    begin = start + len("文案：")
    end = raw.find("看懂了什么：", begin)
    return raw[begin: end if end >= 0 else len(raw)].strip()


def _parse_kept(block: str) -> List[PlanLine]:
    rows: List[PlanLine] = []
    for line in block.splitlines():
        text = line.strip()
        if not text:
            continue
        if text[0].isdigit() and "." in text[:4]:
            text = text.split(".", 1)[1].strip()
        parts = [item.strip() for item in text.split("|", 1)]
        sentence = parts[0]
        purpose = parts[1] if len(parts) > 1 and parts[1] else "接住这一句"
        if sentence:
            rows.append(PlanLine(text=sentence, purpose=purpose))
    return rows


def _parse_dropped(block: str) -> List[PlanDrop]:
    if not block or block == "无":
        return []
    rows: List[PlanDrop] = []
    for line in block.splitlines():
        text = line.strip()
        if not text.startswith("-"):
            continue
        cleaned = text[1:].strip()
        parts = [item.strip() for item in cleaned.split("|", 1)]
        sentence = parts[0]
        reason = parts[1] if len(parts) > 1 and parts[1] else "这句不进入成片。"
        if sentence:
            rows.append(PlanDrop(text=sentence, reason=reason))
    return rows


def _parse_gaps(block: str) -> List[str]:
    if not block or "可以按这个方案剪" in block:
        return []
    rows: List[str] = []
    for line in block.splitlines():
        text = line.strip()
        if text.startswith("-"):
            text = text[1:].strip()
        if text:
            rows.append(text)
    return rows


def parse_plan_backfill(raw_text: str) -> PlanBackfill:
    """把回填原文解析成方案。缺标题、开头或留下的原话时拒绝。"""
    text = (raw_text or "").strip()
    if not text:
        raise BadRequestException("请先粘贴剪辑结果")
    understood = _section(text, "看懂了什么：", ["开头："])
    opening = _section(text, "开头：", ["留下的原话："])
    kept = _parse_kept(_section(text, "留下的原话：", ["去掉的原话："]))
    dropped = _parse_dropped(_section(text, "去掉的原话：", ["还缺什么："]))
    gaps = _parse_gaps(_section(text, "还缺什么：", ["取舍："]))
    plan = PlanBackfill(
        title=_field(text, "标题："),
        topic=_field(text, "选题："),
        copy=_copy_of(text),
        before=_field(understood, "看之前："),
        after=_field(understood, "看到之后："),
        quote=_field(understood, "原话："),
        limit=_field(understood, "限定："),
        sourceKind=_source_kind(_field(understood, "来源：")),  # type: ignore[arg-type]
        openingText=_field(opening, "选用："),
        openingReason=_field(opening, "理由："),
        unusedOpening=_field(opening, "未用："),
        kept=kept,
        dropped=dropped,
        gaps=gaps,
        tradeoff=_section(text, "取舍：", []),
    )
    if not plan.title or not plan.topic or not plan.copy:
        raise BadRequestException("回填内容需要包含标题、选题和文案")
    if not plan.openingText or not plan.kept:
        raise BadRequestException("回填内容需要包含选用的开头和留下的原话")
    return plan


def _record_path(user_id: int, task_id: str) -> Path:
    return _DATA_ROOT / str(user_id) / f"{task_id}.json"


def save_plan_backfill(user_id: int, task_id: str, raw_text: str) -> dict:
    """解析并写入当前用户的任务回填。"""
    plan = parse_plan_backfill(raw_text)
    path = _record_path(user_id, task_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "taskId": task_id,
        "rawText": raw_text,
        "plan": plan.model_dump(),
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def load_plan_backfill(user_id: int, task_id: str) -> dict:
    """读取当前用户某个任务的回填。没有记录时返回 404。"""
    path = _record_path(user_id, task_id)
    if not path.exists():
        raise NotFoundException("还没有这条任务的回填方案")
    return json.loads(path.read_text(encoding="utf-8"))
