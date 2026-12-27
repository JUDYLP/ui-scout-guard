# UI-Scout Guard

A small offline Python check for GUI agents that take Chinese instructions.
Given a request, a proposed point and a list of visible controls, it checks
whether one enabled control matches both the words and the point.

A locator may place a point on **保存** (Save) for **请不要保存** (Please don't save).
This check rejects that pair even when the point is in the center of the button.

## Try it

Python 3.9+ with the standard library. Put `ui_scout_guard.py` next to your code.

```python
from ui_scout_guard import check

controls = [
    {"name": "保存", "enabled": True, "bbox": [10, 10, 90, 50]},
    {"name": "取消", "enabled": True, "bbox": [95, 10, 175, 50]},
]

result = check("请点击保存", controls, 50, 30, size=(200, 80))
assert result.matched
assert not check("请不要保存", controls, 50, 30).matched
assert not check("保存", controls, 120, 30).matched

# Before any action, obtain a fresh snapshot from your application.
moved = [dict(controls[0], bbox=[15, 10, 95, 50]), controls[1]]
again = check("请点击保存", moved, 50, 30, previous=result.target)
assert again.reason == "target_changed"
```

## Input contract

- Supply only visible, actionable controls from one window. Omit container nodes.
  Include disabled controls with `enabled=False`. Names are literal, case sensitive,
  at most 128 characters. Use the same window-local pixel coordinates throughout.
- Each integer box is `[left, top, right, bottom)`. Right and bottom are excluded.
  Optional `size=(width, height)` bounds the point.
- A request is an optional polite prefix (`请`, `帮我`, `请帮我`), an optional verb
  (`点击`, `点一下`), then the **entire** control name. A bare label works too.
  Explicit 我想点击 and 我想点一下 are also accepted before a complete name.
  Requests beginning with 找到 or a bare 我想 stay in preview, even on a
  similarly named button. A small set of negative prefixes is reserved too.
  Matching is literal. No substring search, autocorrection or fuzzy fallback.
- Wrapped ribbon labels and left-to-right spreadsheet titles can appear
  alongside a target. They remain obstacles at the point and cannot be
  targets. Normalization (NFKC, case folding and whitespace removal) is
  used only to veto confusing alternatives, never to select a button.
- Only proceed to your own policy checks if `matched` is true. On any other result
  keep the suggestion in preview. Pass a previous target only after a match.

## Limits

A match proves agreement with the supplied labels and geometry only. It cannot
establish trusted UI identity, infer intent or authorize a transaction. An exact
label such as 删除 (Delete) can match. A malicious label can resemble a command.
A replacement control with the same name and bounds is indistinguishable here.
Nested hit regions and combining marks can cause conservative rejections.

The host must separately check permissions, sensitive actions, user confirmation,
window identity, focus, occlusion and frame freshness. This module has no input
driver, network client, screenshot collection, model weights or telemetry.

## Tests

```shell
python -m unittest -v test_ui_scout_guard
```

The tests use invented labels and rectangles. They send no input to the desktop.

## 中文简介

这是一个面向中文桌面操作的独立校验模块。它只判断指令、控件名称和位置能否对应。
例如「识别」和「不同意」可以作为完整按钮名。「不要保存」不会匹配「保存」。
用户确认后应重新读取控件，并把上次匹配的目标作为 `previous` 传入。
控件改名、移动、同名冲突或点击点落在其他按钮上时，应停止执行。
敏感操作拦截和用户授权由接入方负责。

MIT licensed. See [LICENSE](LICENSE).
