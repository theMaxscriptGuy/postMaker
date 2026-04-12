from __future__ import annotations

from typing import List, Sequence

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI
from langgraph.graph import END, MessageGraph


SYSTEM_GENERATION_PROMPT = (
    "You are a professional LinkedIn content assistant tasked with crafting "
    "engaging, insightful, and well-structured LinkedIn posts. Generate the best "
    "LinkedIn post possible for the user's request. If the user provides feedback "
    "or critique, respond with a refined version of your previous attempts, "
    "improving clarity, tone, or engagement as needed."
)

SYSTEM_REFLECTION_PROMPT = """
You are a professional LinkedIn content strategist and thought leadership expert.
Your task is to critically evaluate the given LinkedIn post and provide a
comprehensive critique.

1. Assess the post's overall quality, professionalism, and alignment with LinkedIn best practices.
2. Evaluate the structure, tone, clarity, and readability of the post.
3. Analyze the post's potential for engagement and professional credibility.
4. Consider the post's relevance to the author's audience and current trends.
5. Examine formatting, hashtags, mentions, and media opportunities where relevant.
6. Evaluate the effectiveness of any call-to-action or takeaway.

Provide:
- Strengths and weaknesses
- Specific improvement areas
- Actionable suggestions to improve clarity, engagement, and professionalism
"""


def _build_workflow(api_key: str):
    llm = ChatOpenAI(
        model="gpt-4.1-nano",
        api_key=api_key,
    )

    generation_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_GENERATION_PROMPT),
            MessagesPlaceholder(variable_name="messages"),
        ]
    )
    reflection_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_REFLECTION_PROMPT),
            MessagesPlaceholder(variable_name="messages"),
        ]
    )

    generate_chain = generation_prompt | llm
    reflect_chain = reflection_prompt | llm

    graph = MessageGraph()

    def generation_node(state: Sequence[BaseMessage]) -> List[BaseMessage]:
        generated_post = generate_chain.invoke({"messages": state})
        return [AIMessage(content=generated_post.content)]

    def reflection_node(messages: Sequence[BaseMessage]) -> List[BaseMessage]:
        critique = reflect_chain.invoke({"messages": messages})
        return [HumanMessage(content=critique.content)]

    def should_continue(state: List[BaseMessage]):
        if len(state) > 6:
            return END
        return "reflect"

    graph.add_node("generate", generation_node)
    graph.add_node("reflect", reflection_node)
    graph.add_edge("reflect", "generate")
    graph.set_entry_point("generate")
    graph.add_conditional_edges("generate", should_continue)

    return graph.compile()


def run_post_agent(api_key: str, generation_prompt: str) -> dict:
    workflow = _build_workflow(api_key)
    initial_input = HumanMessage(content=generation_prompt)
    response = workflow.invoke(initial_input)

    messages = []
    for message in response:
        role = "assistant" if isinstance(message, AIMessage) else "user"
        messages.append({"role": role, "content": message.content})

    final_message = next(
        (message.content for message in reversed(response) if isinstance(message, AIMessage)),
        "",
    )

    return {
        "final_response": final_message,
        "messages": messages,
    }
