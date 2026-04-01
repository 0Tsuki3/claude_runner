"""サンプルタスク — 動作確認用。

Claude にシンプルな質問をして応答を返すだけのタスク。
"""

from src.tasks.registry import TaskDefinition, register_task


SUMMARIZE_TASK = TaskDefinition(
    name="summarize",
    description="与えられたテキストを日本語で要約する",
    system_prompt=(
        "あなたは優秀な要約アシスタントです。"
        "ユーザーから渡されたテキストを簡潔に日本語で要約してください。"
        "箇条書きで3〜5点にまとめてください。"
    ),
    user_message_template="以下のテキストを要約してください:\n\n{text}",
)

HELLO_TASK = TaskDefinition(
    name="hello",
    description="動作確認用のシンプルなタスク",
    system_prompt="あなたはフレンドリーなアシスタントです。簡潔に応答してください。",
    user_message_template="こんにちは！今日の日付を教えて、ひとこと挨拶をしてください。",
)


def register_example_tasks() -> None:
    register_task(SUMMARIZE_TASK)
    register_task(HELLO_TASK)
