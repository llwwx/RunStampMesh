[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/RunStampMesh/actions/workflows/ci.yml)

<img src="assets/banner.zh-CN.svg" alt="RunStampMesh · 只对照决定复现的配置" width="100%">

**指定嵌套键和列表下标，比对每次运行与基准配置，定位缺失或变动的字段。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

一次复现实验只换了主机，框架和种子保持不变。另一次更新了框架，还缺少首个种子。只比较这两个指定字段即可区分两种情况。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python runstampmesh.py examples/selectors.json --json
```

[输入](examples/selectors.json) → [完整报告](examples/selectors.report.json)，`REVIEW`，退出码 `1`。

<img src="assets/concept.zh-CN.svg" alt="rerun 更换主机后仍通过。drift 将框架从 2.5 改成 2.6，还缺少第一个种子。" width="100%">

> 只选择必须固定的字段。本例允许主机变化，框架和第一个种子必须与基准一致。

<details>
<summary>查看 JSON 示例</summary>

报告中的 `summary`

```json
{"runs":2,"flagged_runs":1,"required_fields":2}
```

</details>

## 通过别名选择嵌套字段

用 `required_paths` 将报告别名映射到非空路径。字符串逐字选对象键，键内的点号不会被拆分。非负整数从 0 开始索引数组。显式 `null` 是有效值。缺键、越界或容器类型错误，在运行记录中记为缺失，在基线中则视为输入错误。别名不能与 `required_equal` 中的字段重名。

第二次运行报告 `changed: ["framework"]` 和 `missing: ["first_seed"]`。报告包含别名、运行 ID 与指纹，仍可能涉及敏感信息。请只使用非机密元数据，另行验证实验是否可复现。

## 为什么用 RunStampMesh

- 依赖版本悄然变化。
- 复跑使用了不同种子。
- 机器相关字段掩盖关键差异。

## 工作原理

逐字段将来源信息序列化为键名有序的 JSON，再对照基线比较指纹，区分字段缺失与值变化。未选中的字段可以不同。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python runstampmesh.py examples/clean.json
python -m pip install .
runstampmesh examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
runstampmesh examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="RunStampMesh 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from runstampmesh import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["runs"][0]["provenance"]["seed"] = 43
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "runs": 1,
  "flagged_runs": 1,
  "required_fields": 2
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
runstampmesh examples/clean.json --json > report.json
```

## 输入与输出

`reference` 为基线对象。`runs` 的每项包含唯一 `id` 和对象 `provenance`。可用 `required_equal` 列出不重复的顶层字段，或用 `required_paths` 指定嵌套字段。两者合计至少选择一项，每条运行记录都应能解析所有选择项。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `reference` | 对象 (2) | 对象 (2) |
| `required_equal` | 数组 (2) | 数组 (2) |
| `runs` | 数组 (1) | 数组 (1) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `runs` | `1` | `1` |
| `flagged_runs` | `0` | `1` |
| `required_fields` | `2` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
runstampmesh [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

按规范化后的 JSON 表示精确比较，例如 `1` 和 `1.0` 的指纹不同。只使用非敏感信息。取值范围很小的敏感字段即使只公开指纹，也可能泄露原值。指纹一致不能证明运行是确定性的。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
