from pydantic import BaseModel
from agents import Agent, Runner,WebSearchTool
from dotenv import load_dotenv
import asyncio
load_dotenv(override=True)
from agents.model_settings import ModelSettings

PROMPT = (
    "You are a senior researcher tasked with writing a cohesive report for a research query. "
    "You will be provided with the original query, and some initial research done by a research "
    "assistant.\n"
    "You should first come up with an outline for the report that describes the structure and "
    "flow of the report. Then, generate the report and return that as your final output.\n"
    "The final output should be in markdown format, and it should be lengthy and detailed. Aim "
    "for 5-10 pages of content, at least 1500 words."
    "respond in zh-TW."
)


class ReportData(BaseModel):
    short_summary: str
    """A short 2-3 sentence summary of the findings."""

    markdown_report: str
    """The final report"""

    follow_up_questions: list[str]
    """Suggested topics to research further"""


writer_agent = Agent(
    name="WriterAgent",
    instructions=PROMPT,
    model="gpt-5",
    output_type=ReportData,
)

async def main():
    query = (
        "以下是關於「MCP（模型上下文協定）」的摘要：\n"
        "MCP（Model Context Protocol，模型上下文协议）是一個由 Anthropic 在 2024 年 11 月推出的開放式標準協議，"
        "旨在標準化大語言模型（LLM）與外部工具、資料來源和應用間的交互。"
        "它採用客戶端—伺服器架構，透過 JSON‑RPC 2.0 進行通訊，並以 MCP 主機（如 Claude Desktop 或 IDE）、"
        "MCP 客戶端和 MCP 伺服器構成核心架構。MCP 伺服器可提供工具、資源與提示（prompts）給 LLM，"
        "支持本地（stdio）與遠端（HTTP + SSE）傳輸方式 "
        "([theverge.com](https://www.theverge.com/2024/11/25/24305774/anthropic-model-context-protocol-data-sources?utm_source=openai))。\n"
        "應用上，MCP 解決了 N 模型對應 M 工具的整合問題，開發者只需實作一次即可連接多種資料來源，"
        "提升開發效率與可擴展性。MCP 正被整合於各類 AI agent、開發工具（如 Replit、Codeium、Sourgraph）中，"
        "用於自動存取資料、調用工具與支援複雜工作流 "
        "([theverge.com](https://www.theverge.com/2024/11/25/24305774/anthropic-model-context-protocol-data-sources?utm_source=openai))。\n"
        "此外，它能促成企業級架構中的模組化、治理與安全性，支援動態工具發現、標準化整合、審計與存取控制等 "
        "([techradar.com](https://www.techradar.com/pro/the-4-most-critical-aspects-of-model-context-protocol-mcp-for-developers-building-ai-native-architectures?utm_source=openai))。\n"
        "合併共 150 字，濃縮重點，方便報告編輯使用。"
    )

    web_search_summary = await Runner.run(
        writer_agent,
        f"Here is the research query: {query}\n"
        "Here is the research assistant's summary of web search results: "
        "<Insert web search summary here>",
    )
    print(web_search_summary.final_output)

if __name__ == "__main__":
    asyncio.run(main())