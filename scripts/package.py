#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""project-archive 文件包脚本

init  新建项目文件包及默认本地Git；大型素材保留原位，不纳入Git。

默认阶段文件夹（可用 --stages 逗号分隔覆盖）：
  01_过程稿_临时资料 / 02_codex执行 / 03_最终版
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

TEXT_PATTERNS = [
    '*.md', '*.txt', '*.rst', '*.py', '*.js', '*.jsx', '*.ts', '*.tsx',
    '*.html', '*.css', '*.scss', '*.less', '*.vue', '*.svelte', '*.json',
    '*.yaml', '*.yml', '*.toml', '*.ini', '*.cfg', '*.xml', '*.svg',
    '*.sh', '*.ps1', '*.cmd', '*.bat', '*.srt', '*.vtt', '*.ass', '*.ssa',
    '*.tex', '*.bib', '*.sty', '*.cls', '*.sql', '*.r', '*.R', '*.c', '*.h',
    '*.cpp', '*.hpp', '*.cs', '*.go', '*.rs', '*.java', '*.kt', '*.swift',
    '*.dart', '*.lock', '*.motion', 'Dockerfile', 'Makefile', 'LICENSE',
    'LICENSE.*', 'NOTICE', '.editorconfig', '.gitkeep', '.gitignore', '.gitattributes',
]
EXCLUDE_PATTERNS = [
    '**/node_modules/', '**/.venv/', '**/venv/', '**/__pycache__/',
    '**/.cache/', '**/.next/', '**/.nuxt/', '**/dist/', '**/build/',
    '**/render-cache/', '**/渲染缓存/', '**/剪映草稿/',
    '**/*draft_content.json*', '**/*draft_meta_info.json*',
    '**/.env', '**/.env.*', '**/credentials*.json', '**/*service-account*.json',
    '**/secrets/', '**/*.pem', '**/*.key', '**/*.p12', '**/*.pfx',
    '**/.DS_Store', '**/Thumbs.db',
]


def gitignore_template():
    return '\n'.join([
        '# Git 默认记录源码、字幕和文字配置。大型素材保存在项目目录内。',
        '*', '!*/',
        *('!' + pattern for pattern in TEXT_PATTERNS),
        '# 依赖、应用草稿、缓存及凭据继续排除；不会删除这些文件。',
        *EXCLUDE_PATTERNS,
        '!**/.env.example', '!**/.env.sample', '',
    ])


GIT_ATTRIBUTES = '''* text=auto
*.cmd text eol=crlf
*.bat text eol=crlf
*.ps1 text eol=crlf
'''


def probe_git(root):
    return subprocess.run(
        ['git', 'rev-parse', '--show-toplevel'], cwd=root,
        capture_output=True, text=True, encoding='utf-8',
    )


def prepare_local_git(root):
    root_path = Path(root).resolve()
    for name, value in [('.gitignore', gitignore_template()), ('.gitattributes', GIT_ATTRIBUTES)]:
        target = root_path / name
        if not target.exists():
            target.write_text(value, encoding='utf-8')
        else:
            print(f'[init] 保留原有 {name}')
    found = probe_git(root)
    if found.returncode == 0:
        top = Path(found.stdout.strip()).resolve()
        print(f'[init] 复用已有Git仓库：{top}')
        if top != root_path:
            print('[init] 项目位于父级仓库中，未创建嵌套.git。提交时只暂存本项目相关文件。')
        return
    if any((folder / '.git').exists() for folder in [root_path, *root_path.parents]):
        raise RuntimeError('已有Git元数据但未能读取仓库，未重新初始化：' + found.stderr.strip())
    subprocess.run(['git', 'init'], cwd=root,
                   check=True, capture_output=True)
    ready = probe_git(root)
    if ready.returncode:
        raise RuntimeError('Git已初始化但尚不可用：' + ready.stderr.strip())
    print(f'[init] 本地Git已创建：{root_path / ".git"}')

DEFAULT_STAGES = ["01_过程稿_临时资料", "02_codex执行", "03_最终版"]

STAGE_DESC = {
    "01_过程稿_临时资料": "草稿、临时文件、中间产物（旧版本也放这里）",
    "02_codex执行": "AI/Agent 执行的过程文件（提示词、中间输出、日志）",
    "03_最终版": "最终交付物",
}


def readme_stub(name, stages, use_git=True):
    lines = [
        f"# {name} — 文件说明",
        "",
        f"> 本文件是「{name}」的说明文档，由 project-archive skill 生成。",
        "",
        "## 项目概述",
        "- 目标：...",
        "- 技术方案：...",
        "- 策略：...",
        "",
        "## 目录说明",
        "",
    ]
    for s in stages:
        desc = STAGE_DESC.get(s, "…")
        lines.append(f"- `{s}/`：{desc}")
    lines += [
        "- 顶层（PDF/PPTX 等）：要交付的成品文件",
        "",
        "## 采用了什么策略",
        "...",
        "",
        "## 为什么选择这种技术方案",
        "...",
        "",
        "## 遇到的问题 & 怎么解决",
        "| 问题 | 原因 | 解决 | 结果 |",
        "|---|---|---|---|",
        "| ... | ... | ... | ... |",
        "",
        "## 版本变更",
        "- ...",
        "",
        "## 本地版本记录",
        "",
        "- " + ("默认建立本项目的本地Git，已有仓库则复用；记录源码、字幕和文字配置。" if use_git else "本次明确不初始化Git。"),
        "- 大型素材、成品、依赖和缓存留在原文件归档中；本地记录不会自动上传。",
        "",
    ]
    return "\n".join(lines)


def cmd_init(args):
    root = os.path.abspath(args.project)
    os.makedirs(root, exist_ok=True)
    stages = args.stages.split(",") if args.stages else DEFAULT_STAGES
    stages = [s.strip() for s in stages if s.strip()]
    name = os.path.basename(root.rstrip("/\\")) or "项目"

    for s in stages:
        stage = Path(root, s).resolve()
        if not stage.is_relative_to(Path(root).resolve()):
            raise ValueError('阶段目录须位于项目内：' + s)
        os.makedirs(stage, exist_ok=True)
        if args.git and not any(stage.iterdir()):
            (stage / '.gitkeep').touch()

    readme = os.path.join(root, "README_文件说明.md")
    if not os.path.exists(readme):
        with open(readme, "w", encoding="utf-8") as f:
            f.write(readme_stub(name, stages, args.git))

    if args.git:
        prepare_local_git(root)

    print(f"[init] 项目文件包已创建：{root}")
    print("[init] 阶段文件夹：")
    for s in stages:
        print("  - " + s)
    print("[init] 说明文件：README_文件说明.md")


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    ap = argparse.ArgumentParser(description="project-archive 文件包脚本")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="新建项目文件包")
    p_init.add_argument("project", help="项目文件夹路径（不存在会自动创建）")
    p_init.add_argument("--stages", help="自定义阶段文件夹，逗号分隔，如 01_需求,02_方案,03_开发")
    git_options = p_init.add_mutually_exclusive_group()
    git_options.add_argument("--git", dest="git", action="store_true", help="创建本地Git（默认，保留兼容）")
    git_options.add_argument("--no-git", dest="git", action="store_false", help="本次明确不创建Git")
    p_init.set_defaults(git=True)

    args = ap.parse_args()
    {"init": cmd_init}[args.cmd](args)


if __name__ == "__main__":
    main()
