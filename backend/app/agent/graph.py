from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, StateGraph

from backend.app.agent.edges import (
    route_after_diagnosis,
    route_after_llm,
)
from backend.app.agent.nodes.approval import human_approval_node
from backend.app.agent.nodes.diagnosis import diagnosis_node
from backend.app.agent.nodes.llm import llm_node
from backend.app.agent.nodes.tools import tool_node
from backend.app.agent.state import AgentGraphState


def build_graph(
    checkpointer: BaseCheckpointSaver | None = None,
) -> Any:
    """
    构建 LangGraph Workflow。

    Workflow:

        LLM
         ↓
       Tools
         ↓
        LLM
       /   \\
    Tools  Diagnosis
             ↓
        Human Approval
             ↓
            END

    Checkpointer:
        默认 InMemorySaver，
        生产环境可注入持久化实现。
    """

    graph_builder = StateGraph(
        AgentGraphState
    )

    graph_builder.add_node(
        "llm",
        llm_node,
    )

    graph_builder.add_node(
        "tools",
        tool_node,
    )

    graph_builder.add_node(
        "diagnosis",
        diagnosis_node,
    )

    graph_builder.add_node(
        "human_approval",
        human_approval_node,
    )

    graph_builder.set_entry_point(
        "llm"
    )

    graph_builder.add_conditional_edges(
        "llm",
        route_after_llm,
        {
            "tools": "tools",
            "diagnosis": "diagnosis",
        },
    )

    graph_builder.add_edge(
        "tools",
        "llm",
    )

    graph_builder.add_conditional_edges(
        "diagnosis",
        route_after_diagnosis,
        {
            "human_approval": "human_approval",
            "end": END,
        },
    )

    graph_builder.add_edge(
        "human_approval",
        END,
    )

    if checkpointer is None:
        checkpointer = InMemorySaver()

    return graph_builder.compile(
        checkpointer=checkpointer
    )